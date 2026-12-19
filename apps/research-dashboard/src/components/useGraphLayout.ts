"use client";
import { useState, useEffect } from "react";
import type { Graph } from "@/lib/api";
import { coordinateBuffer } from "@/lib/graph";

export function useGraphLayout(graph: Graph) {
  const [state, setState] = useState<{
    graph: Graph;
    positions?: Float32Array;
    error?: string;
  }>();
  useEffect(() => {
    let active = true;
    try {
      const positions = coordinateBuffer(graph);
      if (positions) {
        setState({ graph, positions });
        return;
      }
      const worker = new Worker("/graph-worker.js", { type: "module" });
      worker.onmessage = (e) => {
        if (active)
          setState({ graph, positions: e.data.positions, error: e.data.error });
      };
      worker.onerror = () => {
        if (active) setState({ graph, error: "Disposition indisponible" });
      };
      worker.postMessage({ count: graph.nodes.length, edges: graph.edges });
      return () => {
        active = false;
        worker.terminate();
      };
    } catch (e) {
      setState({ graph, error: (e as Error).message });
    }
  }, [graph]);
  return state?.graph === graph ? state : undefined;
}
