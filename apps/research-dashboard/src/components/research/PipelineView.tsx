"use client";

import dynamic from "next/dynamic";
import { api, type Step } from "@/lib/api";
import { useData, ErrorState } from "./shared";
import { Check, Activity } from "lucide-react";
const Pipeline = dynamic(() => import("@/components/Pipeline"), { ssr: false });
export default function PipelineView() {
  const q = useData<{ steps: Step[] }>("pipeline");
  return (
    <>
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
                      s.status === "artifact_present"
                        ? "status-line"
                        : "status-line pending"
                    }
                  >
                    {s.status === "artifact_present" ? (
                      <Check size={16} />
                    ) : (
                      <Activity size={16} />
                    )}{" "}
                    {s.status === "artifact_present"
                      ? "Artefact présent"
                      : "En attente"}
                  </span>
                  <h3>{s.name}</h3>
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
