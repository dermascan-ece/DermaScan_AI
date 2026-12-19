"use client";

import dynamic from "next/dynamic";
import { api, type Step, type Mode } from "@/lib/api";
import { PIPELINE_LABELS } from "@/lib/scientific-display";
import { useData, ErrorState, SpaceIntro } from "./shared";
import { Check, Activity } from "lucide-react";
const Pipeline = dynamic(() => import("@/components/Pipeline"), {
  ssr: false,
  loading: () => (
    <div className="flow" role="status">
      Chargement du pipeline…
    </div>
  ),
});
export default function PipelineView({ mode = "real" }: { mode?: Mode }) {
  const q = useData<{ steps: Step[] }>("pipeline?mode=" + mode);
  return (
    <>
      <SpaceIntro eyebrow="06 / PIPELINE EXPLORER" title="Une progression n'est valide que par sa preuve" description="Sélectionne une étape pour inspecter son état réel, son empreinte et la condition qui bloque éventuellement la suite." meta={mode === "synthetic" ? "Pipeline de démonstration" : "Pipeline référencé"} />
      {q.isError ? (
        <ErrorState error={q.error} retry={() => q.refetch()} />
      ) : (
        q.data && (
          <>
            <section className="panel">
              <Pipeline steps={q.data.steps} />
              <p className="muted">
                Un artefact présent ne prouve pas une nouvelle exécution. Aucun
                traitement sensible n’est déclenché depuis cette vue.
              </p>
            </section>
            <div className="pipeline-list">
              {q.data.steps.map((s) => (
                <section className="panel" key={s.id}>
                  <span
                    className={
                      ["verified", "approved", "frozen"].includes(s.status)
                        ? "status-line"
                        : "status-line pending"
                    }
                  >
                    {["verified", "approved", "frozen"].includes(s.status) ? (
                      <Check size={16} />
                    ) : (
                      <Activity size={16} />
                    )}{" "}
                    {PIPELINE_LABELS[s.status] ?? "État non reconnu"}
                  </span>
                  <h2 className="scientific-heading">{s.name}</h2>
                  <p>{s.evidence}</p>
                  <p>
                    {s.modified_utc
                      ? new Date(s.modified_utc).toLocaleString("fr-FR")
                      : "Exécution non vérifiée"}
                  </p>
                  <code>{s.sha256?.slice(0, 24) || "—"}</code>
                  <p className="muted">
                    Durée : {s.duration_seconds ?? "indisponible"}
                  </p>
                </section>
              ))}
            </div>
          </>
        )
      )}
    </>
  );
}
