"use client";
import { useEffect, useRef, useState } from "react";
import type { Graph } from "@/lib/api";
import { graphColor, GRAPH_COLORS, LIGHT_GRAPH_COLORS } from "@/lib/graph";
import { useGraphLayout } from "./useGraphLayout";

export default function Graph2D({
  graph,
  selected,
  path,
  onSelect,
}: {
  graph: Graph;
  selected: string[];
  path: string[];
  onSelect: (id: string, multiple?: boolean) => void;
}) {
  const canvas = useRef<HTMLCanvasElement>(null),
    layout = useGraphLayout(graph);
  const [zoom, setZoom] = useState(1),
    [cursor, setCursor] = useState(0);
  const bounds = useRef({ scale: 1, x: 0, y: 0, width: 1000, height: 480 });
  useEffect(() => {
    const element = canvas.current,
      positions = layout?.positions;
    if (!element || !positions) return;
    const draw = () => {
      const palette =
        document.documentElement.dataset.theme === "light"
          ? LIGHT_GRAPH_COLORS
          : GRAPH_COLORS;
      const width = element.clientWidth || 1000,
        height = 480,
        ratio = Math.min(2, window.devicePixelRatio || 1);
      element.width = width * ratio;
      element.height = height * ratio;
      const ctx = element.getContext("2d");
      if (!ctx) return;
      ctx.scale(ratio, ratio);
      let minX = Infinity,
        maxX = -Infinity,
        minY = Infinity,
        maxY = -Infinity;
      for (let i = 0; i < positions.length; i += 3) {
        minX = Math.min(minX, positions[i]);
        maxX = Math.max(maxX, positions[i]);
        minY = Math.min(minY, positions[i + 1]);
        maxY = Math.max(maxY, positions[i + 1]);
      }
      const centerX = positions.length ? (minX + maxX) / 2 : 0,
        centerY = positions.length ? (minY + maxY) / 2 : 0,
        scale =
          Math.min(
            (width * 0.88) / Math.max(0.02, maxX - minX),
            (height * 0.88) / Math.max(0.02, maxY - minY),
          ) * zoom,
        originX = width / 2 - centerX * scale,
        originY = height / 2 + centerY * scale;
      bounds.current = { scale, x: originX, y: originY, width, height };
      const xy = (i: number) => [
        originX + positions[i * 3] * scale,
        originY - positions[i * 3 + 1] * scale,
      ];
      ctx.clearRect(0, 0, width, height);
      const onPath = new Set(
        path.slice(1).map((id, i) => [path[i], id].sort().join("|")),
      );
      for (const highlight of [false, true]) {
        if (highlight && onPath.size === 0) continue;
        ctx.beginPath();
        ctx.strokeStyle = highlight ? palette.path : "#4d7480";
        ctx.lineWidth = highlight ? 2 : 0.6;
        ctx.globalAlpha = highlight ? 1 : 0.35;
        for (const [a, b] of graph.edges) {
          if (
            (onPath.size > 0 &&
              onPath.has(
                [graph.nodes[a].id, graph.nodes[b].id].sort().join("|"),
              )) !== highlight
          )
            continue;
          const [x, y] = xy(a),
            [xx, yy] = xy(b);
          ctx.moveTo(x, y);
          ctx.lineTo(xx, yy);
        }
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
      graph.nodes.forEach((n, i) => {
        const [x, y] = xy(i);
        ctx.beginPath();
        ctx.fillStyle = graphColor(n, selected, path, palette);
        ctx.arc(x, y, selected.includes(n.id) ? 5 : 2, 0, Math.PI * 2);
        ctx.fill();
      });
    };
    draw();
    const observer = new ResizeObserver(draw);
    const theme = new MutationObserver(draw);
    theme.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme"],
    });
    observer.observe(element);
    return () => {
      observer.disconnect();
      theme.disconnect();
    };
  }, [graph, layout, zoom, selected, path]);
  function pick(x: number, y: number) {
    if (!layout?.positions) return;
    const b = bounds.current;
    let best = -1,
      distance = 14 ** 2;
    for (let i = 0; i < graph.nodes.length; i++) {
      const dx = b.x + layout.positions[i * 3] * b.scale - x,
        dy = b.y - layout.positions[i * 3 + 1] * b.scale - y,
        d = dx * dx + dy * dy;
      if (d < distance) {
        distance = d;
        best = i;
      }
    }
    return best >= 0 ? graph.nodes[best].id : undefined;
  }
  if (layout?.error) return <p role="alert">{layout.error}</p>;
  return (
    <div>
      <div className="graph-controls">
        <button
          onClick={() => setZoom((z) => Math.min(8, z * 1.3))}
          aria-label="Agrandir le graphe"
        >
          +
        </button>
        <button
          onClick={() => setZoom((z) => Math.max(0.25, z / 1.3))}
          aria-label="Réduire le graphe"
        >
          −
        </button>
        <button onClick={() => setZoom(1)}>Réinitialiser la vue</button>
        <span>
          {graph.nodes.length} nœuds / {graph.edges.length} liens dessinés
        </span>
      </div>
      <div className="graph-plot">
        <p
          className={
            "graph-layout-status" + (layout?.positions ? " graph-layout-ready" : "")
          }
          role="status"
          aria-live="polite"
        >
          {layout?.positions ? "Disposition prête." : "Calcul de la disposition…"}
        </p>
        <canvas
          ref={canvas}
          data-layout-ready={!!layout?.positions}
          className="graph-2d"
          style={{ width: "100%", height: 480 }}
          tabIndex={0}
          role="img"
          aria-label="Vue 2D illustrative des relations"
          aria-description="Flèches pour parcourir, Entrée pour sélectionner, Maj pour une sélection multiple."
          onClick={(e) => {
            const box = e.currentTarget.getBoundingClientRect();
            const id = pick(e.clientX - box.left, e.clientY - box.top);
            if (id) onSelect(id, e.shiftKey);
          }}
          onKeyDown={(e) => {
            if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
              e.preventDefault();
              const next = Math.max(
                0,
                Math.min(
                  graph.nodes.length - 1,
                  cursor + (e.key === "ArrowRight" ? 1 : -1),
                ),
              );
              setCursor(next);
              if (graph.nodes[next]) onSelect(graph.nodes[next].id, e.shiftKey);
            }
            if ((e.key === "Enter" || e.key === " ") && graph.nodes[cursor]) {
              e.preventDefault();
              onSelect(graph.nodes[cursor].id, e.shiftKey);
            }
          }}
        />
      </div>
    </div>
  );
}
