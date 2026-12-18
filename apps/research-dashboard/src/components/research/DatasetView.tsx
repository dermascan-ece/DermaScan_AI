"use client";
import { useState, useEffect, useRef } from "react";
import dynamic from "next/dynamic";
import { api, type Mode, type Overview, type Row } from "@/lib/api";
import { useData, nf, ErrorState, SpaceIntro } from "./shared";
import { useReference, referenceUrl } from "./ReferenceGate";

const Chart = dynamic(() => import("@/components/Chart"), { ssr: false });
import { useVirtualizer } from "@tanstack/react-virtual";
export default function DatasetView({
  summary: s,
  mode,
}: {
  summary: Overview;
  mode: Mode;
}) {
  const [search, setSearch] = useState(""),
    [dataset, setDataset] = useState(""),
    [page, setPage] = useState(1);
  const reference = useReference();
  const q = useData<{ items: Row[]; total: number }>(
    `catalogue?mode=${mode}&page=${page}&size=50&search=${encodeURIComponent(search)}&dataset=${encodeURIComponent(dataset)}`,
  );
  useEffect(() => setPage(1), [mode, search, dataset]);
  const element = useRef<HTMLDivElement>(null);
  const virtual = useVirtualizer({
    count: q.data?.items.length ?? 0,
    getScrollElement: () => element.current,
    estimateSize: () => 48,
    overscan: 6,
  });
  const datasets = Object.entries(s.datasets);
  return (
    <>
      <SpaceIntro eyebrow="01 / SOURCE INTELLIGENCE" title="Une lecture par provenance" description="Chaque carte relie un effectif à sa licence, son statut d'usage et ses métadonnées manquantes." meta="Catalogue autorisé · train uniquement" />
      <div className="dataset-summary">
        {datasets.map(([n, d]) => (
          <section className="panel" key={n}>
            <span className="eyebrow">{n.toUpperCase()}</span>
            <strong>{nf(d.photographs)}</strong>
            <p>{d.license.join(" · ")}</p>
            <span className={d.usage_status.quarantine ? "tag warning" : "tag"}>
              {d.usage_status.quarantine
                ? "Quarantaine · lignes masquées"
                : "Droits examinés"}
            </span>
          </section>
        ))}
      </div>
      <section className="panel">
        <div className="panel-top">
          <h2>Distributions source</h2>
          <span className="muted">
            Agrégats, aucune étiquette test individuelle
          </span>
        </div>
        <Chart
          label="Effectifs par source"
          option={{
            grid: { left: 60, right: 20, bottom: 40 },
            xAxis: { type: "category", data: datasets.map(([n]) => n) },
            yAxis: { type: "value" },
            tooltip: {},
            series: [
              {
                type: "bar",
                data: datasets.map(([, d]) => d.photographs),
                itemStyle: { color: "#48c9b0", borderRadius: [5, 5, 0, 0] },
                barWidth: 40,
              },
            ],
          }}
        />
        <details>
          <summary>Catégories et métadonnées manquantes</summary>
          <pre>
            {JSON.stringify(
              Object.fromEntries(
                datasets.map(([n, d]) => [
                  n,
                  { categories: d.source_labels, missing: d.missing_metadata },
                ]),
              ),
              null,
              2,
            )}
          </pre>
        </details>
      </section>
      <section className="panel table-panel">
        <div className="panel-top">
          <h2>Catalogue autorisé</h2>
          <a
            className="button secondary"
            href={referenceUrl(
              "/api/v1/catalogue/export?mode=" + mode,
              reference,
            )}
            download
          >
            Exporter le catalogue train
          </a>
          <span className="tag">Entraînement uniquement</span>
        </div>
        <div className="filters">
          <label>
            Recherche
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Pseudonyme ou catégorie…"
            />
          </label>
          <label>
            Dataset
            <select
              value={dataset}
              onChange={(e) => setDataset(e.target.value)}
            >
              <option value="">Toutes les sources</option>
              {datasets.map(([n]) => (
                <option key={n}>{n}</option>
              ))}
            </select>
          </label>
        </div>
        {q.isError ? (
          <ErrorState error={q.error} retry={() => q.refetch()} />
        ) : (
          <>
            <p role="status" className="muted">
              {nf(q.data?.total)} observations autorisées · pagination serveur ·
              aucun label retenu exposé
            </p>
            <div
              ref={element}
              className="virtual-table"
              tabIndex={0}
              role="table"
              aria-label="Catalogue des images d’entraînement"
            >
              <div className="table-row table-head" role="row">
                <span role="columnheader">Pseudonyme</span>
                <span role="columnheader">Source</span>
                <span role="columnheader">Catégorie train</span>
                <span role="columnheader">Dimensions</span>
              </div>
              <div
                style={{ height: virtual.getTotalSize(), position: "relative" }}
              >
                {virtual.getVirtualItems().map((v) => {
                  const r = q.data!.items[v.index];
                  return (
                    <div
                      role="row"
                      className="table-row"
                      key={r.id}
                      style={{
                        position: "absolute",
                        top: 0,
                        left: 0,
                        width: "100%",
                        transform: `translateY(${v.start}px)`,
                      }}
                    >
                      <span role="cell">{r.id}</span>
                      <span role="cell">{r.dataset}</span>
                      <span role="cell">{r.category ?? "Non renseignée"}</span>
                      <span role="cell">
                        {r.width ?? "—"} × {r.height ?? "—"}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
            <div className="pagination">
              <button disabled={page === 1} onClick={() => setPage(page - 1)}>
                Précédent
              </button>
              <span>Page {page}</span>
              <button
                disabled={page * 50 >= (q.data?.total ?? 0)}
                onClick={() => setPage(page + 1)}
              >
                Suivant
              </button>
            </div>
          </>
        )}
      </section>
    </>
  );
}
