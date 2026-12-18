"use client";
import { useMemo, useState } from "react";
import { ReactFlow, Background, Controls } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import type { Step } from "@/lib/api";
import { PIPELINE_LABELS } from "@/lib/scientific-display";
import { ChevronRight, CircleAlert, Database, Link2, ShieldCheck } from "lucide-react";

export function pipelineTone(status: string) {
  if (["verified", "approved", "frozen"].includes(status)) return "verified";
  if (["invalid", "stale"].includes(status)) return "invalid";
  if (["blocked", "human_pending", "unavailable"].includes(status)) return "blocked";
  return "pending";
}

export default function Pipeline({ steps }: { steps: Step[] }) {
  const [selectedId, setSelectedId] = useState(steps[0]?.id ?? "");
  const selected = useMemo(
    () => steps.find((step) => step.id === selectedId) ?? steps[0],
    [selectedId, steps],
  );
  const selectedIndex = selected ? steps.indexOf(selected) : -1;
  return (
    <div className="pipeline-explorer" role="region" aria-label="Dépendances du pipeline P2">
      <ReactFlow
        nodes={steps.map((s, i) => ({
          id: s.id,
          position: { x: (i % 4) * 230, y: Math.floor(i / 4) * 130 },
          data: {
            label:
              s.name +
              " · " +
              (PIPELINE_LABELS[s.status] ?? "état non reconnu"),
          },
          ariaLabel: `${s.name} · ${PIPELINE_LABELS[s.status] ?? "état non reconnu"}`,
          selected: s.id === selectedId,
          style: {
            background: ["verified", "approved", "frozen"].includes(s.status)
              ? "#123e3d"
              : ["invalid", "stale"].includes(s.status)
                ? "#762a3a"
                : "#25313d",
            color: "#fff",
            border: "1px solid #55747b",
            borderRadius: 8,
            width: 210,
          },
        }))}
        edges={steps
          .slice(1)
          .map((s, i) => ({ id: "e" + i, source: steps[i].id, target: s.id, animated: s.id === selectedId }))}
        onNodeClick={(_, node) => setSelectedId(node.id)}
        fitView
        nodesDraggable={false}
        nodesConnectable={false}
        proOptions={{ hideAttribution: true }}
      >
        <Background />
        <Controls />
      </ReactFlow>
      <div className="pipeline-step-list" role="list" aria-label="Étapes sélectionnables">
        {steps.map((step, index) => (
          <button
            key={step.id}
            className={`pipeline-step ${selectedId === step.id ? "active" : ""}`}
            aria-pressed={selectedId === step.id}
            onClick={() => setSelectedId(step.id)}
          >
            <span className={`pipeline-dot ${pipelineTone(step.status)}`} />
            <span><strong>{String(index + 1).padStart(2, "0")} · {step.name}</strong><small>{PIPELINE_LABELS[step.status] ?? step.status}</small></span>
            <ChevronRight size={14} />
          </button>
        ))}
      </div>
      {selected && (
        <aside className={`pipeline-details ${pipelineTone(selected.status)}`} aria-live="polite">
          <div className="panel-top"><div><span className="eyebrow">ÉTAPE {String(selectedIndex + 1).padStart(2, "0")}</span><h3>{selected.name}</h3></div><span className="tag">{PIPELINE_LABELS[selected.status] ?? selected.status}</span></div>
          <p>{selected.evidence}</p>
          <dl className="pipeline-facts">
            <div><dt><ShieldCheck size={14} /> Statut réel</dt><dd>{selected.status}</dd></div>
            <div><dt><Database size={14} /> Preuve</dt><dd>{selected.sha256 ? `${selected.sha256.slice(0, 16)}…` : "Empreinte indisponible"}</dd></div>
            <div><dt><Link2 size={14} /> Dépendance</dt><dd>{selectedIndex > 0 ? steps[selectedIndex - 1].name : "Source locale"}</dd></div>
            <div><dt><CircleAlert size={14} /> Condition</dt><dd>{["invalid", "stale", "blocked"].includes(selected.status) ? "Résolution humaine requise" : "Aucune erreur enregistrée"}</dd></div>
          </dl>
        </aside>
      )}
    </div>
  );
}
