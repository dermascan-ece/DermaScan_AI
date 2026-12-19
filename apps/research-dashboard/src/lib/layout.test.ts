import { describe, it, expect } from "vitest";
import { layoutGraph } from "../../public/layout-kernel.js";
describe("visual layout contract", () => {
  it("is deterministic, finite and preserves observation count", () => {
    const p = layoutGraph(10000, [
      [0, 1],
      [1, 2],
    ]);
    expect(p).toHaveLength(10000);
    expect(p.every((v) => v.every(Number.isFinite))).toBe(true);
    expect(layoutGraph(5, [[0, 1]])).toEqual(layoutGraph(5, [[0, 1]]));
  });
  it("accepts empty graphs but rejects unknown indices", () => {
    expect(layoutGraph(0, [])).toEqual([]);
    expect(() => layoutGraph(2, [[0, 3]])).toThrow();
  });
});
