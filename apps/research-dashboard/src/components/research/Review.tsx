"use client";
import { useState, useEffect } from "react";
import dynamic from "next/dynamic";
import { api, type Mode, type Reviews } from "@/lib/api";
import { useData, ErrorState, Empty } from "./shared";
import { Download } from "lucide-react";
export default function Review({ mode }: { mode: Mode }) {
  const [page, setPage] = useState(1),
    [status, setStatus] = useState("all"),
    [reviewer, setReviewer] = useState(""),
    [reason, setReason] = useState(""),
    [decision, setDecision] = useState("uncertain"),
    [message, setMessage] = useState(""),
    [busy, setBusy] = useState(false),
    [zoom, setZoom] = useState(1),
    [confidence, setConfidence] = useState(0.5);
  const q = useData<Reviews>(
    `reviews?mode=${mode}&page=${page}&size=1&status=${status}`,
  );
  useEffect(() => {
    setPage(1);
    setMessage("");
  }, [mode, status]);
  const pair = q.data?.items[0];
  const history = useData<{
    items: {
      reviewer: string;
      decision: string;
      date: string;
      reason: string;
    }[];
    individual_reviewed_pairs: number;
  }>(
    `reviews/history?mode=${mode}&pair_id=${pair?.id ?? ""}&reviewer=${encodeURIComponent(reviewer)}`,
    !!pair,
  );
  useEffect(() => {
    const key = `p2-review-page-${mode}`;
    const saved = sessionStorage.getItem(key);
    if (saved) setPage(Number(saved) || 1);
  }, [mode]);
  useEffect(() => {
    if (pair) sessionStorage.setItem(`p2-review-page-${mode}`, String(page));
  }, [page, mode, pair]);
  async function save() {
    if (!q.data || !pair) return;
    setBusy(true);
    try {
      await api("reviews?mode=" + mode, undefined, {
        pair_id: pair.id,
        reviewer,
        decision,
        reason,
        confidence,
        revision: q.data.revision,
      });
      setMessage(
        "Revue enregistrée. Identité déclarative ; aucune approbation automatique.",
      );
      await q.refetch();
      await history.refetch();
    } catch (e) {
      setMessage((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="notice">
        {mode === "synthetic"
          ? "DÉMO ISOLÉE : formes géométriques. Les avis saisis ici ne sont jamais des revues médicales."
          : "Revue réelle : lecture locale, enregistrement désactivé par défaut. Les images hors périmètre autorisé restent bloquées."}
      </div>
      {q.isError ? (
        <ErrorState error={q.error} retry={() => q.refetch()} />
      ) : (
        <>
          <div className="stats-strip small">
            <div>
              <span>Historique</span>
              <strong>{q.data?.records ?? 0}</strong>
            </div>
            <div>
              <span>Accords</span>
              <strong>{q.data?.agreed ?? 0}</strong>
            </div>
            <div>
              <span>Désaccords</span>
              <strong>{q.data?.conflicts ?? 0}</strong>
            </div>
          </div>
          <div className="filters">
            <label>
              État
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              >
                <option value="all">Tous</option>
                <option value="pending">En attente</option>
                <option value="conflict">Désaccords</option>
                <option value="agreed">Accords</option>
              </select>
            </label>
            <label>
              Zoom synchronisé
              <input
                type="range"
                min="1"
                max="3"
                step=".1"
                value={zoom}
                onChange={(e) => setZoom(Number(e.target.value))}
              />
            </label>
            <button className="button secondary" onClick={() => q.refetch()}>
              Recharger la révision
            </button>
          </div>
          {pair ? (
            <section className="panel">
              <div className="image-compare">
                {[pair.left, pair.right].map((id) => (
                  <figure key={id}>
                    <div className="image-window">
                      <img
                        alt={
                          mode === "synthetic"
                            ? "Forme géométrique de démonstration"
                            : "Image autorisée sans métadonnées EXIF"
                        }
                        src={`/api/v1/images/${id}?mode=${mode}`}
                        style={{ transform: `scale(${zoom})` }}
                      />
                    </div>
                    <figcaption>{id}</figcaption>
                  </figure>
                ))}
              </div>
              <div className="vote-form">
                <label>
                  Nom du réviseur
                  <input
                    value={reviewer}
                    onChange={(e) => setReviewer(e.target.value)}
                    maxLength={100}
                  />
                </label>
                <label>
                  Décision proposée
                  <select
                    value={decision}
                    onChange={(e) => setDecision(e.target.value)}
                  >
                    {[
                      "uncertain",
                      "confirmed_duplicate",
                      "same_lesion",
                      "same_patient",
                      "independent",
                      "quarantine",
                    ].map((d) => (
                      <option key={d}>{d}</option>
                    ))}
                  </select>
                </label>
                <label className="wide">
                  Justification
                  <textarea
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    maxLength={2000}
                  />
                </label>
                <label>
                  Confiance déclarée : {confidence}
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.05"
                    value={confidence}
                    onChange={(e) => setConfidence(Number(e.target.value))}
                  />
                </label>
                <button
                  className="button primary"
                  disabled={
                    !q.data?.write_enabled ||
                    busy ||
                    reviewer.trim().length < 2 ||
                    reason.trim().length < 5
                  }
                  onClick={save}
                >
                  {busy ? "Enregistrement…" : "Enregistrer la revue"}
                </button>
                <span className="muted">
                  Révision {q.data?.revision} · identité déclarative
                </span>
              </div>
            </section>
          ) : (
            <Empty title="Aucune paire dans ce filtre" />
          )}
          <p role="status">{message}</p>
          <details className="panel">
            <summary>Historique de la paire et avancement individuel</summary>
            <p>
              {history.data?.individual_reviewed_pairs ?? 0} paires revues par
              le nom déclaré. Jusqu’à 100 entrées affichées ; le registre
              complet reste local.
            </p>
            {history.isError ? (
              <ErrorState
                error={history.error}
                retry={() => history.refetch()}
              />
            ) : (
              <ul>
                {history.data?.items.map((r, i) => (
                  <li key={i}>
                    {r.date} · {r.reviewer} · {r.decision}
                    <p>{r.reason}</p>
                  </li>
                ))}
              </ul>
            )}
          </details>
          <div className="pagination">
            <button disabled={page === 1} onClick={() => setPage(page - 1)}>
              Paire précédente
            </button>
            <span>
              {page} / {q.data?.total ?? 0}
            </span>
            <button
              disabled={page >= (q.data?.total ?? 0)}
              onClick={() => setPage(page + 1)}
            >
              Paire suivante
            </button>
            {mode === "synthetic" && (
              <a
                className="button secondary"
                href="/api/v1/reviews/export?mode=synthetic"
                download="synthetic-review.json"
              >
                Exporter la démo <Download size={15} />
              </a>
            )}
          </div>
        </>
      )}
    </>
  );
}
