"use client";
import { useState, useEffect, useMemo } from "react";
import dynamic from "next/dynamic";
import { type Mode, type Graph } from "@/lib/api";
import {
  filterGraph,
  induced,
  lodGraph,
  shortestPath,
  toggleSelection,
  GRAPH_COLORS,
} from "@/lib/graph";
import { useData, nf, ErrorState, SpaceIntro } from "./shared";
import Graph2D from "../Graph2D";

const Scene = dynamic(() => import("@/components/Scene"), {
  ssr: false,
  loading: () => <p role="status">Chargement du moteur 3D…</p>,
});
export default function GraphExplorer({ mode }: { mode: Mode }) {
  const [kind, setKind] = useState("graph"),
    [component, setComponent] = useState("all"),
    [flag, setFlag] = useState("all"),
    [three, setThree] = useState(false),
    [selected, setSelected] = useState<string[]>([]),
    [search, setSearch] = useState(""),
    [isolate, setIsolate] = useState(false),
    [limit, setLimit] = useState(1800),
    [table, setTable] = useState(0),
    [hierarchy, setHierarchy] = useState(false);
  const [gpu, setGpu] = useState("Détection…");
  const [edgePage, setEdgePage] = useState(0),
    [criticalOnly, setCriticalOnly] = useState(false);
  useEffect(() => setEdgePage(0), [component, search, flag, criticalOnly]);
  const q = useData<Graph>(
    kind === "graph" && component !== "all"
      ? "graph/subgraph?mode=" +
          mode +
          "&component=" +
          encodeURIComponent(component) +
          "&limit=" +
          Math.min(limit, 50000)
      : kind + "?mode=" + mode,
  );
  const inventory = useData<{
    components: { id: number; nodes: number; critical_nodes?: number }[];
  }>("graph/components?mode=" + mode, kind === "graph");
  useEffect(() => {
    if (!three && window.innerWidth <= 800) {
      setGpu("WebGL / alternative 2D");
      return;
    }
    let active = true;
    const adapter = (
      navigator as Navigator & {
        gpu?: { requestAdapter: () => Promise<unknown> };
      }
    ).gpu;
    if (adapter)
      adapter
        .requestAdapter()
        .then((a) => {
          if (active)
            setGpu(
              a
                ? "Adaptateur WebGPU disponible · rendu WebGL"
                : "WebGPU indisponible · WebGL / 2D",
            );
        })
        .catch(() => {
          if (active) setGpu("WebGL / 2D");
        });
    else setGpu("WebGL / alternative 2D");
    return () => {
      active = false;
    };
  }, [three]);
  useEffect(() => {
    setSelected([]);
    setTable(0);
    setComponent("all");
  }, [mode, kind]);
  const filtered = useMemo(() => {
    try {
      return q.data
        ? { graph: filterGraph(q.data, search, component, flag) }
        : null;
    } catch (e) {
      return { error: e as Error };
    }
  }, [q.data, search, component, flag]);
  const graph = filtered?.graph;
  const visible = useMemo(() => {
    if (!graph) return null;
    const isolated = isolate
      ? induced(
          graph,
          graph.nodes.flatMap((n, i) => (selected.includes(n.id) ? [i] : [])),
        )
      : graph;
    return three
      ? lodGraph(isolated, Math.min(limit, 10000), selected)
      : lodGraph(isolated, limit, selected);
  }, [graph, limit, three, isolate, selected]);
  const path = useMemo(
    () =>
      graph && selected.length === 2
        ? shortestPath(graph, ...(selected as [string, string]))
        : [],
    [graph, selected],
  );
  const groups = useMemo(() => {
    if (inventory.data)
      return inventory.data.components.map(
        (c) => [c.id, { count: c.nodes, critical: c.critical_nodes }] as const,
      );
    const map = new Map<number, { count: number; critical: number }>();
    for (const n of q.data?.nodes ?? []) {
      const id = n.component ?? 0;
      const g = map.get(id) ?? { count: 0, critical: 0 };
      g.count++;
      if (n.bridge || n.articulation) g.critical++;
      map.set(id, g);
    }
    return [...map.entries()].sort((a, b) => b[1].count - a[1].count);
  }, [q.data, inventory.data]);
  if (q.isError || filtered?.error)
    return (
      <ErrorState
        error={q.error ?? filtered?.error ?? new Error("Graphe invalide")}
        retry={() => q.refetch()}
      />
    );
  if (!graph || !visible) return <p role="status">Chargement du graphe…</p>;
  function choose(id: string, multiple = false) {
    setSelected((s) => toggleSelection(s, id, multiple));
  }
  function exportView() {
    if (!visible) return;
    const blob = new Blob(
      [
        JSON.stringify(
          {
            scope: "authorized_pseudonymous_representation_no_diagnoses",
            synthetic: mode === "synthetic",
            graph: visible,
            selected,
            path,
            coverage: {
              visible: visible.nodes.length,
              total: graph?.nodes.length,
            },
          },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    );
    const url = URL.createObjectURL(blob),
      a = document.createElement("a");
    a.href = url;
    a.download = "authorized-graph-view.json";
    a.click();
    URL.revokeObjectURL(url);
  }
  const pageNodes = graph.nodes.slice(table * 100, (table + 1) * 100);
  const inspectedEdges = criticalOnly
    ? (graph.bridge_edges ?? [])
    : graph.edges;
  return (
    <>
      <SpaceIntro eyebrow="02 / RELATIONAL EXPLORER" title="Des hypothèses, pas des identités" description="Explore les liens pseudonymisés, compare les composantes et garde la distance clinique explicitement hors périmètre." meta={mode === "synthetic" ? "Fixture géométrique isolée" : "Lecture référencée"} />
      <div className="filters">
        <label>
          Représentation
          <select
            value={kind}
            onChange={(e) => {
              setKind(e.target.value);
              setSearch("");
              setFlag("all");
            }}
          >
            <option value="graph">Graphe d’hypothèses</option>
            <option value="projection">
              PCA qualité · entraînement uniquement
            </option>
          </select>
        </label>
        {kind === "graph" && (
          <>
            <label>
              Composante
              <input
                aria-label="Composante à isoler"
                value={component === "all" ? "" : component}
                inputMode="numeric"
                placeholder="Toutes"
                onChange={(e) => {
                  setComponent(e.target.value || "all");
                  setTable(0);
                }}
              />
            </label>
            <label>
              Structure
              <select
                value={flag}
                onChange={(e) => {
                  setFlag(e.target.value);
                  setTable(0);
                }}
              >
                <option value="all">Tous les nœuds</option>
                <option value="bridge">Ponts visuels</option>
                <option value="articulation">Articulations</option>
              </select>
            </label>
            <button
              aria-pressed={hierarchy}
              onClick={() => setHierarchy((v) => !v)}
            >
              Composantes hiérarchiques
            </button>
          </>
        )}
      </div>
      {hierarchy && (
        <section className="panel">
          <h2 className="scientific-heading">Groupes de navigation</h2>
          <p>
            Une composante ne constitue pas une identité clinique. Choisir un
            groupe charge sa représentation détaillée.
          </p>
          <div className="component-groups">
            {groups.slice(table * 50, (table + 1) * 50).map(([id, g]) => (
              <button
                key={id}
                onClick={() => {
                  setComponent(String(id));
                  setHierarchy(false);
                  setTable(0);
                  setLimit(1800);
                }}
              >
                Groupe {id} · {nf(g.count)} nœuds · {nf(g.critical)} critiques
              </button>
            ))}
          </div>
          <button disabled={table === 0} onClick={() => setTable((p) => p - 1)}>
            Groupes précédents
          </button>
          <button
            disabled={(table + 1) * 50 >= groups.length}
            onClick={() => setTable((p) => p + 1)}
          >
            Groupes suivants
          </button>
        </section>
      )}
      <div className="graph-toolbar">
        <label>
          Isoler des pseudonymes
          <input
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setTable(0);
            }}
            placeholder="dataset:ham id:P2-…"
          />
        </label>
        <div className="mode-switch">
          <button aria-pressed={!three} onClick={() => setThree(false)}>
            Alternative 2D
          </button>
          <button aria-pressed={three} onClick={() => setThree(true)}>
            Explorer en 3D
          </button>
        </div>
        <span className="muted">{gpu}</span>
      </div>
      <section className="panel universe">
        <div className="panel-top">
          <span>
            {nf(graph.nodes.length)} nœuds · {nf(graph.edges.length)} liens
          </span>
          <span className="tag">Hypothèses visuelles</span>
        </div>
        <div className="graph-controls">
          <label>
            Niveau de détail
            <select
              value={limit}
              onChange={(e) => setLimit(Number(e.target.value))}
            >
              <option value={1800}>Progressif · 1 800</option>
              <option value={5000}>Détaillé · 5 000</option>
              <option value={10000}>Dense · 10 000</option>
              <option value={100000}>Complet en 2D</option>
            </select>
          </label>
          <label>
            <input
              type="checkbox"
              checked={isolate}
              onChange={(e) => setIsolate(e.target.checked)}
            />
            Isoler la sélection
          </label>
          <button
            onClick={() => {
              setSelected([]);
              setIsolate(false);
              setComponent("all");
              setFlag("all");
              setSearch("");
              setLimit(1800);
            }}
          >
            Réinitialiser les filtres
          </button>
          <button onClick={exportView}>Exporter la représentation</button>
        </div>
        {three ? (
          <Scene
            key={mode + kind}
            graph={visible}
            onSelect={(id) => choose(id)}
            selected={selected}
            path={path}
          />
        ) : (
          <Graph2D
            graph={visible}
            selected={selected}
            path={path}
            onSelect={choose}
          />
        )}
        <p className="legend" role="status">
          {q.data?.has_more && (
            <strong>
              Sous-graphe chargé : {nf(q.data.nodes.length)} /{" "}
              {nf(q.data.component_total_nodes)} nœuds de cette composante.
              Augmenter le niveau de détail pour poursuivre.{" "}
            </strong>
          )}
          {nf(visible.nodes.length)} / {nf(graph.nodes.length)} nœuds ·{" "}
          {nf(
            three
              ? Math.min(12000, visible.edges.length)
              : visible.edges.length,
          )}{" "}
          / {nf(graph.edges.length)} liens représentés.{" "}
          {three
            ? "La 3D plafonne à 10 000 nœuds et 12 000 liens ; chaque lien conserve ses deux extrémités."
            : "Chaque lien appartient au sous-graphe induit ; le mode complet donne accès à tous les nœuds et liens filtrés."}
        </p>
        <p className="legend">
          {Object.entries(GRAPH_COLORS).map(([key, color]) => (
            <span
              key={key}
              style={{
                borderLeft: "5px solid var(--node-" + key + ")",
                paddingLeft: 6,
                marginRight: 12,
              }}
            >
              {
                {
                  ordinary: "Ordinaire",
                  articulation: "Articulation",
                  bridge: "Pont visuel",
                  selected: "Sélection",
                  path: "Chemin",
                }[key]
              }
            </span>
          ))}
        </p>
        <p className="muted">
          {kind === "graph"
            ? "Disposition illustrative, pas une distance clinique ni un embedding."
            : "PCA qualité ajustée sur entraînement uniquement, pas de caractéristiques d’un modèle dermatologique."}{" "}
          Aucune proximité ne confirme un patient commun.
        </p>
      </section>
      {kind === "graph" && (
        <section className="panel graph-inspection">
          <h2 className="scientific-heading">
            Relations accessibles et liens critiques
          </h2>
          <label>
            <input
              type="checkbox"
              checked={criticalOnly}
              onChange={(e) => setCriticalOnly(e.target.checked)}
            />
            Ponts visuels uniquement
          </label>
          <p>
            {nf(inspectedEdges.length)} relations dans le graphe filtré. Choisir
            une relation sélectionne ses deux extrémités.
          </p>
          <div className="table-scroll">
            <table>
              <caption>Relations pseudonymisées, par pages de 100</caption>
              <thead>
                <tr>
                  <th>Source</th>
                  <th>Cible</th>
                  <th>Navigation</th>
                </tr>
              </thead>
              <tbody>
                {inspectedEdges
                  .slice(edgePage * 100, (edgePage + 1) * 100)
                  .map(([a, b], i) => (
                    <tr key={i}>
                      <td>{graph.nodes[a].id}</td>
                      <td>{graph.nodes[b].id}</td>
                      <td>
                        <button
                          onClick={() => {
                            setSelected([graph.nodes[a].id, graph.nodes[b].id]);
                            setIsolate(false);
                          }}
                        >
                          Inspecter cette relation
                        </button>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
          <button
            disabled={edgePage === 0}
            onClick={() => setEdgePage((p) => p - 1)}
          >
            Relations précédentes
          </button>
          <span>
            {" "}
            Page {edgePage + 1} /{" "}
            {Math.max(1, Math.ceil(inspectedEdges.length / 100))}{" "}
          </span>
          <button
            disabled={(edgePage + 1) * 100 >= inspectedEdges.length}
            onClick={() => setEdgePage((p) => p + 1)}
          >
            Relations suivantes
          </button>
        </section>
      )}
      <section className="panel graph-inspection">
        <h2 className="scientific-heading">Inspection accessible des nœuds</h2>
        <p>
          Maj + clic pour sélectionner plusieurs nœuds ; deux sélections
          calculent un plus court chemin non pondéré dans le graphe filtré.
        </p>
        <label>
          Nœud sélectionné
          <select
            value={selected.at(-1) ?? ""}
            onChange={(e) => choose(e.target.value)}
          >
            <option value="">Choisir un nœud</option>
            {pageNodes.map((n) => (
              <option key={n.id}>{n.id}</option>
            ))}
          </select>
        </label>
        <p role="status">
          {selected.join(" · ") ||
            "Sélectionner un nœud ou isoler un groupe par recherche."}{" "}
          {selected.length === 2 &&
            (path.length
              ? "Chemin : " + (path.length - 1) + " liens."
              : "Aucun chemin dans ce sous-graphe.")}
        </p>
        <div className="table-scroll">
          <table>
            <caption>Tous les nœuds filtrés, par pages de 100</caption>
            <thead>
              <tr>
                <th>Sélection</th>
                <th>Pseudonyme</th>
                <th>Source</th>
                <th>Structure</th>
              </tr>
            </thead>
            <tbody>
              {pageNodes.map((n) => (
                <tr key={n.id}>
                  <td>
                    <input
                      type="checkbox"
                      aria-label={"Sélectionner " + n.id}
                      checked={selected.includes(n.id)}
                      onChange={() => choose(n.id, true)}
                    />
                  </td>
                  <td>{n.id}</td>
                  <td>{n.dataset}</td>
                  <td>
                    {n.articulation
                      ? "Articulation"
                      : n.bridge
                        ? "Pont visuel"
                        : "Ordinaire"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <button disabled={table === 0} onClick={() => setTable((p) => p - 1)}>
          Nœuds précédents
        </button>
        <span>
          {" "}
          Page {table + 1} /{" "}
          {Math.max(1, Math.ceil(graph.nodes.length / 100))}{" "}
        </span>
        <button
          disabled={(table + 1) * 100 >= graph.nodes.length}
          onClick={() => setTable((p) => p + 1)}
        >
          Nœuds suivants
        </button>
        {graph.explained_variance_ratio && (
          <p>
            Variance expliquée PC1 / PC2 / PC3 :{" "}
            {graph.explained_variance_ratio
              .map((v) => (v * 100).toFixed(1) + " %")
              .join(" / ")}
          </p>
        )}
      </section>
    </>
  );
}
