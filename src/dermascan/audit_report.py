"""Compact, shareable audit figures without row-level medical metadata."""

import html
from pathlib import Path
from typing import Any

import plotly.graph_objects as go


def render_audit(summary: dict[str, Any], output: Path) -> None:
    counts = summary["distributions"]["original_label"]
    lines = [
        "# Rapport d’audit des données",
        "",
        "Effectifs réellement observés lors de l’exécution locale.",
        "",
        f"Images référencées : **{summary['total_images']}**; lisibles : **{summary['readable_images']}**.",
        f"Groupes de doublons exacts : **{len(summary['exact_duplicate_groups'])}**.",
        f"Paires de similarité non confirmées à revoir : **{summary['near_duplicate_candidates']}**.",
        "",
        "| Catégorie source | Images |",
        "|---|---|",
    ]
    if summary.get("synthetic"):
        lines.insert(2, "DÉMONSTRATION SYNTHÉTIQUE : aucune donnée médicale réelle dans cet audit.")
    lines += [f"| {name} | {count} |" for name, count in sorted(counts.items())]
    lines += [
        "",
        "## Limites",
        "",
        "La lisibilité et les signaux techniques ne prouvent pas la qualité clinique. Aucun fichier supprimé. Une similarité n’est pas une preuve de doublon.",
        "",
        "Les phototypes absents restent absents. Aucune performance de modèle n’est mesurée par cet audit.",
        "",
        "Source/licence : voir le manifeste d’acquisition et DATA_LICENSES.md. Les données conservent leurs licences propres.",
    ]
    text = "\n".join(lines) + "\n"
    (output / "audit_summary.md").write_text(text, encoding="utf-8")
    figures = [
        go.Figure(
            go.Bar(x=[html.escape(str(name)) for name in counts], y=list(counts.values()))
        ).update_layout(title="Distribution des catégories source", yaxis_title="Images")
    ]
    missing = summary["missing_metadata"]
    figures.append(
        go.Figure(go.Bar(x=list(missing), y=list(missing.values()))).update_layout(
            title="Annotations manquantes", yaxis_title="Images"
        )
    )
    signals = summary.get("quality_flag_counts", {})
    figures.append(
        go.Figure(go.Bar(x=list(signals), y=list(signals.values()))).update_layout(
            title="Signaux techniques à vérifier - aucun rejet automatique", yaxis_title="Images"
        )
    )
    blocks = [
        figure.to_html(full_html=False, include_plotlyjs=index == 0)
        for index, figure in enumerate(figures)
    ]
    document = "<!doctype html><html lang='fr'><meta charset='utf-8'><title>DermaScanAI - Audit</title><style>body{font:16px system-ui;max-width:1150px;margin:40px auto;padding:24px;color:#183541}h1{color:#087d81}pre{white-space:pre-wrap}</style>"
    document += (
        "<h1>DermaScanAI · Audit des données</h1><pre>"
        + html.escape(text)
        + "</pre>"
        + "".join(blocks)
        + "</html>"
    )
    (output / "audit_summary.html").write_text(document, encoding="utf-8")
