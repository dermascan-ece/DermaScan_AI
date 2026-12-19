// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { afterEach, it, expect, vi } from "vitest";
import { render, screen, waitFor, cleanup } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import ReferenceGate, { useReference, referenceUrl } from "./ReferenceGate";
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
function child() {
  return <span>PRIVATE CHILD</span>;
}
function wrapper(node: React.ReactNode) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return {
    client,
    ...render(
      <QueryClientProvider client={client}>{node}</QueryClientProvider>,
    ),
  };
}
it("keeps synthetic fixtures independent even if real references are unavailable", () => {
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  wrapper(<ReferenceGate mode="synthetic">{child()}</ReferenceGate>);
  expect(screen.getByText("PRIVATE CHILD")).toBeVisible();
  expect(fetch).not.toHaveBeenCalled();
});
it("does not render a previous catalogue while the reference is loading", () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(() => new Promise(() => {})),
  );
  wrapper(<ReferenceGate mode="real">{child()}</ReferenceGate>);
  expect(screen.queryByText("PRIVATE CHILD")).not.toBeInTheDocument();
  expect(screen.getByRole("status")).toHaveTextContent("Validation");
});
it.each(["invalid", "unavailable"])(
  "fails closed for %s references",
  async (status) => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => ({
        ok: true,
        json: async () => ({ token: "x", status, approved: false }),
      })),
    );
    wrapper(<ReferenceGate mode="real">{child()}</ReferenceGate>);
    await screen.findByRole("alert");
    expect(screen.queryByText("PRIVATE CHILD")).not.toBeInTheDocument();
  },
);
it("changes the child authorization context when a new partition activates", async () => {
  let token = "first";
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => ({
      ok: true,
      json: async () => ({ token, status: "candidate", approved: false }),
    })),
  );
  function Current() {
    return <span>{useReference()}</span>;
  }
  const { client } = wrapper(
    <ReferenceGate mode="real">
      <Current />
    </ReferenceGate>,
  );
  await screen.findByText("first");
  token = "second";
  await client.invalidateQueries({ queryKey: ["scientific-reference"] });
  await screen.findByText("second");
  expect(screen.queryByText("first")).not.toBeInTheDocument();
  await waitFor(() =>
    expect(client.getQueryData(["scientific-reference"])).toMatchObject({
      token: "second",
    }),
  );
});
it("binds image/export URLs to the selected scientific reference", () => {
  expect(referenceUrl("/api/v1/images/x?mode=real", "hash")).toBe(
    "/api/v1/images/x?mode=real&reference=hash",
  );
  expect(referenceUrl("/api/v1/catalogue/export", "a b")).toContain(
    "?reference=a%20b",
  );
});
