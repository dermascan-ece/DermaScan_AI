import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { writeFileSync } from "node:fs";
test("eight synthetic workspaces have no automated AA violations", async ({
  page,
}, info) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Démo synthétique", exact: true })
    .click();
  test.setTimeout(120000); // Eight axe scans on slower Windows/CI hosts.
  const results = [];
  for (const name of [
    "Command Center",
    "Dataset Intelligence",
    "Similarity Universe",
    "Revue collaborative",
    "Mask Laboratory",
    "Evaluation Studio",
    "Pipeline Explorer",
    "Rapports & preuves",
  ]) {
    await page
      .getByRole("navigation")
      .getByRole("button", { name, exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name, exact: true }),
    ).toBeVisible();
    await page.waitForTimeout(500);
    const scan = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
      .analyze();
    results.push({
      view: name,
      violations: scan.violations.map((v) => ({
        id: v.id,
        impact: v.impact,
        nodes: v.nodes.length,
      })),
      passes: scan.passes.length,
    });
  }
  writeFileSync(
    `../../reports/verification/nextgen-axe-${info.project.name}.json`,
    JSON.stringify(results, null, 2),
  );
  expect(results.flatMap((r) => r.violations)).toEqual([]);
});
test("synthetic home visual regression", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page
    .getByRole("button", { name: "Démo synthétique", exact: true })
    .click();
  await expect(page.getByText("96", { exact: true }).first()).toBeVisible();
  await expect(page).toHaveScreenshot("synthetic-home.png", {
    fullPage: true,
    animations: "disabled",
    mask: [page.locator(".review-number"), page.locator(".progress-track")],
    maxDiffPixelRatio: 0.005,
  });
});
test("projection, catalogue export and mask controls remain functional", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Démo synthétique", exact: true })
    .click();
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Similarity Universe" })
    .click();
  await page.getByLabel("Représentation").selectOption("projection");
  await expect(page.getByText(/Variance expliquée PC1/)).toBeVisible();
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Dataset Intelligence" })
    .click();
  const pending = page.waitForEvent("download");
  await page.getByRole("link", { name: "Exporter le catalogue train" }).click();
  expect((await pending).suggestedFilename()).toBe(
    "authorized-training-catalogue.json",
  );
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Mask Laboratory" })
    .click();
  await page.getByLabel("Contour du masque").check();
  await page
    .getByRole("checkbox", { name: "Boîte englobante", exact: true })
    .uncheck();
  await expect(
    page.getByRole("img", { name: "Boîte englobante calculée du masque" }),
  ).toHaveCount(0);
});
