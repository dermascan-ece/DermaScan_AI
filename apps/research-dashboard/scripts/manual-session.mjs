import { chromium } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";
const base = process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:8536";
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base)) throw Error("Loopback only");
const directory = path.resolve("../../reports/verification"),
  stop = path.join(directory, "advanced-manual-stop.flag");
await fs.rm(stop, { force: true });
const browser = await chromium.launch({
  channel: "chrome",
  headless: false,
  args: ["--window-size=1440,1000"],
});
const context = await browser.newContext({
  viewport: null,
  reducedMotion: "reduce",
});
const page = await context.newPage();
const cdp=await context.newCDPSession(page);
await cdp.send("Emulation.setFocusEmulationEnabled",{enabled:false});
await page.addInitScript(() => {
  globalThis.__dermaDraws = 0;
  const draw = WebGL2RenderingContext.prototype.drawElementsInstanced;
  WebGL2RenderingContext.prototype.drawElementsInstanced = function (...args) {
    globalThis.__dermaDraws++;
    return draw.apply(this, args);
  };
});
try {
  await page.goto(base + "/universe/?mode=synthetic");
  await page
    .getByRole("button", { name: "Explorer en 3D", exact: true })
    .click();
  await page.locator(".canvas canvas").waitFor();
  await page.getByRole("button", { name: "Rotation continue" }).click();
  await page.waitForTimeout(700);
  const initial = await page.evaluate(() => globalThis.__dermaDraws);
  await page.waitForTimeout(600);
  const active = await page.evaluate(() => globalThis.__dermaDraws);
  const secondary = await context.newPage();
  await secondary.goto("about:blank");
  await secondary.bringToFront();
  let observed = false;
  try {
    await page.waitForFunction(
      () => document.visibilityState === "hidden",
      {},
      { timeout: 3000 },
    );
    observed = true;
  } catch {}
  const hiddenState = await page.evaluate(() => document.visibilityState),
    hiddenBefore = await page.evaluate(() => globalThis.__dermaDraws);
  await page.waitForTimeout(600);
  const hiddenAfter = await page.evaluate(() => globalThis.__dermaDraws);
  await page.bringToFront();
  await secondary.close();
  await page.waitForTimeout(800);
  const resumed = await page.evaluate(() => globalThis.__dermaDraws);
  await fs.writeFile(
    path.join(directory, "advanced-background-headed.json"),
    JSON.stringify(
      {
        browser: browser.version(),
        headless: false,
        synthetic: true,
        hidden_observed: observed,
        hidden_visibility: hiddenState,
        active_draws: active - initial,
        hidden_draws: hiddenAfter - hiddenBefore,
        resumed_draws: resumed - hiddenAfter,
        passed:
          observed &&
          active > initial &&
          hiddenAfter === hiddenBefore &&
          resumed > hiddenAfter,
      },
      null,
      2,
    ),
  );
  await page.goto(base + "/?mode=synthetic");
  await page.getByText("96", { exact: true }).first().waitFor();
  console.log(
    "Dedicated synthetic Chrome window ready. Create advanced-manual-stop.flag to close it.",
  );
  await new Promise((resolve) => {
    const timer = setInterval(async () => {
      try {
        await fs.access(stop);
        clearInterval(timer);
        clearTimeout(limit);
        resolve();
      } catch {}
    }, 1000);
    const limit = setTimeout(() => {
      clearInterval(timer);
      resolve();
    }, 20 * 60000);
  });
} finally {
  await browser.close();
}
