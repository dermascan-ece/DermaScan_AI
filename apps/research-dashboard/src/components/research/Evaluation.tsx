"use client";

import Chart from "@/components/VisibleChart";
import { api, type Mode, type ScientificResult } from "@/lib/api";
import { useData, ErrorState, Empty, SpaceIntro } from "./shared";
import { FlaskConical } from "lucide-react";
import { useState } from "react";
import { scientificDisplay, PIPELINE_LABELS } from "@/lib/scientific-display";
export default function Evaluation({ mode }: { mode: Mode }) {
  const [selected, setSelected] = useState("M0");
  const q = useData<{
    status: string;
    synthetic: boolean;
    result?: ScientificResult;
    models?: {
      name: string;
      status: string;
      reason?: string;
      result?: ScientificResult;
    }[];
  }>("evaluation?mode=" + mode);
  if (q.isError)
    return <ErrorState error={q.error} retry={() => q.refetch()} />;
  if (q.isPending)
    return (
      <p role="status">Vérification des résultats et de leur provenance…</p>
    );
  const candidate =
    mode === "synthetic"
      ? q.data?.result
      : q.data?.models?.find(
          (m) => m.name === selected && m.status === "verified",
        )?.result;
  let result: ScientificResult | undefined;
  try {
    if (q.data?.synthetic !== (mode === "synthetic"))
      throw new Error("Résultat dans un espace de données incompatible.");
    if (candidate) {
      result = scientificDisplay(candidate);
      if (result.synthetic !== (mode === "synthetic"))
        throw new Error(
          "Résultat synthétique interdit dans l’espace officiel.",
        );
    }
  } catch (e) {
    return <ErrorState error={e as Error} retry={() => q.refetch()} />;
  }
  if (!result)
    return (
      <>
        <div className="model-list">
          {(q.data?.models ?? []).map((model) => (
            <section className="panel" key={model.name}>
              <FlaskConical />
              <h2 className="scientific-heading">{model.name}</h2>
              <span className="tag">
                {model.status === "not_evaluated"
                  ? "Non évalué"
                  : (PIPELINE_LABELS[model.status] ?? "État non reconnu")}
              </span>
              {model.status === "verified" && (
                <button onClick={() => setSelected(model.name)}>
                  Ouvrir les résultats validés
                </button>
              )}
              {model.reason && <p>{model.reason}</p>}
            </section>
          ))}
        </div>
        <Empty title="Les preuves précèdent les performances">
          P3 doit fournir les poids, prétraitements et prédictions liés au
          protocole approuvé. Aucun score officiel disponible.
        </Empty>
      </>
    );
  const roc = result.curves?.roc;
  const pr = result.curves?.precision_recall;
  return (
    <>
      <SpaceIntro eyebrow="05 / EVALUATION STUDIO" title="Les preuves précèdent les performances" description="Métriques, calibration, incertitude et sous-groupes restent liés à un modèle et à un protocole vérifiés." meta={mode === "synthetic" ? "Résultats de démonstration" : "Résultats officiels conditionnels"} />
      <div className="notice demo">
        {mode === "synthetic"
          ? "Résultats du modèle entraîné sur données synthétiques par le moteur Python. Aucun score clinique."
          : "Résultats officiels enregistrés, liés au protocole, au modèle et à la réserve de calibration approuvés."}
      </div>
      {mode === "real" && (
        <label>
          Modèle évalué
          <select
            value={selected}
            onChange={(e) => setSelected(e.target.value)}
          >
            {q.data?.models?.map((m) => (
              <option key={m.name} value={m.name}>
                {m.name} · {PIPELINE_LABELS[m.status] ?? m.status}
              </option>
            ))}
          </select>
        </label>
      )}
      <section className="stats-strip">
        {[
          "sensitivity",
          "specificity",
          "auroc",
          "auprc",
          "f1",
          "balanced_accuracy",
        ].map((k) => (
          <div key={k}>
            <span>{k}</span>
            <strong>
              {result.metrics[k] == null
                ? "—"
                : Number(result.metrics[k]).toFixed(3)}
            </strong>
          </div>
        ))}
      </section>
      <div className="two-columns">
        <section className="panel">
          <h2 className="scientific-heading">ROC descriptive</h2>
          {roc ? (
            <Chart
              label={
                mode === "synthetic"
                  ? "Courbe ROC du modèle synthétique"
                  : "Courbe ROC officielle descriptive"
              }
              option={{
                grid: { left: 45, right: 20, bottom: 40 },
                xAxis: { type: "value", min: 0, max: 1 },
                yAxis: { type: "value", min: 0, max: 1 },
                series: [
                  {
                    type: "line",
                    data: roc.fpr.map((x, i) => [x, roc.tpr[i]]),
                    showSymbol: false,
                    lineStyle: { color: "#4fcdb3" },
                  },
                ],
              }}
            />
          ) : (
            <Empty title="ROC non définie pour cette cohorte" />
          )}
        </section>
        <section className="panel">
          <h2 className="scientific-heading">Risque – couverture</h2>
          <Chart
            label="Risque multiclasse et couverture synthétiques"
            option={{
              grid: { left: 45, right: 20, bottom: 40 },
              xAxis: { type: "value", min: 0, max: 1 },
              yAxis: { type: "value", min: 0, max: 1 },
              series: [
                {
                  type: "line",
                  data: result.risk_coverage.map((p) => [p.coverage, p.risk]),
                  showSymbol: false,
                  lineStyle: { color: "#e4b760" },
                },
              ],
            }}
          />
        </section>
      </div>
      <div className="two-columns">
        <section className="panel">
          <h2 className="scientific-heading">Précision – rappel</h2>
          {pr ? (
            <Chart
              label={
                mode === "synthetic"
                  ? "Courbe précision rappel synthétique"
                  : "Courbe précision rappel officielle descriptive"
              }
              option={{
                grid: { left: 45, right: 20, bottom: 40 },
                xAxis: { type: "value", min: 0, max: 1 },
                yAxis: { type: "value", min: 0, max: 1 },
                series: [
                  {
                    type: "line",
                    showSymbol: false,
                    data: pr.recall.map((x, i) => [x, pr.precision[i]]),
                  },
                ],
              }}
            />
          ) : (
            <Empty title="Précision rappel non définie pour cette cohorte" />
          )}
        </section>
        <section className="panel">
          <h2 className="scientific-heading">Calibration après ajustement</h2>
          <Chart
            label="Fiabilité synthétique, intervalles non vides"
            option={{
              grid: { left: 45, right: 20, bottom: 40 },
              xAxis: { type: "value", min: 0, max: 1 },
              yAxis: { type: "value", min: 0, max: 1 },
              series: [
                {
                  type: "line",
                  showSymbol: true,
                  data: result.calibration.after.reliability
                    .filter((r) => r.n > 0)
                    .map((r) => [r.confidence, r.accuracy]),
                },
              ],
            }}
          />
          <p className="muted">
            Axe horizontal : confiance moyenne ; vertical : exactitude. Les
            cases vides sont omises.
          </p>
        </section>
      </div>
      <section className="panel">
        <h2 className="scientific-heading">
          {mode === "synthetic"
            ? "Matrice de confusion synthétique"
            : "Matrice de confusion officielle"}
        </h2>
        <Chart
          label="Matrice de confusion, valeurs disponibles en texte ci-dessous"
          option={{
            grid: { left: 90, right: 35, bottom: 65 },
            xAxis: { type: "category", data: result.multiclass.class_order },
            yAxis: { type: "category", data: result.multiclass.class_order },
            visualMap: {
              min: 0,
              max: Math.max(1, ...result.multiclass.confusion_matrix.flat()),
              orient: "horizontal",
              left: "center",
              bottom: 0,
            },
            series: [
              {
                type: "heatmap",
                label: { show: true },
                data: result.multiclass.confusion_matrix.flatMap((row, y) =>
                  row.map((v, x) => [x, y, v]),
                ),
              },
            ],
          }}
        />
        <p>
          Taux de rejet : {result.rejection_rate}. Lignes : référence ; colonnes
          : prédiction.
        </p>
      </section>
      {[
        ["Matrice de confusion", result.multiclass],
        ["Calibration & incertitude", result.calibration],
        ["Intervalles de confiance", result.confidence_intervals],
        ["Sous-groupes & biais", result.subgroup_metrics],
      ].map(([title, value]) => (
        <details className="panel" key={String(title)}>
          <summary>{String(title)}</summary>
          <pre>{JSON.stringify(value, null, 2)}</pre>
        </details>
      ))}
      <p className="muted">
        Les métriques proviennent de Python. Le frontend ne recalcule aucun
        estimateur scientifique.
      </p>
    </>
  );
}
