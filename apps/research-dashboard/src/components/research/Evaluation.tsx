"use client";

import dynamic from "next/dynamic";
import { api, type Mode, type ScientificResult } from "@/lib/api";
import { useData, ErrorState, Empty } from "./shared";
import { FlaskConical } from "lucide-react";
const Chart = dynamic(() => import("@/components/Chart"), { ssr: false });
export default function Evaluation({ mode }: { mode: Mode }) {
  const q = useData<{ status: string; result?: ScientificResult }>(
    "evaluation?mode=" + mode,
  );
  if (q.isError)
    return <ErrorState error={q.error} retry={() => q.refetch()} />;
  const result = q.data?.result;
  if (!result)
    return (
      <>
        <div className="model-list">
          {[
            "M0 / Référence",
            "M1 / CNN",
            "M2 / Vision Transformer",
            "M3 / PanDerm",
          ].map((n) => (
            <section className="panel" key={n}>
              <FlaskConical />
              <h3>{n}</h3>
              <span className="tag">Non évalué</span>
            </section>
          ))}
        </div>
        <Empty title="Les preuves précèdent les performances">
          P3 doit fournir les poids, prétraitements et prédictions liés au
          protocole approuvé. Aucun score officiel disponible.
        </Empty>
      </>
    );
  const roc = result.curves.roc;
  return (
    <>
      <div className="notice demo">
        Résultats du modèle entraîné sur données synthétiques par le moteur
        Python. Aucun score clinique.
      </div>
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
              {result.metrics[k] === null
                ? "—"
                : Number(result.metrics[k]).toFixed(3)}
            </strong>
          </div>
        ))}
      </section>
      <div className="two-columns">
        <section className="panel">
          <h3>ROC descriptive</h3>
          <Chart
            label="Courbe ROC du modèle synthétique"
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
        </section>
        <section className="panel">
          <h3>Risque – couverture</h3>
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
          <h3>Précision – rappel</h3>
          <Chart
            label="Courbe précision rappel synthétique"
            option={{
              grid: { left: 45, right: 20, bottom: 40 },
              xAxis: { type: "value", min: 0, max: 1 },
              yAxis: { type: "value", min: 0, max: 1 },
              series: [
                {
                  type: "line",
                  showSymbol: false,
                  data: result.curves.precision_recall.recall.map((x, i) => [
                    x,
                    result.curves.precision_recall.precision[i],
                  ]),
                },
              ],
            }}
          />
        </section>
        <section className="panel">
          <h3>Calibration après ajustement</h3>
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
        <h3>Matrice de confusion synthétique</h3>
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
