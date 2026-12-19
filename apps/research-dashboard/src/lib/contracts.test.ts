import { describe, it, expect } from "vitest";
import { validatePayload } from "./contracts";
const dataset = {
  photographs: 1,
  source_labels: { generated: 1 },
  usage_status: { reviewed: 1 },
  missing_metadata: { patient_id: 1 },
  license: ["Generated fixture only"],
};
const fixtures: Record<string, Record<string, unknown>> = {
  references: { token: "fixture", status: "candidate", approved: false },
  overview: {
    dataset_count: 1,
    photographs: 1,
    readable_photographs: 1,
    unique_readable_sha256: 1,
    quarantined_photographs: 0,
    datasets: { generated: dataset },
    review: {},
    integrity: {},
    masks: {},
    limitations: [],
    synthetic: true,
  },
  catalogue: {
    items: [{ id: "generated-0", dataset: "generated", category: null }],
    total: 1,
  },
  "graph/components": { components: [{ id: 0, nodes: 1 }] },
  reviews: {
    items: [
      {
        id: "pair",
        left: "generated-0",
        right: "generated-1",
        status: "pending",
      },
    ],
    total: 1,
    revision: 0,
    write_enabled: false,
    protocol_token: "0".repeat(64),
  },
  "reviews/history": { items: [], individual_reviewed_pairs: 0 },
  pipeline: {
    steps: [
      {
        id: "audit",
        name: "Audit",
        status: "unavailable",
        evidence: "Generated fixture",
      },
    ],
  },
  evaluation: { synthetic: true, status: "unavailable" },
  reports: { items: [] },
};
describe("API shape boundary, generated records only", () => {
  it.each(Object.keys(fixtures))("accepts a complete %s response", (endpoint) =>
    expect(() => validatePayload(endpoint, fixtures[endpoint])).not.toThrow(),
  );
  it.each([null, [], false, "invalid", 42])(
    "rejects a non-object response %s",
    (value) => expect(() => validatePayload("overview", value)).toThrow(),
  );
  const invalidCounts = [
    -1,
    0.1,
    NaN,
    Infinity,
    "0",
    null,
    undefined,
    Number.MAX_SAFE_INTEGER + 1,
  ];
  for (const key of [
    "dataset_count",
    "photographs",
    "readable_photographs",
    "unique_readable_sha256",
    "quarantined_photographs",
  ]) {
    it.each(invalidCounts)("rejects an invalid " + key + " %s", (value) =>
      expect(() =>
        validatePayload("overview", { ...fixtures.overview, [key]: value }),
      ).toThrow(),
    );
  }
  for (const key of ["datasets", "review", "integrity", "masks"]) {
    it.each([null, [], 0, "fixture"])(
      "requires an object for " + key + " %s",
      (value) =>
        expect(() =>
          validatePayload("overview", { ...fixtures.overview, [key]: value }),
        ).toThrow(),
    );
  }
  it.each([
    "source_labels",
    "usage_status",
    "missing_metadata",
    "license",
    "photographs",
  ])("requires complete per-source metadata: %s", (field) => {
    const changed = { ...dataset, [field]: null };
    expect(() =>
      validatePayload("overview", {
        ...fixtures.overview,
        datasets: { generated: changed },
      }),
    ).toThrow();
  });
  it("rejects missing synthesis flags and limitations", () => {
    expect(() =>
      validatePayload("overview", {
        ...fixtures.overview,
        synthetic: undefined,
      }),
    ).toThrow();
    expect(() =>
      validatePayload("overview", { ...fixtures.overview, limitations: {} }),
    ).toThrow();
  });
  it.each(["id", "dataset", "category"])(
    "rejects malformed catalogue %s",
    (field) =>
      expect(() =>
        validatePayload("catalogue", {
          items: [
            { id: "x", dataset: "generated", category: null, [field]: 99 },
          ],
          total: 1,
        }),
      ).toThrow(),
  );
  it("accepts an explicitly labelled catalogue category and zero results", () => {
    expect(() =>
      validatePayload("catalogue", {
        items: [
          { id: "x", dataset: "generated", category: "generated-circle" },
        ],
        total: 1,
      }),
    ).not.toThrow();
    expect(() =>
      validatePayload("catalogue", { items: [], total: 0 }),
    ).not.toThrow();
    expect(() =>
      validatePayload("catalogue", { items: [], total: -1 }),
    ).toThrow();
  });
  it.each(["items", "total", "revision", "write_enabled", "protocol_token"])(
    "rejects missing review %s",
    (field) =>
      expect(() =>
        validatePayload("reviews", { ...fixtures.reviews, [field]: undefined }),
      ).toThrow(),
  );
  it.each(["id", "left", "right", "status"])(
    "rejects malformed review pair %s",
    (field) =>
      expect(() =>
        validatePayload("reviews", {
          ...fixtures.reviews,
          items: [
            {
              id: "pair",
              left: "a",
              right: "b",
              status: "pending",
              [field]: 42,
            },
          ],
        }),
      ).toThrow(),
  );
  it.each(["agreed", "conflict"])(
    "accepts an explicitly named review status %s",
    (status) =>
      expect(() =>
        validatePayload("reviews", {
          ...fixtures.reviews,
          items: [{ id: "pair", left: "a", right: "b", status }],
        }),
      ).not.toThrow(),
  );
  it.each(["id", "name", "status", "evidence"])(
    "rejects incomplete pipeline step %s",
    (field) =>
      expect(() =>
        validatePayload("pipeline", {
          steps: [
            {
              id: "x",
              name: "Audit",
              status: "available",
              evidence: "fixture",
              [field]: undefined,
            },
          ],
        }),
      ).toThrow(),
  );
  it("validates component counts and history counters", () => {
    expect(() =>
      validatePayload("graph/components", {
        components: [{ id: -1, nodes: 1 }],
      }),
    ).toThrow();
    expect(() =>
      validatePayload("graph/components", {
        components: [{ id: 0, nodes: -1 }],
      }),
    ).toThrow();
    expect(() =>
      validatePayload("reviews/history", {
        items: [],
        individual_reviewed_pairs: -1,
      }),
    ).toThrow();
    expect(() =>
      validatePayload("reviews/history", {
        items: {},
        individual_reviewed_pairs: 0,
      }),
    ).toThrow();
  });
  it("distinguishes official slots, synthetic results and unavailable exports", () => {
    expect(() =>
      validatePayload("evaluation", {
        synthetic: false,
        status: "not_evaluated",
        models: [],
      }),
    ).not.toThrow();
    expect(() =>
      validatePayload("evaluation", {
        synthetic: true,
        status: "synthetic_trained_smoke",
        result: {},
      }),
    ).not.toThrow();
    expect(() =>
      validatePayload("evaluation", { synthetic: true, status: "unavailable" }),
    ).not.toThrow();
    expect(() =>
      validatePayload("evaluation", {
        synthetic: "true",
        status: "unavailable",
      }),
    ).toThrow();
    expect(() =>
      validatePayload("evaluation", { synthetic: true, status: "verified" }),
    ).toThrow();
  });
  it.each(["token", "status", "approved"])(
    "requires reference field %s",
    (field) =>
      expect(() =>
        validatePayload("references", {
          ...fixtures.references,
          [field]: undefined,
        }),
      ).toThrow(),
  );
  it("validates graphs for all graph/projection DTO routes", () => {
    for (const endpoint of ["graph", "graph/subgraph"]) {
      expect(() =>
        validatePayload(endpoint, {
          nodes: [{ id: "x", dataset: "generated" }],
          edges: [],
        }),
      ).not.toThrow();
      expect(() =>
        validatePayload(endpoint, {
          nodes: [{ id: "x", dataset: "generated" }],
          edges: [[0, -1]],
        }),
      ).toThrow();
    }
  });
  it("requires finite training-only PCA coordinates and explained variance", () => {
    const projection = {
      nodes: [{ id: "generated", dataset: "generated" }],
      edges: [],
      coordinates: [[0, 0, 0]],
      features: ["a", "b", "c"],
      explained_variance_ratio: [1, 0, 0],
      fit_scope: "training_only",
    };
    expect(() => validatePayload("projection", projection)).not.toThrow();
    for (const change of [
      { coordinates: undefined },
      { features: [] },
      { explained_variance_ratio: [NaN, 0, 0] },
      { explained_variance_ratio: [-1, 0, 0] },
      { explained_variance_ratio: [1.1, 0, 0] },
      { fit_scope: "heldout" },
    ]) {
      expect(() =>
        validatePayload("projection", { ...projection, ...change }),
      ).toThrow();
    }
  });
});
