"use client";
import { useState, useEffect, useMemo } from "react";
import dynamic from "next/dynamic";
import { api, type Mode, type Graph } from "@/lib/api";
import { useData, nf, ErrorState } from "./shared";

const Scene = dynamic(() => import("@/components/Scene"), {
  ssr: false,
  loading: () => <p role="status">Chargement du moteur 3D…</p>,
});
export default function Universe({ mode }: { mode: Mode }) {
  const [kind, setKind] = useState("graph"),
    [component, setComponent] = useState("all"),
    [flag, setFlag] = useState("all");
  const q = useData<Graph>(kind + "?mode=" + mode);
  const [three, setThree] = useState(false),
    [selected, setSelected] = useState(""),
    [search, setSearch] = useState("");
  const [gpu, setGpu] = useState("Détection…");
  useEffect(
    () =>
      setGpu(
        "gpu" in navigator
          ? "WebGPU détecté · parcours stable WebGL / 2D"
          : "WebGL / alternative 2D",
      ),
    [],
  );
  const graph = useMemo(() => {
    if (!q.data) return null;
    if (!search && component === "all" && flag === "all") return q.data;
    const indices = q.data.nodes
      .map((n, i) =>
        (n.id.includes(search) || n.dataset.includes(search)) &&
        (component === "all" || String(n.component) === component) &&
        (flag === "all" || (flag === "bridge" ? n.bridge : n.articulation))
          ? i
          : -1,
      )
      .filter((i) => i >= 0);
    const map = new Map(indices.map((v, i) => [v, i]));
    return {
      ...q.data,
      coordinates: q.data.coordinates
        ? indices.map((i) => q.data!.coordinates![i])
        : undefined,
      nodes: indices.map((i) => q.data!.nodes[i]),
      edges: q.data.edges
        .filter(([a, b]) => map.has(a) && map.has(b))
        .map(([a, b]) => [map.get(a)!, map.get(b)!] as [number, number]),
    };
  }, [q.data, search, component, flag]);
  if (q.isError)
    return <ErrorState error={q.error} retry={() => q.refetch()} />;
  if (!graph) return <p>Chargement du graphe…</p>;
  return (
    <>
      <div className="filters">
        <label>
          Représentation
          <select
            value={kind}
            onChange={(e) => {
              setKind(e.target.value);
              setComponent("all");
              setFlag("all");
              setSearch("");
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
              <select
                value={component}
                onChange={(e) => setComponent(e.target.value)}
              >
                <option value="all">Toutes les composantes</option>
                {Array.from(new Set(q.data?.nodes.map((n) => n.component)))
                  .sort((a, b) => (a ?? 0) - (b ?? 0))
                  .slice(0, 100)
                  .map((c) => (
                    <option key={String(c)} value={String(c)}>
                      Groupe {c}
                    </option>
                  ))}
              </select>
            </label>
            <label>
              Structure
              <select value={flag} onChange={(e) => setFlag(e.target.value)}>
                <option value="all">Tous les nœuds</option>
                <option value="bridge">Ponts visuels</option>
                <option value="articulation">Articulations</option>
              </select>
            </label>
          </>
        )}
      </div>
      <div className="graph-toolbar">
        <label>
          Isoler des pseudonymes
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Rechercher un nœud…"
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
        {three ? (
          <Scene graph={graph} onSelect={setSelected} />
        ) : (
          <svg
            className="graph-2d"
            viewBox="0 0 1000 480"
            role="img"
            aria-label="Vue 2D illustrative des relations"
          >
            <defs>
              <radialGradient id="glow">
                <stop stopColor="#143f42" />
                <stop offset="1" stopColor="#101a24" />
              </radialGradient>
            </defs>
            <rect width="1000" height="480" fill="url(#glow)" />
            {graph.edges.slice(0, 3000).map(([a, b], i) => (
              <line
                key={i}
                x1={500 + Math.cos(a * 2.4) * Math.sqrt(a + 1) * 7}
                y1={240 + Math.sin(a * 2.4) * Math.sqrt(a + 1) * 3.3}
                x2={500 + Math.cos(b * 2.4) * Math.sqrt(b + 1) * 7}
                y2={240 + Math.sin(b * 2.4) * Math.sqrt(b + 1) * 3.3}
                stroke="#36636c"
                opacity=".3"
              />
            ))}
            {graph.nodes.slice(0, 1800).map((n, i) => (
              <circle
                key={n.id}
                cx={
                  graph.coordinates
                    ? 500 + graph.coordinates[i][0] * 35
                    : 500 + Math.cos(i * 2.4) * Math.sqrt(i + 1) * 7
                }
                cy={
                  graph.coordinates
                    ? 240 - graph.coordinates[i][1] * 25
                    : 240 + Math.sin(i * 2.4) * Math.sqrt(i + 1) * 3.3
                }
                r="2.3"
                fill={n.id === selected ? "#edc16c" : "#53ccba"}
                onClick={() => setSelected(n.id)}
              />
            ))}
          </svg>
        )}
        <p className="legend">
          {kind === "graph"
            ? "Disposition graphique illustrative, pas une distance clinique ni un embedding."
            : "PCA des métadonnées/qualité ajustée sur entraînement uniquement : PC1 horizontal, PC2 vertical. Pas de caractéristiques d’un modèle dermatologique."}{" "}
          La vue 2D limite le dessin à 1 800 nœuds / 3 000 liens ; les
          recherches portent sur tout le graphe.
        </p>
      </section>
      <section className="panel">
        <h3>Inspection accessible des nœuds</h3>
        <label>
          Nœud sélectionné
          <select
            value={selected}
            onChange={(e) => setSelected(e.target.value)}
          >
            <option value="">Choisir un nœud</option>
            {graph.nodes.slice(0, 500).map((n) => (
              <option key={n.id}>{n.id}</option>
            ))}
          </select>
        </label>
        <p>
          {selected ||
            "Sélectionner un nœud ou isoler un groupe par recherche."}
        </p>
        <pre>
          {selected &&
            JSON.stringify(
              graph.nodes.find((n) => n.id === selected),
              null,
              2,
            )}
        </pre>
        {graph.explained_variance_ratio && (
          <p className="muted">
            Variance expliquée PC1 / PC2 / PC3 :{" "}
            {graph.explained_variance_ratio
              .map((v) => (v * 100).toFixed(1) + "%")
              .join(" / ")}
          </p>
        )}
        <p className="muted">
          Ni les composantes, ni la proximité graphique ne confirment un patient
          commun. UMAP et embeddings de modèles restent indisponibles. La PCA
          qualité est un outil exploratoire limité aux données d’entraînement.
        </p>
      </section>
    </>
  );
}
