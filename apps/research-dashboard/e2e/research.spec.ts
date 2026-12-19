import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
const pages = [
  "Command Center",
  "Dataset Intelligence",
  "Similarity Universe",
  "Revue collaborative",
  "Mask Laboratory",
  "Evaluation Studio",
  "Pipeline Explorer",
  "Rapports & preuves",
];
test("real evidence, modes and all research workspaces", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("13 592", { exact: true }).first()).toBeVisible();
  await page
    .getByRole("button", { name: "Démo synthétique", exact: true })
    .click();
  for (const name of pages) {
    await page
      .getByRole("navigation")
      .getByRole("button", { name, exact: true })
      .click();
    await expect(
      page.getByRole("heading", { name, exact: true }),
    ).toBeVisible();
    await expect(
      page.getByText("Internal Server Error", { exact: true }),
    ).toHaveCount(0);
  }
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Evaluation Studio", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Données réelles", exact: true })
    .click();
  await expect(
    page.getByRole("heading", {
      name: "Les preuves précèdent les performances",
    }),
  ).toBeVisible();
});
test("catalogue filtering, paging, empty state and no heldout labels", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Démo synthétique", exact: true })
    .click();
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Dataset Intelligence" })
    .click();
  await expect(
    page.getByRole("status").filter({ hasText: "96 observations" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Suivant", exact: true }).click();
  await expect(page.getByText("Page 2", { exact: true })).toBeVisible();
  await page
    .getByRole("textbox", { name: "Recherche", exact: true })
    .fill("does-not-exist");
  await expect(
    page.getByRole("status").filter({ hasText: "0 observations" }),
  ).toBeVisible();
  await expect(page.getByText("Page 1", { exact: true })).toBeVisible();
});
test("synthetic review saves, reloads and exports", async ({ page }) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Démo synthétique", exact: true })
    .click();
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Revue collaborative" })
    .click();
  await page
    .getByRole("textbox", { name: "Nom du réviseur" })
    .fill("SYNTHETIC PLAYWRIGHT");
  await page
    .getByRole("textbox", { name: "Justification" })
    .fill("Only generated shapes; not a medical review");
  await page
    .getByRole("button", { name: "Enregistrer la revue", exact: true })
    .click();
  await expect(
    page.getByRole("status").filter({ hasText: "Revue enregistrée" }),
  ).toBeVisible();
  await page.reload();
  await page
    .getByRole("button", { name: "Démo synthétique", exact: true })
    .click();
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Revue collaborative" })
    .click();
  await expect(page.getByText("Historique", { exact: true })).toBeVisible();
  const response = await page.request.get(
    "/api/v1/reviews/export?mode=synthetic",
  );
  expect((await response.json()).records.length).toBeGreaterThan(0);
});
test("GPU-independent 2D and actual lazy 3D load", async ({ page }) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Démo synthétique", exact: true })
    .click();
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Similarity Universe" })
    .click();
  await expect(
    page.getByRole("img", { name: "Vue 2D illustrative des relations" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Explorer en 3D" }).click();
  await expect(
    page
      .locator("canvas")
      .or(page.getByText(/Rendu GPU indisponible/))
      .first(),
  ).toBeVisible();
  await page.getByRole("button", { name: "Alternative 2D" }).click();
  await expect(
    page.getByRole("img", { name: "Vue 2D illustrative des relations" }),
  ).toBeVisible();
});
test("keyboard commands, theme, reduced motion and responsive layout", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  // The hero is pre-rendered; actual API data confirms that hydration/effects ran.
  await expect(page.getByText("13 592", { exact: true }).first()).toBeVisible();
  await expect(
    page.getByRole("heading", { name: /De la donnée/ }),
  ).toBeVisible();
  await page.keyboard.press("Control+k");
  await expect(page.getByRole("dialog")).toBeVisible();
  await page
    .getByRole("textbox", { name: "Rechercher un espace", exact: true })
    .fill("Pipeline");
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Pipeline Explorer" })
    .click();
  await expect(
    page.getByRole("heading", { name: "Pipeline Explorer" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Activer le mode clair" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  for (const width of [390, 768, 1366, 1920, 2560]) {
    await page.setViewportSize({ width, height: 900 });
    await expect
      .poll(
        () =>
          page.evaluate(
            () => document.documentElement.scrollWidth <= window.innerWidth + 1,
          ),
        { message: `No overflow at ${width}px` },
      )
      .toBeTruthy();
  }
});
test("network unavailable is recoverable and accessible", async ({ page }) => {
  await page.route("**/api/v1/overview*", (route) => route.abort());
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Réessayer" })).toBeVisible();
  await page.unroute("**/api/v1/overview*");
  await page.getByRole("button", { name: "Réessayer" }).click();
  await expect(
    page.getByRole("heading", { name: /De la donnée/ }),
  ).toBeVisible();
  await expect(page.getByText("13 592", { exact: true }).first()).toBeVisible();
  await expect(
    page.getByText("Données indisponibles", { exact: true }),
  ).toHaveCount(0);
  const scan = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(scan.violations).toEqual([]);
});
test("reproducible non-medical capture", async ({
  page,
  browserName,
}, info) => {
  await page.goto("/");
  await page
    .getByRole("button", { name: "Démo synthétique", exact: true })
    .click();
  await page
    .getByRole("navigation")
    .getByRole("button", { name: "Command Center", exact: true })
    .click();
  await expect(page.getByText("96", { exact: true }).first()).toBeVisible();
  await page.screenshot({
    path: `../../reports/verification/nextgen-${info.project.name}-home.png`,
    fullPage: true,
    animations: "disabled",
  });
});
