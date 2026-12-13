import { validatePayload } from "./contracts";
export type Mode = "real" | "synthetic";
export type Row = {
  id: string;
  dataset: string;
  category: string | null;
  width: number | null;
  height: number | null;
  brightness: number | null;
  quality: string;
  license: string;
};
export type Dataset = {
  photographs: number;
  unique_sha256: number;
  license: string[];
  source_labels: Record<string, number>;
  usage_status: Record<string, number>;
  missing_metadata: Record<string, number>;
};
export type Overview = {
  integrity: { status: string; live_rescan: boolean; proof: string };
  synthetic: boolean;
  dataset_count: number;
  photographs: number;
  readable_photographs: number;
  unique_readable_sha256: number;
  quarantined_photographs: number;
  datasets: Record<string, Dataset>;
  masks: { masks: number };
  review: {
    pairs: number;
    records: number;
    groups: number | null;
    agreed: number;
  };
  model_status: string;
  test_frozen: boolean;
  dvc: string;
  limitations: string[];
};
export type Graph = {
  nodes: {
    id: string;
    dataset: string;
    component?: number;
    articulation?: boolean;
    bridge?: boolean;
  }[];
  edges: [number, number][];
  bridge_edges?: [number, number][];
  layout_semantics: string;
  synthetic: boolean;
  coordinates?: number[][];
  explained_variance_ratio?: number[];
  features?: string[];
  component_total_nodes?: number;
  has_more?: boolean;
};
export type Pair = {
  id: string;
  left: string;
  right: string;
  status: string;
  reviewer_count: number;
  decision: string | null;
};
export type Reviews = {
  protocol_token: string;
  items: Pair[];
  total: number;
  revision: number;
  records: number;
  agreed: number;
  conflicts: number;
  write_enabled: boolean;
  synthetic: boolean;
};
export type Step = {
  id: string;
  name: string;
  status: string;
  modified_utc: string | null;
  duration_seconds: number | null;
  sha256: string | null;
  evidence: string;
};
export type ScientificResult = {
  synthetic: boolean;
  metrics: Record<string, number | null>;
  multiclass: { class_order: string[]; confusion_matrix: number[][] };
  calibration: {
    after: {
      reliability: {
        n: number;
        confidence: number | null;
        accuracy: number | null;
      }[];
    };
  };
  confidence_intervals: unknown;
  subgroup_metrics: unknown;
  limitations: string[];
  curves?: {
    roc?: { fpr: number[]; tpr: number[] };
    precision_recall?: { precision: number[]; recall: number[] };
  };
  risk_coverage: { coverage: number; risk: number }[];
  rejection_rate: number;
  model_version: string;
};
export async function api<T>(
  path: string,
  signal?: AbortSignal,
  body?: unknown,
  reference?: string,
): Promise<T> {
  const response = await fetch("/api/v1/" + path, {
    signal,
    headers: {
      ...(body
        ? { "Content-Type": "application/json", "X-P2-Research": "1" }
        : {}),
      ...(reference && path.includes("mode=real")
        ? { "X-P2-Reference": reference }
        : {}),
    },
    method: body ? "POST" : "GET",
    body: body ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });
  if (!response.ok) {
    let msg = "Le moteur local ne répond pas.";
    let code = "";
    try {
      const error = (await response.json()).error;
      msg = error.message;
      code = error.code;
    } catch {}
    throw new Error(
      response.status === 409
        ? code === "reference_changed"
          ? "Référence scientifique modifiée : actualiser la vue."
          : "Conflit de session : rafraîchir avant de sauvegarder."
        : msg,
    );
  }
  const value = await response.json();
  if (!body) validatePayload(path, value);
  return value as T;
}
