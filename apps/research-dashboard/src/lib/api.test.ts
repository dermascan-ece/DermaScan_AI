import { afterEach, it, expect, vi } from "vitest";
import { api } from "./api";
afterEach(() => vi.unstubAllGlobals());
it.each([
  "overview?mode=real",
  "catalogue?mode=real",
  "reviews?mode=real",
  "pipeline",
  "references",
])("rejects incomplete %s responses", async (path) => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => ({ ok: true, json: async () => ({}) })),
  );
  await expect(api(path)).rejects.toThrow(/incomplet/);
});
it("binds real requests to their scientific token and disables browser caching", async () => {
  const fetch = vi.fn(async () => ({
    ok: true,
    json: async () => ({ items: [], total: 0 }),
  }));
  vi.stubGlobal("fetch", fetch);
  await api("catalogue?mode=real", undefined, undefined, "current");
  expect(fetch).toHaveBeenCalledWith(
    "/api/v1/catalogue?mode=real",
    expect.objectContaining({
      cache: "no-store",
      headers: { "X-P2-Reference": "current" },
    }),
  );
});
it("distinguishes partition changes from vote conflicts", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => ({
      ok: false,
      status: 409,
      json: async () => ({
        error: { code: "reference_changed", message: "changed" },
      }),
    })),
  );
  await expect(api("catalogue?mode=real")).rejects.toThrow(
    /Référence scientifique modifiée/,
  );
});
it("never labels an invalid graph as usable", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => ({
      ok: true,
      json: async () => ({
        nodes: [{ id: "x", dataset: "generated" }],
        edges: [[0, 2]],
      }),
    })),
  );
  await expect(api("graph?mode=synthetic")).rejects.toThrow(/Lien hors/);
});
