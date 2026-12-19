import { describe, expect, it } from "vitest";
import { VIEWPORTS, clampPage, isCompactViewport, nextPage, safeRatio, SPACE_DESCRIPTORS } from "./visual-state";

describe("NextGen visual state", () => {
  it("keeps the eight spaces in a stable order", () => {
    expect(SPACE_DESCRIPTORS).toHaveLength(8);
    expect(SPACE_DESCRIPTORS.map((space) => space.id)).toEqual([
      "command", "dataset", "universe", "review", "masks", "evaluation", "pipeline", "reports",
    ]);
  });
  it("clamps invalid page indexes", () => {
    expect(clampPage(-4)).toBe(0);
    expect(clampPage(99)).toBe(7);
    expect(clampPage(2.8)).toBe(2);
  });
  it("moves presentation navigation without leaving the workspace", () => {
    expect(nextPage(0, -1)).toBe(0);
    expect(nextPage(6, 1)).toBe(7);
    expect(nextPage(7, 1)).toBe(7);
  });
  it("detects compact layouts at the shared breakpoint", () => {
    expect(isCompactViewport(800)).toBe(true);
    expect(isCompactViewport(801)).toBe(false);
    expect(isCompactViewport(Number.NaN)).toBe(false);
  });
  it("bounds progress ratios instead of rendering invalid widths", () => {
    expect(safeRatio(5, 10)).toBe(0.5);
    expect(safeRatio(20, 10)).toBe(1);
    expect(safeRatio(-1, 10)).toBe(0);
  });
  it("keeps the requested responsive test matrix explicit", () => {
    expect(VIEWPORTS).toContain(390);
    expect(VIEWPORTS).toContain(1440);
    expect(VIEWPORTS).toHaveLength(10);
  });
});
