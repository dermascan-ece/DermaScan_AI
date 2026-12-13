import { validGraph } from "./graph";
import type { Graph } from "./api";
const record = (v: unknown): v is Record<string, unknown> =>
  !!v && typeof v === "object" && !Array.isArray(v);
const count = (v: unknown) =>
  typeof v === "number" && Number.isSafeInteger(v) && v >= 0;
const text = (v: unknown) => typeof v === "string";
export function validatePayload(path: string, value: unknown): void {
  if (!record(value)) throw new Error("Réponse locale incomplète.");
  const endpoint = path.split("?")[0];
  let valid = true;
  switch (endpoint) {
    case "references":
      valid =
        text(value.token) &&
        text(value.status) &&
        typeof value.approved === "boolean";
      break;
    case "overview":
      valid =
        [
          "dataset_count",
          "photographs",
          "readable_photographs",
          "unique_readable_sha256",
          "quarantined_photographs",
        ].every((k) => count(value[k])) &&
        record(value.datasets) &&
        record(value.review) &&
        record(value.integrity) &&
        record(value.masks) &&
        Array.isArray(value.limitations) &&
        typeof value.synthetic === "boolean";
      if (valid)
        valid = Object.values(value.datasets as Record<string, unknown>).every(
          (d) =>
            record(d) &&
            count(d.photographs) &&
            record(d.source_labels) &&
            record(d.usage_status) &&
            record(d.missing_metadata) &&
            Array.isArray(d.license),
        );
      break;
    case "catalogue":
      valid =
        Array.isArray(value.items) &&
        count(value.total) &&
        value.items.every(
          (r) =>
            record(r) &&
            text(r.id) &&
            text(r.dataset) &&
            (r.category === null || text(r.category)),
        );
      break;
    case "projection":
      validGraph(value as unknown as Graph);
      valid =
        Array.isArray(value.coordinates) &&
        Array.isArray(value.features) &&
        value.features.length >= 3 &&
        Array.isArray(value.explained_variance_ratio) &&
        value.explained_variance_ratio.length === 3 &&
        value.explained_variance_ratio.every(
          (v) =>
            typeof v === "number" && Number.isFinite(v) && v >= 0 && v <= 1,
        ) &&
        value.fit_scope === "training_only";
      break;
    case "graph":
    case "graph/subgraph":
      validGraph(value as unknown as Graph);
      break;
    case "graph/components":
      valid =
        Array.isArray(value.components) &&
        value.components.every(
          (c) => record(c) && count(c.id) && count(c.nodes),
        );
      break;
    case "reviews":
      valid =
        Array.isArray(value.items) &&
        count(value.total) &&
        count(value.revision) &&
        typeof value.write_enabled === "boolean" &&
        text(value.protocol_token) &&
        value.items.every(
          (r) =>
            record(r) &&
            text(r.id) &&
            text(r.left) &&
            text(r.right) &&
            ["pending", "agreed", "conflict"].includes(String(r.status)),
        );
      break;
    case "reviews/history":
      valid =
        Array.isArray(value.items) && count(value.individual_reviewed_pairs);
      break;
    case "pipeline":
      valid =
        Array.isArray(value.steps) &&
        value.steps.every(
          (s) =>
            record(s) &&
            text(s.id) &&
            text(s.name) &&
            text(s.status) &&
            text(s.evidence),
        );
      break;
    case "evaluation":
      valid =
        typeof value.synthetic === "boolean" &&
        text(value.status) &&
        (Array.isArray(value.models) ||
          value.result !== undefined ||
          value.status === "unavailable");
      break;
    case "reports":
      valid = Array.isArray(value.items);
      break;
  }
  if (!valid)
    throw new Error("Contrat de réponse locale incomplet : " + endpoint + ".");
}
