import { describe, it, expect } from "vitest";
import {
  graphColor,
  GRAPH_COLORS,
  LIGHT_GRAPH_COLORS,
  induced,
  filterGraph,
  shortestPath,
  toggleSelection,
  lodGraph,
  validGraph,
  coordinateBuffer,
} from "./graph";
import type { Graph } from "./api";
const graph: Graph = {
  nodes: [
    { id: "a", dataset: "ham", component: 0 },
    { id: "b", dataset: "ham", component: 0, bridge: true },
    { id: "c", dataset: "isic", component: 0, articulation: true },
    { id: "d", dataset: "isic", component: 1 },
  ],
  edges: [
    [0, 1],
    [1, 2],
  ],
  synthetic: true,
  layout_semantics: "Generated unit fixture",
};
describe("induced authorized representation", () => {
  it("remaps visual bridges and never exports a bridge to an omitted node", () => {
    const sub = induced(
      {
        ...graph,
        bridge_edges: [
          [0, 1],
          [1, 2],
        ],
      },
      [2, 1],
    );
    expect(sub.bridge_edges).toEqual([[1, 0]]);
    expect(() => validGraph({ ...graph, bridge_edges: [[0, 9]] })).toThrow();
  });
  it("keeps all nodes when detail exceeds the graph and handles an empty graph", () => {
    expect(lodGraph(graph, 100).nodes).toHaveLength(graph.nodes.length);
    expect(lodGraph({ ...graph, nodes: [], edges: [] }, 10).nodes).toEqual([]);
    expect(lodGraph(graph, 0).nodes).toEqual([]);
    expect(coordinateBuffer(graph)).toBeNull();
  });
  it("honors selection, path and structural color precedence in both themes", () => {
    const node = {
      id: "a",
      dataset: "generated",
      bridge: true,
      articulation: true,
    };
    for (const palette of [GRAPH_COLORS, LIGHT_GRAPH_COLORS]) {
      expect(graphColor(node, ["a"], ["a"], palette)).toBe(palette.selected);
      expect(graphColor(node, [], ["a"], palette)).toBe(palette.path);
      expect(graphColor(node, [], [], palette)).toBe(palette.articulation);
      expect(
        graphColor({ ...node, articulation: false }, [], [], palette),
      ).toBe(palette.bridge);
      expect(
        graphColor(
          { ...node, articulation: false, bridge: false },
          [],
          [],
          palette,
        ),
      ).toBe(palette.ordinary);
    }
  });
  it("uses non-text point colors with contrast of at least 3 against their canvas", () => {
    const luminance = (color: string) => {
      const channels = color
        .slice(1)
        .match(/../g)!
        .map((v) => parseInt(v, 16) / 255)
        .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
      return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722;
    };
    for (const [palette, background] of [
      [GRAPH_COLORS, "#111b26"],
      [LIGHT_GRAPH_COLORS, "#f4f8fa"],
    ] as const) {
      for (const color of Object.values(palette)) {
        const a = luminance(color),
          b = luminance(background);
        expect(
          (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05),
        ).toBeGreaterThanOrEqual(3);
      }
    }
  });
  it("never retains an edge with a missing endpoint", () => {
    const visible = induced(graph, [0, 2, 3]);
    expect(visible.nodes.map((n) => n.id)).toEqual(["a", "c", "d"]);
    expect(visible.edges).toEqual([]);
  });
  it("remaps both endpoints after reordered selection", () =>
    expect(induced(graph, [2, 1]).edges).toEqual([[1, 0]]));
  it("deduplicates and discards invalid subset indices", () =>
    expect(induced(graph, [2, 2, -1, 999, NaN]).nodes.map((n) => n.id)).toEqual(
      ["c"],
    ));
  it("keeps coordinates aligned with the same nodes", () =>
    expect(
      induced(
        {
          ...graph,
          coordinates: [
            [1, 0, 0],
            [2, 0, 0],
            [3, 0, 0],
            [4, 0, 0],
          ],
        },
        [2, 0],
      ).coordinates,
    ).toEqual([
      [3, 0, 0],
      [1, 0, 0],
    ]));
  it("combines text, dataset, component and structural filters", () =>
    expect(
      filterGraph(graph, "dataset:ham id:b", "0", "bridge").nodes.map(
        (n) => n.id,
      ),
    ).toEqual(["b"]));
  it("handles empty filters without changing graph connectivity", () =>
    expect(filterGraph(graph, "", "all", "all").edges).toEqual(graph.edges));
  it("finds a shortest unweighted path without inventing connectivity", () => {
    expect(shortestPath(graph, "a", "c")).toEqual(["a", "b", "c"]);
    expect(shortestPath(graph, "a", "d")).toEqual([]);
  });
  it("accepts a self path and rejects unknown endpoints", () => {
    expect(shortestPath(graph, "b", "b")).toEqual(["b"]);
    expect(shortestPath(graph, "x", "b")).toEqual([]);
  });
  it("supports additive and subtractive multiple selection", () => {
    expect(toggleSelection(["a"], "b", true)).toEqual(["a", "b"]);
    expect(toggleSelection(["a", "b"], "a", true)).toEqual(["b"]);
    expect(toggleSelection(["a"], "b")).toEqual(["b"]);
  });
  it("keeps selected nodes in a bounded level of detail", () => {
    const lod = lodGraph(graph, 2, ["d"]);
    expect(lod.nodes).toHaveLength(2);
    expect(lod.nodes.some((n) => n.id === "d")).toBe(true);
    expect(() => validGraph(lod)).not.toThrow();
  });
  it.each([NaN, Infinity, -Infinity])(
    "rejects non-finite PCA coordinates %s",
    (value) =>
      expect(() =>
        validGraph({
          ...graph,
          coordinates: [
            [value, 0, 0],
            [0, 0, 0],
            [0, 0, 0],
            [0, 0, 0],
          ],
        }),
      ).toThrow(/Coordonnées/),
  );
  it("rejects duplicated identifiers and out-of-range links", () => {
    expect(() =>
      validGraph({ ...graph, nodes: [graph.nodes[0], graph.nodes[0]] }),
    ).toThrow();
    expect(() => validGraph({ ...graph, edges: [[0, 4]] })).toThrow();
  });
  it("rejects incomplete node contracts", () =>
    expect(() =>
      validGraph({ ...graph, nodes: [{} as Graph["nodes"][number]] }),
    ).toThrow());
  it("normalizes a 50k coordinate buffer without spreading arguments on the stack", () => {
    const nodes = Array.from({ length: 50000 }, (_, i) => ({
      id: String(i),
      dataset: "generated",
    }));
    const buffer = coordinateBuffer({
      ...graph,
      nodes,
      edges: [],
      coordinates: nodes.map((_, i) => [i, -i, i * 0.5]),
    })!;
    expect(buffer).toHaveLength(150000);
    expect(buffer[149997]).toBeCloseTo(3);
  });
  it("differentially preserves exactly the induced edges for deterministic subsets", () => {
    for (let seed = 1; seed < 64; seed++) {
      const indices = graph.nodes.flatMap((_, i) =>
        seed & (1 << i) ? [i] : [],
      );
      const sub = induced(graph, indices),
        ids = new Set(sub.nodes.map((n) => n.id));
      const expected = graph.edges
        .filter(
          ([a, b]) => ids.has(graph.nodes[a].id) && ids.has(graph.nodes[b].id),
        )
        .map(([a, b]) => [graph.nodes[a].id, graph.nodes[b].id]);
      expect(
        sub.edges.map(([a, b]) => [sub.nodes[a].id, sub.nodes[b].id]),
      ).toEqual(expected);
    }
  });
});
