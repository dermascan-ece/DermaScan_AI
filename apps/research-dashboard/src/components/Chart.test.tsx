// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { it, expect, vi } from "vitest";
import { render, act } from "@testing-library/react";
import Chart from "./Chart";
const mocks = vi.hoisted(() => ({
  setOption: vi.fn(),
  resize: vi.fn(),
  dispose: vi.fn(),
}));
vi.mock("echarts/core", () => ({ use: vi.fn(), init: vi.fn(() => mocks) }));
it("updates chart colors with the theme and disposes resources on unmount", async () => {
  const disconnect = vi.fn();
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      disconnect = disconnect;
    },
  );
  const view = render(<Chart label="Generated chart" option={{}} />);
  expect(view.getByRole("img", { name: "Generated chart" })).toBeVisible();
  await act(async () => {
    document.documentElement.dataset.theme = "light";
  });
  expect(mocks.setOption).toHaveBeenLastCalledWith(
    expect.objectContaining({
      textStyle: expect.objectContaining({ color: "#334a57" }),
    }),
  );
  view.unmount();
  expect(mocks.dispose).toHaveBeenCalledOnce();
  expect(disconnect).toHaveBeenCalled();
  vi.unstubAllGlobals();
});
