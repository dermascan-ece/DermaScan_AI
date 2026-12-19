import { chromium } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";
const base = process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:8534";
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(base)) throw Error("Loopback only");
const output = path.resolve("../../reports/verification");
await fs.mkdir(output, { recursive: true });
const browser = await chromium.launch({ channel: "chrome" });
const page = await browser.newPage({
  viewport: { width: 1440, height: 1000 },
  reducedMotion: "reduce",
});
const errors = [],
  requests = [];
page.on("pageerror", (error) => errors.push(error.message));
page.on("response", (response) => {
  if (response.url().includes("/api/v1/"))
    requests.push({
      path: new URL(response.url()).pathname,
      status: response.status(),
    });
});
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
const results = [];
try {
  for (const theme of ["dark", "light"]) {
    await page.addInitScript(
      (theme) => localStorage.setItem("p2-theme", theme),
      theme,
    );
    for (let i = 0; i < routes.length; i++) {
      const start = performance.now();
      await page.goto(base + routes[i] + "?mode=synthetic");
      await page
        .getByText("DÉMONSTRATION SYNTHÉTIQUE", { exact: false })
        .first()
        .waitFor();
      if (i === 2) await page.locator("canvas").first().waitFor();
      if (i === 3)
        await page.getByRole("textbox", { name: "Nom du réviseur" }).waitFor();
      if (i === 4) await page.locator(".mask-overlay img").first().waitFor();
      if (i === 5)
        await page.getByRole("heading", { name: "ROC descriptive" }).waitFor();
      if (i === 6) await page.locator(".react-flow").waitFor();
      await page.waitForTimeout(500);
      const alerts = (await page.getByRole("alert").allTextContents()).filter(
        (t) => t.trim(),
      );
      const file = "advanced-" + i + "-" + theme + ".png";
      await page.screenshot({
        path: path.join(output, file),
        fullPage: true,
        animations: "disabled",
      });
      results.push({
        route: routes[i],
        theme,
        load_ms: performance.now() - start,
        alerts,
        overflow: await page.evaluate(
          () => document.documentElement.scrollWidth > innerWidth + 1,
        ),
        capture: file,
      });
    }
  }
} finally {
  await fs.writeFile(
    path.join(output, "advanced-browser-smoke.json"),
    JSON.stringify(
      {
        browser: "system Chrome",
        synthetic_only_captures: true,
        results,
        errors,
        requests,
      },
      null,
      2,
    ),
  );
  await browser.close();
}
console.log(
  JSON.stringify(
    {
      pages: results.length,
      page_errors: errors,
      alerts: results.filter((r) => r.alerts.length),
      overflow: results.filter((r) => r.overflow),
    },
    null,
    2,
  ),
);
if (errors.length || results.some((r) => r.alerts.length || r.overflow))
  process.exitCode = 1;
