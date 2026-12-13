// @vitest-environment jsdom
import "@testing-library/jest-dom/vitest";
import { afterEach, beforeEach, it, expect, vi } from "vitest";
import {
  render,
  screen,
  fireEvent,
  cleanup,
  waitFor,
} from "@testing-library/react";
import Review from "./Review";
import Evaluation from "./Evaluation";
import { api } from "@/lib/api";
import { useData } from "./shared";
vi.mock("next/dynamic", () => ({ default: () => () => null }));
vi.mock("@/lib/api", () => ({ api: vi.fn() }));
vi.mock("./shared", async (importOriginal) => {
  const actual = await importOriginal<typeof import("./shared")>();
  return { ...actual, useData: vi.fn() };
});
const refetch = vi.fn();
const review = {
  items: [
    {
      id: "fixture-pair",
      left: "shape-0",
      right: "shape-1",
      status: "pending",
      reviewer_count: 0,
      decision: null,
    },
  ],
  total: 3,
  revision: 7,
  records: 0,
  agreed: 0,
  conflicts: 0,
  write_enabled: true,
  synthetic: true,
  protocol_token: "0".repeat(64),
};
beforeEach(() => {
  sessionStorage.clear();
  vi.clearAllMocks();
  vi.mocked(useData).mockImplementation(
    (path) =>
      ({
        data: path.startsWith("reviews/history")
          ? { items: [], individual_reviewed_pairs: 0 }
          : review,
        isError: false,
        isPending: false,
        refetch,
      }) as unknown as ReturnType<typeof useData>,
  );
});
afterEach(cleanup);
it("keeps the name and rationale mandatory before recording a review", () => {
  render(<Review mode="synthetic" />);
  expect(
    screen.getByRole("button", { name: "Enregistrer la revue" }),
  ).toBeDisabled();
  fireEvent.change(screen.getByRole("textbox", { name: "Nom du réviseur" }), {
    target: { value: "SYNTHETIC-only" },
  });
  fireEvent.change(screen.getByRole("textbox", { name: "Justification" }), {
    target: { value: "Generated fixture only" },
  });
  expect(
    screen.getByRole("button", { name: "Enregistrer la revue" }),
  ).toBeEnabled();
});
it("reports a conflict and allows reloading without claiming the vote was saved", async () => {
  vi.mocked(api).mockRejectedValue(
    new Error("Conflit de session : rafraîchir avant de sauvegarder."),
  );
  render(<Review mode="synthetic" />);
  fireEvent.change(screen.getByRole("textbox", { name: "Nom du réviseur" }), {
    target: { value: "SYNTHETIC-only" },
  });
  fireEvent.change(screen.getByRole("textbox", { name: "Justification" }), {
    target: { value: "Generated fixture only" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Enregistrer la revue" }));
  await screen.findByText(/Conflit de session/);
  expect(screen.queryByText(/Revue enregistrée/)).not.toBeInTheDocument();
  fireEvent.click(
    screen.getByRole("button", { name: "Recharger la révision" }),
  );
  expect(refetch).toHaveBeenCalled();
  expect(vi.mocked(api).mock.calls[0][2]).toMatchObject({
    revision: 7,
    protocol_token: "0".repeat(64),
  });
});
it("selects the cross-dataset population with combined priority and pending filters", () => {
  render(<Review mode="synthetic" />);
  fireEvent.change(screen.getByRole("combobox", { name: "Population" }), {
    target: { value: "cross" },
  });
  fireEvent.change(screen.getByRole("combobox", { name: "Priorité" }), {
    target: { value: "A" },
  });
  fireEvent.click(screen.getByRole("checkbox", { name: /Non examinées/ }));
  expect(
    vi
      .mocked(useData)
      .mock.calls.some(
        ([path]) =>
          path.includes("population=cross") &&
          path.includes("level=A") &&
          path.includes("own_pending=true"),
      ),
  ).toBe(true);
});
it("supports pair navigation shortcuts while preserving a population-specific resume key", async () => {
  render(<Review mode="synthetic" />);
  fireEvent.keyDown(window, { key: "ArrowRight", altKey: true });
  await waitFor(() =>
    expect(
      vi.mocked(useData).mock.calls.some(([path]) => path.includes("page=2")),
    ).toBe(true),
  );
  expect(sessionStorage.getItem("p2-review-page-synthetic-historical")).toBe(
    "2",
  );
});
it("does not enable real review writes in the read-only response", () => {
  vi.mocked(useData).mockReturnValue({
    data: { ...review, write_enabled: false },
    isError: false,
    isPending: false,
    refetch,
  } as unknown as ReturnType<typeof useData>);
  render(<Review mode="real" />);
  fireEvent.change(screen.getByRole("textbox", { name: "Nom du réviseur" }), {
    target: { value: "Declared name" },
  });
  fireEvent.change(screen.getByRole("textbox", { name: "Justification" }), {
    target: { value: "Fixture only" },
  });
  expect(
    screen.getByRole("button", { name: "Enregistrer la revue" }),
  ).toBeDisabled();
});
const result = {
  synthetic: false,
  model_version: "SYNTHETIC-FIXTURE",
  metrics: { n: 2, auroc: null },
  multiclass: {
    class_order: ["a", "b"],
    confusion_matrix: [
      [1, 0],
      [0, 1],
    ],
  },
  calibration: { after: { reliability: [] } },
  risk_coverage: [],
  rejection_rate: 0,
  limitations: [],
  curves: {},
};
function evaluated(data: unknown) {
  vi.mocked(useData).mockReturnValue({
    data,
    isError: false,
    isPending: false,
    refetch,
  } as unknown as ReturnType<typeof useData>);
}
it("shows scientific loading before model states arrive", () => {
  vi.mocked(useData).mockReturnValue({
    isPending: true,
    isError: false,
    refetch,
  } as unknown as ReturnType<typeof useData>);
  render(<Evaluation mode="real" />);
  expect(screen.getByRole("status")).toHaveTextContent(/provenance/);
});
it("never displays a synthetic result in the official space", () => {
  evaluated({
    synthetic: false,
    models: [
      {
        name: "M0",
        status: "verified",
        result: { ...result, synthetic: true },
      },
    ],
  });
  render(<Evaluation mode="real" />);
  expect(screen.getByRole("alert")).toHaveTextContent(/synthétique interdit/);
});
it("rejects an incomplete registered scientific result", () => {
  evaluated({
    synthetic: false,
    models: [{ name: "M0", status: "verified", result: { synthetic: false } }],
  });
  render(<Evaluation mode="real" />);
  expect(screen.getByRole("alert")).toHaveTextContent(/incomplet/);
});
it("opens only a verified registered model and preserves an undefined ROC", async () => {
  evaluated({
    synthetic: false,
    models: [
      { name: "M0", status: "not_evaluated" },
      { name: "M1", status: "verified", result },
    ],
  });
  render(<Evaluation mode="real" />);
  fireEvent.click(
    screen.getByRole("button", { name: "Ouvrir les résultats validés" }),
  );
  expect(
    await screen.findByText(/Résultats officiels enregistrés/),
  ).toBeVisible();
  expect(screen.getByText("ROC non définie pour cette cohorte")).toBeVisible();
});
