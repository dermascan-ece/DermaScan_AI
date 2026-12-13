import { chromium } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";
import { rawKernel } from "./gpu-raw-kernels.mjs";
const base = process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:8535";
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base)) throw Error("Loopback only");
const output = path.resolve("../../reports/verification/advanced-gpu.json");
const browser = await chromium.launch({ channel: "chrome" });
const context = await browser.newContext({
  viewport: { width: 1440, height: 1000 },
  reducedMotion: "reduce",
});
const page = await context.newPage();
const cdp = await page.context().newCDPSession(page);
await cdp.send("Performance.enable");
const results = [],
  errors = [];
page.on("pageerror", (e) => errors.push(e.message));
await page.addInitScript(() => {
  globalThis.__renderFrames = { canvas2d: 0, webgl: 0 };
  const clear = CanvasRenderingContext2D.prototype.clearRect;
  CanvasRenderingContext2D.prototype.clearRect = function (...args) {
    if (this.canvas.classList.contains("graph-2d"))
      globalThis.__renderFrames.canvas2d++;
    return clear.apply(this, args);
  };
  const draw = WebGL2RenderingContext.prototype.drawElementsInstanced;
  WebGL2RenderingContext.prototype.drawElementsInstanced = function (...args) {
    globalThis.__renderFrames.webgl++;
    return draw.apply(this, args);
  };
});
let fixture;
await page.route("**/api/v1/graph?*", (r) => r.fulfill({ json: fixture }));
await page.route("**/api/v1/graph/components?*", (r) =>
  r.fulfill({
    json: {
      synthetic: true,
      components: [{ id: 0, nodes: fixture.nodes.length }],
    },
  }),
);
function generated(n) {
  const nodes = Array.from({ length: n }, (_, i) => ({
    id: "generated-" + i,
    dataset: "generated-performance",
    component: Math.floor(i / 200),
  }));
  const coordinates = nodes.map((_, i) =>
    i === 0
      ? [0, 0, 0]
      : [
          Math.cos(i * 2.399963) * Math.sqrt(i / n) * 3,
          Math.sin(i * 2.399963) * Math.sqrt(i / n) * 3,
          Math.sin(i * 0.07),
        ],
  );
  const edges = [];
  for (let i = 1; i < n; i++) {
    if (i % 200) edges.push([i - 1, i]);
    if (i % 200 >= 5 && i % 5 === 0) edges.push([i - 5, i]);
  }
  return {
    nodes,
    edges,
    coordinates,
    synthetic: true,
    layout_semantics:
      "Fixed generated benchmark coordinates, no medical interpretation",
  };
}
async function heap() {
  const m = (await cdp.send("Performance.getMetrics")).metrics;
  return m.find((v) => v.name === "JSHeapUsedSize")?.value ?? null;
}
async function frames(kind) {
  return page.evaluate(async (kind) => {
    const start = performance.now(),
      samples = [],
      before = { ...globalThis.__renderFrames };
    let last = start;
    await new Promise((resolve) => {
      function step(now) {
        if (now > last) samples.push(now - last);
        last = now;
        if (kind === "2d") {
          const button = document.querySelector(
            '[aria-label="' +
              (samples.length % 2
                ? "Agrandir le graphe"
                : "Réduire le graphe") +
              '"]',
          );
          button?.click();
        }
        if (samples.length >= 120 || now - start > 15000) resolve();
        else requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    });
    const ordered = samples.slice(5).sort((a, b) => a - b),
      median = ordered[Math.floor(ordered.length / 2)];
    return {
      median_frame_ms: median,
      median_fps: 1000 / median,
      frames_sampled: samples.length,
      wall_ms: performance.now() - start,
      actual_draws:
        globalThis.__renderFrames[kind === "2d" ? "canvas2d" : "webgl"] -
        before[kind === "2d" ? "canvas2d" : "webgl"],
    };
  }, kind);
}
try {
  for (const n of [1000, 5000, 10000, 25000, 50000]) {
    fixture = generated(n);
    for (const mode of ["2d_full", "webgl_lod_5000", "webgl_lod_10000"]) {
      const start = performance.now();
      await page.goto(base + "/universe/?mode=synthetic");
      await page
        .getByLabel("Niveau de détail")
        .selectOption(
          mode === "2d_full"
            ? "100000"
            : mode.endsWith("5000")
              ? "5000"
              : "10000",
        );
      if (mode !== "2d_full")
        await page
          .getByRole("button", { name: "Explorer en 3D", exact: true })
          .click();
      const canvas = page.locator(
        mode === "2d_full" ? "canvas.graph-2d" : ".canvas canvas",
      );
      await canvas.waitFor({ timeout: 30000 });
      await canvas.scrollIntoViewIfNeeded();
      if (mode === "2d_full") await page.waitForTimeout(300);
      else
        await page.waitForFunction(
          () =>
            !!document
              .querySelector("[data-render-stats]")
              ?.getAttribute("data-render-stats"),
        );
      const load_ms = performance.now() - start,
        before = await heap();
      const box = await canvas.boundingBox(),
        pickStart = performance.now();
      await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
      let pick_ms = null;
      try {
        await page.waitForFunction(
          () =>
            document.querySelector("select") &&
            [...document.querySelectorAll("label")]
              .find((l) => l.textContent.startsWith("Nœud sélectionné"))
              ?.querySelector("select")
              ?.value?.startsWith("generated-"),
          {},
          { timeout: 2000 },
        );
        pick_ms = performance.now() - pickStart;
      } catch {}
      if (mode !== "2d_full")
        await page.getByRole("button", { name: "Rotation continue" }).click();
      const render = await frames(mode === "2d_full" ? "2d" : "webgl");
      const renderer =
        mode === "2d_full"
          ? null
          : await canvas.evaluate((canvas) => {
              const gl = canvas.getContext("webgl2"),
                extension = gl?.getExtension("WEBGL_debug_renderer_info");
              return {
                vendor: extension
                  ? gl.getParameter(extension.UNMASKED_VENDOR_WEBGL)
                  : null,
                renderer: extension
                  ? gl.getParameter(extension.UNMASKED_RENDERER_WEBGL)
                  : null,
              };
            });
      results.push({
        source_nodes: n,
        source_edges: fixture.edges.length,
        mode,
        visible_nodes:
          mode === "2d_full"
            ? n
            : Math.min(n, mode.endsWith("5000") ? 5000 : 10000),
        load_ms,
        selection_end_to_end_ms: pick_ms,
        rotation: mode !== "2d_full",
        ...render,
        js_heap_before: before,
        js_heap_after: await heap(),
        renderer,
        engine_stats:
          mode === "2d_full"
            ? null
            : await page
                .locator("[data-render-stats]")
                .getAttribute("data-render-stats"),
        gpu_memory_bytes: null,
        gpu_utilization_percent: null,
      });
      await fs.writeFile(
        output,
        JSON.stringify({ results, errors, complete: false }, null, 2),
      );
    }
  }
  // Actual loss/recreation and actual tab visibility, on the production Three scene.
  await page.getByRole("button", { name: "Rotation continue" }).click();
  const loss = await page.locator(".canvas canvas").evaluate((canvas) => {
    const gl = canvas.getContext("webgl2"),
      extension = gl?.getExtension("WEBGL_lose_context");
    if (extension) {
      extension.loseContext();
      return true;
    }
    return false;
  });
  let recreated = false;
  if (loss) {
    await page.getByRole("button", { name: "Relancer le rendu GPU" }).click();
    await page.locator(".canvas canvas").waitFor();
    recreated = true;
  }
  const other = await page.context().newPage();
  await other.goto("about:blank");
  await other.bringToFront();
  const hidden = await page.evaluate(() => document.visibilityState);
  await page.bringToFront();
  await other.close();
  await page.getByRole("button", { name: "Rotation continue" }).click();
  const resumed = await frames("webgl");
  const webgpu = await page.evaluate(async () => {
    if (!navigator.gpu)
      return { available: false, reason: "navigator.gpu unavailable" };
    const adapter = await navigator.gpu.requestAdapter();
    return adapter
      ? {
          available: true,
          info: {
            vendor: adapter.info?.vendor,
            architecture: adapter.info?.architecture,
            description: adapter.info?.description,
          },
        }
      : {
          available: false,
          reason: "No adapter returned under normal browser settings",
        };
  });
  const raw_kernels = [];
  for (const n of [1000, 5000, 10000, 25000, 50000])
    for (const backend of ["webgl2", "webgpu"])
      raw_kernels.push(await rawKernel(page, n, backend));
  await fs.writeFile(
    output,
    JSON.stringify(
      {
        scope:
          "Actual system Chrome, production Canvas 2D and Three instancing; rAF intervals during active zoom/rotation, not hardware GPU timer queries",
        results,
        errors,
        complete: true,
        context_loss_requested: loss,
        context_recreated: recreated,
        background_visibility_observed: hidden,
        resumed,
        webgpu,
        raw_kernels,
        raw_scope:
          "Same 800x600 generated instanced quads, explicit GPU completion per frame; separate from production sphere quality",
        gpu_counter_limit:
          "No per-instance GPU byte/utilization counter exposed; null is not zero",
      },
      null,
      2,
    ),
  );
} finally {
  await browser.close();
}
console.log("GPU benchmark written:", output);
