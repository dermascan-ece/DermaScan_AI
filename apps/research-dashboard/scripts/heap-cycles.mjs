// Synthetic-only reproducible allocation profile. Raw heaps stay private.
import { chromium } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
const base = process.argv[2], label = process.argv[3];
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base) || !/^[a-z-]+$/.test(label)) throw Error("Local benchmark arguments required");
const out = path.resolve("../../reports/final-audit", "heap-" + label);
fs.mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ channel: "chrome", headless: true });
try {
  const context = await browser.newContext();
  const page = await context.newPage();
  const cdp = await context.newCDPSession(page);
  await cdp.send("HeapProfiler.enable");
  await cdp.send("Performance.enable");
  await page.goto(base + "/?mode=synthetic");
  await page.getByText("96", { exact: true }).first().waitFor();
  const observations = [];
  async function snapshot(stage) {
    await cdp.send("HeapProfiler.collectGarbage");
    const fd = fs.openSync(path.join(out, stage + ".heapsnapshot"), "w");
    const chunk = ({ chunk }) => fs.writeSync(fd, chunk);
    cdp.on("HeapProfiler.addHeapSnapshotChunk", chunk);
    try { await cdp.send("HeapProfiler.takeHeapSnapshot", { reportProgress: false }); }
    finally { cdp.off("HeapProfiler.addHeapSnapshotChunk", chunk); fs.closeSync(fd); }
    const metrics = await cdp.send("Performance.getMetrics");
    observations.push({ stage, heap_bytes: metrics.metrics.find(x => x.name === "JSHeapUsedSize")?.value, ...await cdp.send("Memory.getDOMCounters") });
    fs.writeFileSync(path.join(out, "summary.json"), JSON.stringify({ synthetic: true, gc: "forced before each snapshot", cycles: 12, observations }, null, 2));
  }
  await snapshot("initial");
  const views = ["Dataset Intelligence", "Similarity Universe", "Revue collaborative", "Mask Laboratory", "Evaluation Studio", "Pipeline Explorer", "Rapports & preuves", "Command Center"];
  for (let cycle = 1; cycle <= 12; cycle++) {
    for (const name of views) {
      await page.getByRole("navigation").getByRole("button", { name, exact: true }).click();
      await page.getByRole("heading", { name, exact: true }).waitFor();
      await page.waitForTimeout(100);
    }
    if (cycle === 4 || cycle === 12) await snapshot("cycle-" + cycle);
  }
  await page.waitForTimeout(35000);
  await snapshot("idle-35s");
} finally { await browser.close(); }
