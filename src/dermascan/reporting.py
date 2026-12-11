"""Offline HTML figures and French evaluation reports, without medical images."""

import html
import json
from pathlib import Path
from typing import Any

import plotly.graph_objects as go

from dermascan.evaluation import aggregate_export


def report(result: dict[str, Any], output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    label = (
        "DÉMONSTRATION SYNTHÉTIQUE - aucune performance réelle"
        if result["synthetic"]
        else "Évaluation expérimentale"
    )
    lines = [
        "# Rapport d’évaluation P2",
        "",
        label,
        "",
        f"Modèle : {result['model_version']}. Données : {result['dataset_version']}.",
        f"Endpoint : {result['endpoint']}.",
        "",
        "Les seuils, la température et le rejet ont été fixés sur validation.",
        "",
        "| Mesure | Valeur | IC 95 % groupé |",
        "|---|---|---|",
    ]
    for key in ["auroc", "auprc", "sensitivity", "specificity", "f1", "brier"]:
        value = result["metrics"][key]
        interval = result["confidence_intervals"].get(key, {})
        display = f"{value:.4f}" if value is not None else "Indéfinie"
        low, high = interval.get("lower"), interval.get("upper")
        ci = (
            f"[{low:.4f}, {high:.4f}]"
            if low is not None
            else "Indisponible : " + interval.get("status", "non estimable")
        )
        lines.append(f"| {key} | {display} | {ci} |")
    lines += [
        "",
        f"Effectif complet : {result['metrics']['n']}; couverture : {result['coverage']:.2%}; taux de rejet : {result['rejection_rate']:.2%}.",
        "",
        "Les performances complètes restent la référence; le rejet ne masque pas les erreurs.",
        "Le risque multiclasse ne garantit jamais la fiabilité binaire. Les IC dégénérés sont signalés, sans supposer l’indépendance des images.",
        "",
        "## Limites",
        "",
    ] + [f"- {limit}" for limit in result["limitations"]]
    text = "\n".join(lines) + "\n"
    (output / "evaluation.md").write_text(text, encoding="utf-8")
    figures = []
    reliability = [r for r in result["calibration"]["after"]["reliability"] if r["n"]]
    figure = go.Figure()
    figure.add_scatter(x=[0, 1], y=[0, 1], mode="lines", name="Idéal")
    figure.add_scatter(
        x=[r["confidence"] for r in reliability],
        y=[r["accuracy"] for r in reliability],
        mode="lines+markers",
        name="Observé",
    )
    figure.update_layout(
        title="Calibration : confiance de la classe prédite",
        xaxis_title="Confiance",
        yaxis_title="Exactitude",
    )
    figures.append(("calibration", figure))
    curve = result["risk_coverage"]
    figure = go.Figure(
        go.Scatter(x=[r["coverage"] for r in curve], y=[r["risk"] for r in curve], mode="lines")
    )
    figure.update_layout(
        title="Risque catégoriel - couverture (descriptif)",
        xaxis_title="Couverture",
        yaxis_title="Taux d’erreur parmi les acceptés",
    )
    figures.append(("risk_coverage", figure))
    if result.get("binary_risk_coverage") is not None:
        curve = result["binary_risk_coverage"]
        figure = go.Figure(
            go.Scatter(x=[r["coverage"] for r in curve], y=[r["risk"] for r in curve], mode="lines")
        )
        figure.update_layout(
            title="Risque binaire – couverture (seuil fixé sur validation)",
            xaxis_title="Couverture",
            yaxis_title="Taux d’erreur binaire parmi les acceptés",
        )
        figures.append(("binary_risk_coverage", figure))
        lines_selective = json.dumps(result["selective"], ensure_ascii=False, indent=2)
        with (output / "evaluation.md").open("a", encoding="utf-8") as stream:
            stream.write(
                "\n## Rejet et objectifs distincts\n\n```json\n" + lines_selective + "\n```\n"
            )
    figure = go.Figure(
        go.Heatmap(
            z=result["multiclass"]["confusion_matrix"],
            x=result["multiclass"]["class_order"],
            y=result["multiclass"]["class_order"],
            texttemplate="%{z}",
        )
    )
    figure.update_layout(
        title="Matrice de confusion catégorielle", xaxis_title="Prédiction", yaxis_title="Référence"
    )
    figures.append(("confusion", figure))
    if result.get("curves", {}).get("roc"):
        roc = result["curves"]["roc"]
        figure = go.Figure(go.Scatter(x=roc["fpr"], y=roc["tpr"], mode="lines"))
        figure.update_layout(
            title="ROC descriptive sur évaluation - seuil opérationnel fixé sur validation",
            xaxis_title="Taux de faux positifs",
            yaxis_title="Sensibilité",
        )
        figures.append(("roc", figure))
        pr = result["curves"]["precision_recall"]
        figure = go.Figure(go.Scatter(x=pr["recall"], y=pr["precision"], mode="lines"))
        figure.update_layout(
            title="Précision-rappel (descriptif)", xaxis_title="Rappel", yaxis_title="Précision"
        )
        figures.append(("precision_recall", figure))
    tones = result["subgroup_metrics"].get("skin_tone", {})
    annotated = [
        (name, item)
        for name, item in tones.items()
        if name != "unknown" and item["metrics"]["sensitivity"] is not None
    ]
    if annotated:
        figure = go.Figure(
            go.Bar(
                x=[f"{name} (n={item['n']})" for name, item in annotated],
                y=[item["metrics"]["sensitivity"] for _, item in annotated],
            )
        )
        figure.update_layout(
            title="Sensibilité par annotation de phototype - comparaison descriptive",
            yaxis_title="Sensibilité au seuil fixé sur validation",
        )
        figures.append(("subgroups", figure))
    blocks: list[str] = []
    for name, figure in figures:
        figure.write_html(output / f"{name}.html", include_plotlyjs=True)
        blocks.append(
            figure.to_html(full_html=False, include_plotlyjs=True if not blocks else False)
        )
    document = "<!doctype html><html lang='fr'><meta charset='utf-8'><title>DermaScanAI - Évaluation</title>"
    document += "<style>body{font:16px system-ui;max-width:1100px;margin:40px auto;padding:24px;color:#152f3b}pre{white-space:pre-wrap}h1{color:#087f83}</style>"
    document += (
        f"<h1>{html.escape(label)}</h1><pre>{html.escape(text)}</pre>" + "".join(blocks) + "</html>"
    )
    (output / "evaluation.html").write_text(document, encoding="utf-8")
    # Aggregate export intended for P4/P5. Error lists and validation identities stay local.
    public = aggregate_export(result)
    (output / "performance_public.json").write_text(
        json.dumps(public, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8"
    )
