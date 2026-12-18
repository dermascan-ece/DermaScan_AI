// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import React from "react";
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { ErrorState, Empty } from "./shared";
import Home from "./Home";
import type { Overview } from "@/lib/api";
afterEach(cleanup);
it("does not announce a verified scan when the proof is unavailable", () => {
  const summary: Overview = {
    synthetic: true,
    dataset_count: 0,
    photographs: 0,
    readable_photographs: 0,
    unique_readable_sha256: 0,
    quarantined_photographs: 0,
    datasets: {},
    masks: { masks: 0 },
    review: { pairs: 0, records: 0, groups: 0, agreed: 0 },
    model_status: "not_evaluated",
    test_frozen: false,
    dvc: "suspended",
    limitations: [],
    integrity: {
      status: "proof_unavailable",
      live_rescan: false,
      proof: "Unavailable",
    },
  };
  summary.readable_photographs = Number.NaN;
  summary.unique_readable_sha256 = Number.POSITIVE_INFINITY;
  render(<Home summary={summary} go={() => {}} />);
  expect(screen.queryAllByText("NaN")).toHaveLength(0);
  expect(screen.queryAllByText("∞")).toHaveLength(0);
  expect(
    screen.getByText("Preuve d’intégrité indisponible"),
  ).toBeInTheDocument();
  expect(screen.queryByText("Intégrité historique vérifiée")).toBeNull();
  expect(
    screen.getByRole("group", { name: "Couche pédagogique sélectionnée" }),
  ).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Épiderme" }));
  expect(screen.getByRole("button", { name: "Épiderme" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
});
it("keeps recovery actionable and escapes untrusted error messages", () => {
  const retry = vi.fn();
  render(
    <ErrorState
      error={new Error('<script>alert("fixture")</script>')}
      retry={retry}
    />,
  );
  expect(screen.getByRole("alert").textContent).toContain("<script>");
  expect(document.querySelector("script")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Réessayer" }));
  expect(retry).toHaveBeenCalledOnce();
});
it("provides a text explanation for missing scientific results", () => {
  render(<Empty title="Non évalué">Prédictions officielles absentes</Empty>);
  expect(screen.getByRole("heading").textContent).toBe("Non évalué");
  expect(screen.getByText("Prédictions officielles absentes")).toBeTruthy();
});
