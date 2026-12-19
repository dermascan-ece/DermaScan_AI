import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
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
for (const theme of ["dark", "light"]) {
  for (let index = 0; index < routes.length; index++) {
    test("synthetic visual " + index + " " + theme, async ({ page }) => {
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.addInitScript(
        (theme) => localStorage.setItem("p2-theme", theme),
        theme,
      );
      // Isolated generated review records make the visual fixture independent of demo votes.
      await page.route("**/api/v1/reviews?*", (route) =>
        route.fulfill({
          json: {
            items: [
              {
                id: "generated-pair",
                left: "shape-0",
                right: "shape-1",
                status: "pending",
                reviewer_count: 0,
                decision: null,
              },
            ],
            total: 95,
            revision: 0,
            protocol_token: "0".repeat(64),
            records: 0,
            conflicts: 0,
            agreed: 0,
            write_enabled: true,
            synthetic: true,
            population: "historical",
            population_total: 95,
            individual_reviewed_pairs: 0,
          },
        }),
      );
      await page.route("**/api/v1/reviews/history?*", (route) =>
        route.fulfill({
          json: {
            synthetic: true,
            revision: 0,
            individual_reviewed_pairs: 0,
            items: [],
          },
        }),
      );
      await page.goto(routes[index] + "?mode=synthetic");
      await expect(
        page.getByText("DÉMONSTRATION SYNTHÉTIQUE", { exact: false }).first(),
      ).toBeVisible();
      await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
      if (index === 0)
        await expect(
          page.getByText("96", { exact: true }).first(),
        ).toBeVisible();
      if (index === 1)
        await expect(
          page.getByRole("status").filter({ hasText: "96 observations" }),
        ).toBeVisible();
      if (index === 2)
        await expect(page.locator("canvas.graph-2d")).toHaveAttribute(
          "data-layout-ready",
          "true",
        );
      if (index === 3)
        await expect(
          page.getByRole("textbox", { name: "Nom du réviseur" }),
        ).toBeVisible();
      if (index === 4)
        await expect(page.locator(".mask-overlay img").first()).toBeVisible();
      if (index === 5)
        await expect(
          page.getByRole("heading", { name: "ROC descriptive" }),
        ).toBeVisible();
      if (index === 5) {
        // A full-page capture includes charts that a reader reaches by scrolling.
        const charts = page.locator(".chart");
        for (let chart = 0; chart < (await charts.count()); chart++) {
          await charts.nth(chart).scrollIntoViewIfNeeded();
          await expect(charts.nth(chart).locator("canvas").first()).toBeVisible();
        }
        await page.evaluate(() => window.scrollTo(0, 0));
      }
      if (index === 6) await expect(page.locator(".react-flow")).toBeVisible();
      await page.waitForTimeout(200);
      expect(
        (await page.getByRole("alert").allTextContents()).filter((t) =>
          t.trim(),
        ),
      ).toEqual([]);
      const scan = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
        .analyze();
      expect(scan.violations).toEqual([]);
      await expect(page).toHaveScreenshot(
        "synthetic-workspace-" + index + "-" + theme + ".png",
        {
          fullPage: true,
          animations: "disabled",
          mask: [
            page.locator(".review-number"),
            page.locator(".progress-track"),
          ],
          maxDiffPixelRatio: 0.005,
        },
      );
    });
  }
}
