"use client";
import { ReactFlow, Background, Controls } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import type { Step } from "@/lib/api";
import { PIPELINE_LABELS } from "@/lib/scientific-display";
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
              (PIPELINE_LABELS[s.status] ?? "état non reconnu"),
          },
          style: {
            background: ["verified", "approved", "frozen"].includes(s.status)
              ? "#123e3d"
              : s.status === "invalid"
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
