import { chromium } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";
import { rawKernel } from "./gpu-raw-kernels.mjs";
const base = process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:8536";
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base)) throw Error("Loopback only");
const browser = await chromium.launch({ channel: "chrome" });
const context = await browser.newContext({
  viewport: { width: 1440, height: 1000 },
  reducedMotion: "reduce",
});
const page = await context.newPage(),
  results = [];
try {
  await page.goto(base + "/?mode=synthetic");
  await page.getByText("96", { exact: true }).first().waitFor();
  for (const n of [1000, 5000, 10000, 25000, 50000])
    for (const backend of ["webgl2", "webgpu"]) {
      results.push(await rawKernel(page, n, backend));
      await fs.writeFile(
        path.resolve(
          "../../reports/verification/advanced-gpu-raw-isolated.json",
        ),
        JSON.stringify(
          {
            scope:
              "Equivalent generated instanced quads, no concurrent Three scene, 800x600, synchronized GPU completion",
            browser: browser.version(),
            results,
            complete: results.length === 10,
          },
          null,
          2,
        ),
      );
    }
} finally {
  await browser.close();
}
console.log("Isolated WebGL2/WebGPU kernel comparison completed.");
