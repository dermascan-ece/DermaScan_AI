import type { Graph } from "./api";

export const GRAPH_COLORS = {
  ordinary: "#56b4e9",
  articulation: "#e69f00",
  bridge: "#009e73",
  selected: "#cc79a7",
  path: "#f0e442",
};
export const LIGHT_GRAPH_COLORS = {
  ordinary: "#0072b2",
  articulation: "#9a6700",
  bridge: "#007755",
  selected: "#8a4b70",
  path: "#796b00",
};
export function validGraph(graph: Graph): Graph {
  if (!graph || !Array.isArray(graph.nodes) || !Array.isArray(graph.edges))
    throw new Error("Graphe incomplet.");
  if (
    graph.nodes.some(
      (n) =>
        !n ||
        typeof n.id !== "string" ||
        !n.id ||
        typeof n.dataset !== "string",
    )
  )
    throw new Error("Nœud de graphe incomplet.");
  if (new Set(graph.nodes.map((n) => n.id)).size !== graph.nodes.length)
    throw new Error("Identifiants de graphe ambigus.");
  for (const [a, b] of [...graph.edges, ...(graph.bridge_edges ?? [])]) {
    if (
      ![a, b].every(
        (i) => Number.isInteger(i) && i >= 0 && i < graph.nodes.length,
      )
    )
      throw new Error("Lien hors du graphe.");
  }
  if (
    graph.coordinates &&
    (graph.coordinates.length !== graph.nodes.length ||
      graph.coordinates.some(
        (c) => c.length !== 3 || c.some((v) => !Number.isFinite(v)),
      ))
  )
    throw new Error("Coordonnées invalides.");
  return graph;
}
export function induced(graph: Graph, indices: number[]): Graph {
  validGraph(graph);
  const unique = [...new Set(indices)].filter(
    (i) => Number.isInteger(i) && i >= 0 && i < graph.nodes.length,
  );
  const map = new Map(unique.map((old, i) => [old, i]));
  return {
    ...graph,
    nodes: unique.map((i) => graph.nodes[i]),
    coordinates: graph.coordinates
      ? unique.map((i) => graph.coordinates![i])
      : undefined,
    edges: graph.edges
      .filter(([a, b]) => map.has(a) && map.has(b))
      .map(([a, b]) => [map.get(a)!, map.get(b)!]),
    bridge_edges: graph.bridge_edges
      ?.filter(([a, b]) => map.has(a) && map.has(b))
      .map(([a, b]) => [map.get(a)!, map.get(b)!]),
  };
}
export function filterGraph(
  graph: Graph,
  search: string,
  component: string,
  flag: string,
): Graph {
  const terms = search.trim().toLowerCase().split(/\s+/).filter(Boolean);
  return induced(
    graph,
    graph.nodes.flatMap((n, i) => {
      const text = (n.id + " " + n.dataset).toLowerCase();
      const matches = terms.every((t) =>
        t.startsWith("dataset:")
          ? n.dataset.toLowerCase().includes(t.slice(8))
          : t.startsWith("id:")
            ? n.id.toLowerCase().includes(t.slice(3))
            : text.includes(t),
      );
      return matches &&
        (component === "all" || String(n.component) === component) &&
        (flag === "all" || (flag === "bridge" ? n.bridge : n.articulation))
        ? [i]
        : [];
    }),
  );
}
export function shortestPath(
  graph: Graph,
  first: string,
  last: string,
): string[] {
  const from = graph.nodes.findIndex((n) => n.id === first),
    to = graph.nodes.findIndex((n) => n.id === last);
  if (from < 0 || to < 0) return [];
  const adjacency: number[][] = Array.from(
    { length: graph.nodes.length },
    () => [],
  );
  for (const [a, b] of graph.edges) {
    adjacency[a].push(b);
    adjacency[b].push(a);
  }
  const previous = new Int32Array(graph.nodes.length).fill(-1),
    queue = [from];
  previous[from] = from;
  for (let cursor = 0; cursor < queue.length; cursor++) {
    const current = queue[cursor];
    if (current === to) break;
    for (const next of adjacency[current])
      if (previous[next] === -1) {
        previous[next] = current;
        queue.push(next);
      }
  }
  if (previous[to] === -1) return [];
  const path = [to];
  while (path[path.length - 1] !== from)
    path.push(previous[path[path.length - 1]]);
  return path.reverse().map((i) => graph.nodes[i].id);
}
export function lodGraph(
  graph: Graph,
  budget: number,
  selected: string[] = [],
): Graph {
  const keep = new Set<number>();
  const selectedIds = new Set(selected);
  const components = new Set<number | undefined>();
  graph.nodes.forEach((n, i) => {
    if (keep.size < budget && selectedIds.has(n.id)) keep.add(i);
  });
  graph.nodes.forEach((n, i) => {
    if (keep.size < budget && !components.has(n.component)) {
      components.add(n.component);
      keep.add(i);
    }
  });
  for (let i = 0; i < graph.nodes.length && keep.size < budget; i++)
    if (graph.nodes[i].bridge || graph.nodes[i].articulation) keep.add(i);
  const stride = Math.max(
    1,
    graph.nodes.length / Math.max(1, budget - keep.size),
  );
  for (let i = 0; i < graph.nodes.length && keep.size < budget; i += stride)
    keep.add(Math.floor(i));
  for (let i = 0; i < graph.nodes.length && keep.size < budget; i++)
    keep.add(i);
  return induced(
    graph,
    [...keep].sort((a, b) => a - b),
  );
}
export function toggleSelection(
  previous: string[],
  id: string,
  multiple = false,
): string[] {
  return multiple
    ? previous.includes(id)
      ? previous.filter((s) => s !== id)
      : [...previous, id]
    : [id];
}
export function graphColor(
  node: Graph["nodes"][number],
  selected: string[],
  path: string[],
  palette: Record<keyof typeof GRAPH_COLORS, string> = GRAPH_COLORS,
) {
  return selected.includes(node.id)
    ? palette.selected
    : path.includes(node.id)
      ? palette.path
      : node.articulation
        ? palette.articulation
        : node.bridge
          ? palette.bridge
          : palette.ordinary;
}
export function coordinateBuffer(graph: Graph): Float32Array | null {
  validGraph(graph);
  if (!graph.coordinates) return null;
  let scale = 1;
  for (const row of graph.coordinates)
    for (const value of row) scale = Math.max(scale, Math.abs(value));
  return Float32Array.from(graph.coordinates.flat(), (v) => (3 * v) / scale);
}
