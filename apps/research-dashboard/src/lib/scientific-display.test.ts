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
