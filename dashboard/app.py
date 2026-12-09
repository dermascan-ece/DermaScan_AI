"""Local dashboard: reads aggregate exports, never uploads medical images."""

import json
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="DermaScanAI Analytics", page_icon="🔬", layout="wide")
st.title("DermaScanAI Analytics")
st.caption("Model Evaluation Center · Prototype académique · Pas un diagnostic")
file = st.sidebar.text_input(
    "Export metrics.json local", "reports/synthetic-demo/evaluation/metrics.json"
)
path = Path(file)
if not path.is_file():
    st.info(
        "Non évalué — Données indisponibles. Lancer `uv run dermascan demo` ou sélectionner une évaluation réelle."
    )
    st.stop()
try:
    result = json.loads(path.read_text(encoding="utf-8"))
    if result["synthetic"]:
        st.warning("DÉMONSTRATION SYNTHÉTIQUE — Ces chiffres ne sont pas des performances réelles.")
    page = st.sidebar.radio(
        "Vue",
        [
            "Overview",
            "Model Leaderboard",
            "Dataset Explorer",
            "Model Evaluation",
            "Fairness & Bias",
            "Calibration & Uncertainty",
            "External Validation",
            "Error Analysis",
            "Reports",
        ],
    )
    if page == "Overview":
        st.write(result["model_version"], result["dataset_version"], result["endpoint"])
        columns = st.columns(4)
        for column, key in zip(columns, ["auroc", "sensitivity", "specificity", "n"], strict=True):
            value = result["metrics"][key]
            column.metric(key, f"{value:.3f}" if value is not None else "Indéfinie")
        st.json(result["confidence_intervals"])
        st.caption("Les objectifs sur validation ne garantissent pas la même spécificité sur test.")
    elif page == "Model Leaderboard":
        st.caption(
            "Comparaisons valides uniquement si signature de référence, endpoint et caractère synthétique concordent."
        )
        root = Path(st.sidebar.text_input("Répertoire des rapports", "reports"))
        records = []
        for metrics_path in sorted(root.rglob("metrics.json")) if root.is_dir() else []:
            try:
                candidate = json.loads(metrics_path.read_text(encoding="utf-8"))
                records.append(
                    {
                        "model": candidate["model_version"],
                        "dataset": candidate["dataset_version"],
                        "synthetic": candidate["synthetic"],
                        "endpoint": candidate["endpoint"],
                        "same_reference": candidate["provenance"]["reference_signature"]
                        == result["provenance"]["reference_signature"],
                        "auroc": candidate["metrics"]["auroc"],
                        "sensitivity": candidate["metrics"]["sensitivity"],
                        "specificity": candidate["metrics"]["specificity"],
                        "rejection_rate": candidate["rejection_rate"],
                    }
                )
            except (KeyError, ValueError, OSError):
                continue
        st.dataframe(records)
    elif page in {"Dataset Explorer", "External Validation"}:
        st.json(result["subgroup_metrics"]["dataset"])
        st.json(result["subgroup_metrics"]["image_type"])
        st.caption(
            "Ces effectifs décrivent les données évaluées, pas l’ensemble des données disponibles."
        )
    elif page == "Model Evaluation":
        st.json(result["multiclass"])
        st.json(result["metrics"])
        st.subheader("Observations acceptées")
        st.json(result["accepted_metrics"])
    elif page == "Fairness & Bias":
        st.write(
            "Phototypes annotés uniquement; effectifs faibles et facteurs de confusion à examiner."
        )
        st.json(result["subgroup_metrics"]["skin_tone"])
        st.json(result["absolute_subgroup_gaps"])
    elif page == "Calibration & Uncertainty":
        st.json(result["calibration"])
        curve = result["risk_coverage"]
        st.plotly_chart(
            go.Figure(
                go.Scatter(
                    x=[x["coverage"] for x in curve], y=[x["risk"] for x in curve], mode="lines"
                )
            )
        )
        st.metric("Rejet", f"{result['rejection_rate']:.1%}")
    elif page == "Error Analysis":
        st.dataframe(result.get("errors", []))
    elif page == "Reports":
        st.download_button(
            "Exporter les résultats JSON",
            json.dumps(result, indent=2, ensure_ascii=False),
            "metrics.json",
            "application/json",
        )
        st.json(result["provenance"])
    with st.expander("Limites et provenance", expanded=False):
        for limitation in result["limitations"]:
            st.write("• " + limitation)
except (KeyError, ValueError, OSError) as error:
    st.error(f"Export invalide : {error}")
