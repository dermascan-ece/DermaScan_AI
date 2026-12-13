import { chromium } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";
const base = process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:8538";
const minutes = Number(process.argv[2] ?? 20);
if (
  !/^http:\/\/127\.0\.0\.1:\d+$/.test(base) ||
  !Number.isFinite(minutes) ||
  minutes < 5 ||
  minutes > 60
)
  throw Error("Bounded local stability test required");
const output = path.resolve(
  "../../reports/verification/advanced-browser-stability.json",
);
const browser = await chromium.launch({ channel: "chrome" });
const page = await browser.newPage({
  viewport: { width: 1440, height: 1000 },
  reducedMotion: "reduce",
});
const cdp = await page.context().newCDPSession(page);
await cdp.send("Performance.enable");
const start = performance.now(),
  errors = [],
  samples = [],
  downloads = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("download", (d) => downloads.push(d.suggestedFilename()));
const routes = [
  "/",
  "/dataset/",
  "/universe/",
  "/review/",
  "/masks/",
  "/evaluation/",
  "/pipeline/",
  "/reports/",
];
await page.goto(base + "/?mode=synthetic");
let cycle = 0;
try {
  while (performance.now() - start < minutes * 60000) {
    for (let i = 0; i < routes.length; i++) {
      const before = performance.now();
      await page.goto(base + routes[i] + "?mode=synthetic");
      await page
        .getByText("DÉMONSTRATION SYNTHÉTIQUE", { exact: false })
        .first()
        .waitFor();
      await page
        .getByRole("button", { name: /Activer le mode (clair|sombre)/ })
        .click();
      if (i === 1) {
        const search = page.getByRole("textbox", {
          name: "Recherche",
          exact: true,
        });
        await search.fill("circle");
        await search.fill("");
        await page.getByRole("link", { name: /Exporter le catalogue/ }).click();
      }
      if (i === 2) {
        await page
          .getByRole("button", { name: "Explorer en 3D", exact: true })
          .click();
        await page.locator("canvas").first().waitFor();
        await page.waitForTimeout(150);
        const camera = page.getByRole("button", {
          name: "Réinitialiser la caméra",
        });
        if (await camera.count()) await camera.click();
        await page
          .getByRole("button", { name: "Alternative 2D", exact: true })
          .click();
        await page
          .getByRole("button", { name: "Agrandir le graphe", exact: true })
          .click();
        await page
          .getByRole("button", { name: "Réinitialiser la vue", exact: true })
          .click();
      }
      if (i === 3) {
        await page
          .getByRole("button", { name: "Paire suivante", exact: true })
          .click();
        await page
          .getByRole("button", { name: "Paire précédente", exact: true })
          .click();
      }
      if (i === 4) {
        await page.getByLabel("Zoom", { exact: true }).focus();
        await page.keyboard.press("ArrowRight");
      }
      const metrics = (await cdp.send("Performance.getMetrics")).metrics;
      const metric = (name) =>
        metrics.find((m) => m.name === name)?.value ?? null;
      samples.push({
        cycle,
        page: i,
        elapsed_seconds: (performance.now() - start) / 1000,
        load_ms: performance.now() - before,
        js_heap_used: metric("JSHeapUsedSize"),
        js_heap_total: metric("JSHeapTotalSize"),
        dom_nodes: metric("Nodes"),
        documents: metric("Documents"),
        listeners: metric("JSEventListeners"),
        gpu_memory_bytes: null,
      });
      await page.waitForTimeout(300);
    }
    if (cycle % 4 === 0) {
      await page.route("**/api/v1/overview*", (r) => r.abort());
      await page.goto(base + "/?mode=synthetic");
      await page.getByRole("button", { name: "Réessayer" }).waitFor();
      await page.unroute("**/api/v1/overview*");
      await page.getByRole("button", { name: "Réessayer" }).click();
      await page.getByText("96", { exact: true }).first().waitFor();
    }
    cycle++;
    await fs.writeFile(
      output,
      JSON.stringify(
        {
          requested_minutes: minutes,
          elapsed_seconds: (performance.now() - start) / 1000,
          cycles: cycle,
          samples,
          errors,
          downloads,
          complete: false,
        },
        null,
        2,
      ),
    );
  }
  await fs.writeFile(
    output,
    JSON.stringify(
      {
        scope:
          "Dedicated system-Chrome instance, synthetic navigation only, no review votes",
        requested_minutes: minutes,
        elapsed_seconds: (performance.now() - start) / 1000,
        cycles: cycle,
        samples,
        errors,
        downloads,
        complete: true,
        limits:
          "Natural garbage collection, no forced GC; GPU bytes unavailable. A finite observation does not prove absence of leaks.",
      },
      null,
      2,
    ),
  );
} catch (error) {
  errors.push(String(error.message ?? error));
  await fs.writeFile(output, JSON.stringify({requested_minutes:minutes,elapsed_seconds:(performance.now()-start)/1000,cycles:cycle,samples,errors,downloads,complete:false},null,2));
  throw error;
} finally {
  await browser.close();
}
console.log("Stability test completed", cycle, "cycles");
