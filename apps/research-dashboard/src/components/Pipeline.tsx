"use client";
import { ReactFlow, Background, Controls } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import type { Step } from "@/lib/api";
export default function Pipeline({ steps }: { steps: Step[] }) {
  return (
    <div className="flow" role="region" aria-label="Dépendances du pipeline P2">
      <ReactFlow
        nodes={steps.map((s, i) => ({
          id: s.id,
          position: { x: (i % 4) * 230, y: Math.floor(i / 4) * 130 },
          data: {
            label:
              s.name +
              " · " +
              (s.status === "artifact_present"
                ? "artefact présent"
                : "en attente"),
          },
          style: {
            background: s.status === "artifact_present" ? "#123e3d" : "#25313d",
            color: "#fff",
            border: "1px solid #55747b",
            borderRadius: 8,
            width: 210,
          },
        }))}
        edges={steps
          .slice(1)
          .map((s, i) => ({ id: "e" + i, source: steps[i].id, target: s.id }))}
        fitView
        nodesDraggable={false}
        nodesConnectable={false}
        proOptions={{ hideAttribution: true }}
      >
        <Background />
        <Controls />
      </ReactFlow>
    </div>
  );
}
