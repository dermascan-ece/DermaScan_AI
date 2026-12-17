import { it, expect } from "vitest";
import { scientificDisplay, PIPELINE_LABELS } from "./scientific-display";
const result = {
  synthetic: true,
  model_version: "SYNTHETIC-only",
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
it("displays valid descriptive results with an undefined ROC", () =>
  expect(scientificDisplay(result).metrics.auroc).toBeNull());
it.each([
  {},
  null,
  { ...result, calibration: {} },
  {
    ...result,
    multiclass: { class_order: ["a", "b"], confusion_matrix: [[1]] },
  },
])("rejects incomplete result contracts", (value) =>
  expect(() => scientificDisplay(value)).toThrow(),
);
it.each([NaN, Infinity, -Infinity])(
  "rejects non-finite nested results %s",
  (n) =>
    expect(() =>
      scientificDisplay({ ...result, metrics: { n: 2, auroc: n } }),
    ).toThrow(),
);
it("rejects out-of-range curves and rejection rates", () => {
  expect(() =>
    scientificDisplay({ ...result, curves: { roc: { fpr: [1.1], tpr: [1] } } }),
  ).toThrow();
  expect(() => scientificDisplay({ ...result, rejection_rate: -1 })).toThrow();
});
it("distinguishes all required pipeline states", () =>
  expect(new Set(Object.values(PIPELINE_LABELS)).size).toBe(10));

it.each([false, 0, "result"])(
  "rejects primitive result %s with a contract error",
  (value) =>
    expect(() => scientificDisplay(value)).toThrow(
      "Résultat scientifique incomplet.",
    ),
);
it.each([
  "metrics",
  "model_version",
  "multiclass",
  "calibration",
  "risk_coverage",
  "limitations",
  "rejection_rate",
])("requires independent field %s", (key) => {
  const value: Record<string, unknown> = structuredClone(result);
  delete value[key];
  expect(() => scientificDisplay(value)).toThrow();
});
it.each([0, 1])("accepts rejection boundary %s", (rejection_rate) =>
  expect(scientificDisplay({ ...result, rejection_rate }).rejection_rate).toBe(
    rejection_rate,
  ),
);
it.each([1.01, "0", null])("rejects invalid rejection %s", (rejection_rate) =>
  expect(() => scientificDisplay({ ...result, rejection_rate })).toThrow(),
);
it.each([
  { class_order: ["a"], confusion_matrix: [[1]] },
  { class_order: ["a", "b"], confusion_matrix: [[1, 0]] },
  { class_order: ["a", "b"], confusion_matrix: [[1, 0], [0]] },
  {
    class_order: ["a", "b"],
    confusion_matrix: [
      [1, 0],
      [0, -1],
    ],
  },
  {
    class_order: ["a", "b"],
    confusion_matrix: [
      [1, 0],
      [0, 0.5],
    ],
  },
])("rejects invalid confusion independently %#", (multiclass) =>
  expect(() => scientificDisplay({ ...result, multiclass })).toThrow(
    "Matrice de confusion invalide.",
  ),
);
it("accepts ROC endpoints and preserves values", () => {
  const value = { ...result, curves: { roc: { fpr: [0, 1], tpr: [0, 1] } } };
  expect(scientificDisplay(value)).toBe(value);
});
it.each([
  { fpr: [0], tpr: [0, 1] },
  { fpr: [-0.01], tpr: [0] },
  { fpr: [0], tpr: [1.01] },
  { fpr: ["0"], tpr: [0] },
])("rejects invalid ROC independently %#", (roc) =>
  expect(() => scientificDisplay({ ...result, curves: { roc } })).toThrow(
    "Courbe scientifique invalide.",
  ),
);
it("rejects non-finite numbers nested in arrays", () =>
  expect(() =>
    scientificDisplay({
      ...result,
      risk_coverage: [{ coverage: 1, risk: NaN }],
    }),
  ).toThrow("Résultat scientifique non fini."));
