// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { it, expect, vi } from "vitest";
import { render, fireEvent } from "@testing-library/react";
import Graph2D from "./Graph2D";
import type { Graph } from "@/lib/api";
vi.mock("./useGraphLayout", () => ({
  useGraphLayout: () => ({
    positions: new Float32Array([10, 20, 0, 12, 22, 0]),
  }),
}));
it("centers translated coordinates, fits the viewport and picks the drawn node", () => {
  const arc = vi.fn(),
    onSelect = vi.fn(),
    disconnect = vi.fn();
  const context = {
    scale: vi.fn(),
    clearRect: vi.fn(),
    beginPath: vi.fn(),
    moveTo: vi.fn(),
    lineTo: vi.fn(),
    stroke: vi.fn(),
    arc,
    fill: vi.fn(),
  };
  const spy = vi
    .spyOn(HTMLCanvasElement.prototype, "getContext")
    .mockReturnValue(context as unknown as CanvasRenderingContext2D);
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      disconnect = disconnect;
    },
  );
  const graph = {
    nodes: [{ id: "generated-a" }, { id: "generated-b" }],
    edges: [[0, 1]],
  } as Graph;
  const view = render(
    <Graph2D graph={graph} selected={[]} path={[]} onSelect={onSelect} />,
  );
  const [a, b] = arc.mock.calls;
  expect((a[0] + b[0]) / 2).toBeCloseTo(500);
  expect((a[1] + b[1]) / 2).toBeCloseTo(240);
  expect(Math.abs(a[1] - b[1])).toBeCloseTo(480 * 0.88);
  fireEvent.click(
    view.getByRole("img", { name: "Vue 2D illustrative des relations" }),
    { clientX: a[0], clientY: a[1] },
  );
  expect(onSelect).toHaveBeenCalledWith("generated-a", false);
  view.unmount();
  expect(disconnect).toHaveBeenCalled();
  spy.mockRestore();
  vi.unstubAllGlobals();
});
