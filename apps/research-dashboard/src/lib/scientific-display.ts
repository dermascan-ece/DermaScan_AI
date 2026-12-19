import type { ScientificResult } from "./api";

export function scientificDisplay(value: unknown): ScientificResult {
  if (!value || typeof value !== "object")
    throw new Error("Résultat scientifique incomplet.");
  const result = value as ScientificResult;
  const finite = (v: unknown): void => {
    if (typeof v === "number" && !Number.isFinite(v))
      throw new Error("Résultat scientifique non fini.");
    if (Array.isArray(v)) v.forEach(finite);
    else if (v && typeof v === "object") Object.values(v).forEach(finite);
  };
  finite(value);
  if (
    !result.metrics ||
    typeof result.model_version !== "string" ||
    !result.multiclass ||
    !Array.isArray(result.multiclass.class_order) ||
    !Array.isArray(result.multiclass.confusion_matrix) ||
    !result.calibration?.after ||
    !Array.isArray(result.calibration.after.reliability) ||
    !Array.isArray(result.risk_coverage) ||
    !Array.isArray(result.limitations) ||
    typeof result.rejection_rate !== "number" ||
    result.rejection_rate < 0 ||
    result.rejection_rate > 1
  )
    throw new Error("Contrat de résultat scientifique incomplet.");
  const count = result.multiclass.class_order.length;
  if (
    count < 2 ||
    result.multiclass.confusion_matrix.length !== count ||
    result.multiclass.confusion_matrix.some(
      (row) =>
        row.length !== count || row.some((n) => !Number.isInteger(n) || n < 0),
    )
  )
    throw new Error("Matrice de confusion invalide.");
  if (
    result.curves?.roc &&
    (result.curves.roc.fpr.length !== result.curves.roc.tpr.length ||
      [...result.curves.roc.fpr, ...result.curves.roc.tpr].some(
        (n) => typeof n !== "number" || n < 0 || n > 1,
      ))
  )
    throw new Error("Courbe scientifique invalide.");
  return result;
}
export const PIPELINE_LABELS: Record<string, string> = {
  unavailable: "Non disponible",
  available: "Disponible",
  running: "En cours",
  blocked: "Bloqué",
  human_pending: "En attente humaine",
  approved: "Approuvé",
  frozen: "Gelé",
  verified: "Vérifié",
  stale: "Périmé",
  invalid: "Invalide",
};
