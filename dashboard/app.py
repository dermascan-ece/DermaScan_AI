"""Local P2 evidence dashboard, with strict real/synthetic selection."""

import json
from pathlib import Path

import plotly.graph_objects as go
import polars as pl
import streamlit as st

from dermascan.io import safe_path

st.set_page_config(page_title="DermaScanAI Analytics", page_icon="🔬", layout="wide")
st.markdown(
    """<style>.block-container{padding-top:2rem;max-width:1450px}div[data-testid="stMetric"]{border:1px solid #71899840;border-radius:12px;padding:14px}h1{letter-spacing:-.04em}div[data-testid="stSidebar"]{border-right:1px solid #71899830}</style>""",
    unsafe_allow_html=True,
)
st.title("DermaScanAI Analytics")
st.caption("MODEL EVALUATION CENTER · Données, preuves et reproductibilité · Prototype académique")
metrics_file = st.sidebar.text_input("Export metrics.json local", "")
mode = st.sidebar.selectbox("Espace de travail", ["Résultats réels", "Démonstration synthétique"])
reports_root = Path(st.sidebar.text_input("Répertoire des rapports", "reports"))
views = [
    "Overview",
    "Dataset Explorer",
    "Data Quality",
    "Data Split",
    "Model Leaderboard",
    "Model Evaluation",
    "Fairness & Bias",
    "Calibration & Uncertainty",
    "External Validation",
    "Error Analysis",
    "Experiment Tracking",
    "Reports",
]
page = st.sidebar.radio("Vue", views)


@st.cache_data(show_spinner=False)
def load_json(filename: str, modified_ns: int):
    return json.loads(Path(filename).read_text(encoding="utf-8"))


def read_json(path: Path):
    try:
        value = load_json(str(path), path.stat().st_mtime_ns)
        if not isinstance(value, (dict, list)):
            raise ValueError("Un objet ou tableau JSON est attendu")
        return value
    except (OSError, ValueError) as error:
        st.error(f"Fichier JSON indisponible ou invalide : {path.name} — {error}")
        return {}


def matches_mode(path: Path):
    if path.name == "audit.json":
        content = read_json(path)
        flag = content.get("synthetic") if isinstance(content, dict) else None
        if flag is not None:
            return bool(flag) == (mode == "Démonstration synthétique")
    return ("synthetic" in str(path).lower()) == (mode == "Démonstration synthétique")


result = None
path = Path(metrics_file) if metrics_file else None
if path and path.is_file():
    try:
        candidate = read_json(path)
        required_export = {
            "synthetic",
            "metrics",
            "multiclass",
            "calibration",
            "subgroup_metrics",
            "absolute_subgroup_gaps",
            "accepted_metrics",
            "rejection_rate",
            "coverage",
            "risk_coverage",
            "limitations",
            "model_version",
            "dataset_version",
            "endpoint",
        }
        if not isinstance(candidate, dict) or not required_export.issubset(candidate):
            st.error("Export incomplet : sélectionner le metrics.json produit par le pipeline P2.")
        elif bool(candidate.get("synthetic")) != (mode == "Démonstration synthétique"):
            st.warning(
                "Cet export appartient à un autre espace. Choisir explicitement le mode réel ou synthétique correspondant."
            )
        else:
            result = candidate
    except (ValueError, OSError) as error:
        st.error(f"Export invalide : {error}")
elif path:
    st.warning("Le fichier metrics.json indiqué est introuvable.")
if mode == "Démonstration synthétique":
    st.warning("DÉMONSTRATION SYNTHÉTIQUE — Ces chiffres ne sont pas des performances réelles.")
audits = (
    sorted(
        (p for p in reports_root.rglob("audit.json") if matches_mode(p)),
        key=lambda p: p.stat().st_mtime_ns,
        reverse=True,
    )
    if reports_root.is_dir()
    else []
)
audit_choice = st.sidebar.selectbox("Audit de données", ["Aucun"] + [str(p) for p in audits])
audit_path = Path(audit_choice) if audit_choice != "Aucun" else None
try:
    audit = read_json(audit_path) if audit_path else None
except (OSError, ValueError) as error:
    st.error(f"Audit invalide : {error}")
    audit = None
splits = (
    sorted(Path("data/splits").rglob("split_manifest.json"))
    if mode == "Résultats réels" and Path("data/splits").is_dir()
    else sorted(p for p in reports_root.rglob("split_manifest.json") if matches_mode(p))
    if reports_root.is_dir()
    else []
)
split_choice = st.sidebar.selectbox("Découpage", ["Aucun"] + [str(p) for p in splits])
split = read_json(Path(split_choice)) if split_choice != "Aucun" else None
if not audit and audits:
    audit_path = audits[0]
    audit = read_json(audit_path)
if audit and (
    not isinstance(audit, dict)
    or not {
        "total_images",
        "readable_images",
        "exact_duplicate_groups",
        "near_duplicate_candidates",
        "annotation_conflicts",
        "errors",
    }.issubset(audit)
):
    st.error("Structure du rapport d’audit invalide.")
    audit = None
if split and (
    not isinstance(split, dict) or not {"counts", "request", "files", "warnings"}.issubset(split)
):
    st.error("Structure du manifeste de découpage invalide.")
    split = None
if audit_path and audit_path.parent.name == "audit" and "unified-v" in str(audit_path):
    st.caption(
        "Catalogue réel unifié · HAM10000 + ISIC 2016 + PAD local · masques et fichiers macOS exclus des photographies"
    )
if not split and splits:
    preferred = Path("data/splits/v0.4.0/allhash_guard_unique/split_manifest.json")
    selected_split = preferred if preferred in splits else splits[0]
    split_choice = str(selected_split)
    split = read_json(selected_split)

st.subheader(page)
if page == "Overview":
    cols = st.columns(4)
    for col, name, value in zip(
        cols,
        [
            "Images référencées",
            "Images lisibles",
            "Modèles sélectionnés",
            "Groupes de doublons exacts",
        ],
        [
            audit.get("total_images") if audit else None,
            audit.get("readable_images") if audit else None,
            1 if result else 0,
            len(audit.get("exact_duplicate_groups", [])) if audit else None,
        ],
        strict=True,
    ):
        col.metric(name, "Indisponible" if value is None else str(value))
    if audit:
        st.caption(f"Audit : {audit_path} · Lisibilité technique, pas validation clinique.")
        summary_path = audit_path.parent.parent / "data_summary.json" if audit_path else None
        if summary_path and summary_path.is_file():
            data_summary = read_json(summary_path)
            st.caption(
                f"P2 0.6.0 · données source {data_summary['version']} · {data_summary['unique_readable_sha256']} fichiers photographiques uniques par SHA-256 · {data_summary['quarantined_photographs']} photographies en quarantaine"
            )
            st.dataframe(
                [
                    {
                        "Dataset": name,
                        "Photographies": item["photographs"],
                        "Uniques SHA-256": item["unique_sha256"],
                        "Licence": ", ".join(item["license"]),
                        "Statut": json.dumps(item["usage_status"]),
                    }
                    for name, item in data_summary["datasets"].items()
                ],
                hide_index=True,
                width="stretch",
            )
            st.warning(
                "PAD : métadonnées issues d’un miroir non identique aux octets de l’éditeur, provenance à revoir. ISIC 2016 : patients/lésions inconnus. Aucun résultat de modèle officiel."
            )
        counts = audit["distributions"]["original_label"]
        st.plotly_chart(
            go.Figure(go.Bar(x=list(counts), y=list(counts.values()))).update_layout(
                title="Annotations source", yaxis_title="Images"
            ),
            width="stretch",
        )
    if result:
        st.write(result["model_version"], result["endpoint"])
        st.json(result["confidence_intervals"])
    if not result:
        st.info("Non évalué — Aucun résultat de modèle dans cet espace.")
elif page in ["Dataset Explorer", "Data Quality"]:
    if not audit:
        st.info("Données indisponibles — produire un audit puis sélectionner son rapport.")
    elif page == "Data Quality":
        graph_path = Path("reports/v0.5.0/graph/graph_plotly.json")
        if mode == "Résultats réels" and graph_path.is_file():
            with st.expander("Comprendre la composante de 2 297 images"):
                import plotly.io as pio

                if st.checkbox("Charger la visualisation interactive du graphe"):
                    st.plotly_chart(
                        pio.from_json(graph_path.read_text(encoding="utf-8")), width="stretch"
                    )
                st.caption(
                    "Chaque sommet représente un groupe d’identité documentée. Les liens sont des hypothèses visuelles; zoomer et survoler pour explorer. Aucun lien supprimé."
                )
                graph_summary = Path("reports/v0.5.0/graph/graph_summary.json")
                if graph_summary.is_file():
                    st.json(read_json(graph_summary)["largest_component"])
        cols = st.columns(3)
        cols[0].metric("Fichiers lisibles", audit["readable_images"])
        cols[1].metric("Candidats de similarité", audit["near_duplicate_candidates"])
        cols[2].metric("Conflits de catégories sur doublons", len(audit["annotation_conflicts"]))
        st.caption("Un candidat ou un signal de flou ne constitue pas un rejet clinique.")
        if mode == "Résultats réels" and st.checkbox("Ouvrir la revue persistante et croisée P2"):
            from dermascan.dashboard_review import review_panel

            population = st.selectbox(
                "Population de revue",
                [
                    "52 groupes historiques",
                    "Ponts structurels du graphe",
                    "Inter-datasets (3 883 candidats)",
                ],
            )
            graph_mode = population == "Ponts structurels du graphe"
            cross_mode = population.startswith("Inter-datasets")
            review_panel(
                Path("reports/v0.5.0/cross_dataset_review/queue.json")
                if cross_mode
                else Path("reports/v0.5.0/graph/review/queue.json")
                if graph_mode
                else Path("reports/v0.4.0/review/queue.json"),
                Path("data/unified/v0.4.0/unified_catalogue.parquet")
                if cross_mode
                else Path("data/unified/v0.5.0/ham_unique.parquet")
                if graph_mode
                else Path("data/unified/v0.3.0/ham_conservative.parquet"),
                Path(".") if cross_mode else Path("data/raw/ham10000"),
                Path("data/reviews/cross-v0.5.0.sqlite3")
                if cross_mode
                else Path("data/reviews/graph-v0.5.0.sqlite3")
                if graph_mode
                else Path("data/reviews/v0.4.0.sqlite3"),
            )
        mask_summary = Path("reports/v0.4.0/masks/mask_audit_summary.json")
        if mode == "Résultats réels" and mask_summary.is_file():
            with st.expander("Masques : audit morphologique et limites"):
                st.json(read_json(mask_summary))
        st.json(
            {
                "status": audit["status"],
                "quality_signals": audit.get("quality_flag_counts", {}),
                "missing_metadata": audit["missing_metadata"],
                "dimensions": audit.get("dimensions", {}),
                "performance": audit.get("performance", {}),
            }
        )
        st.dataframe(audit["errors"], width="stretch")
        st.json(audit["exact_duplicate_groups"])
        if (
            audit_path
            and (audit_path.parent / "duplicate_candidates.json").exists()
            and st.checkbox("Comparer des candidats autorisés, sans décision automatique")
        ):
            pairs = read_json(audit_path.parent / "duplicate_candidates.json")
            priority = st.selectbox(
                "Priorité de revue", ["both_hashes", "phash_only", "dhash_only"]
            )
            pairs = [
                pair
                for pair in pairs
                if pair.get("priority") == priority and pair["status"] == "review_required"
            ]
            if pairs:
                index = st.selectbox(
                    "Paire",
                    range(min(len(pairs), 500)),
                    format_func=lambda i: f"{pairs[i]['left']} / {pairs[i]['right']}",
                )
                selected = pairs[index]
                st.json(selected)
                root = Path(
                    st.text_input(
                        "Racine des images de revue",
                        "."
                        if audit_path and "unified-v" in str(audit_path)
                        else "data/raw/ham10000",
                    )
                )
                catalogue = pl.read_parquet(audit_path.parent / "catalogue.parquet")
                columns = st.columns(2)
                for column, side in zip(columns, ["left", "right"], strict=True):
                    row = catalogue.filter(pl.col("image_id") == selected[side]).row(0, named=True)
                    if (
                        row["dataset"] in {"ham10000", "pad_ufes_20", "isic2016"}
                        and row.get("license")
                        and row.get("usage_status") == "reviewed"
                    ):
                        column.image(
                            str(safe_path(root, row["image_path"])),
                            caption=f"{row['image_id']} · {row.get('lesion_id')} · {row['original_label']}",
                            width=400,
                        )
                st.caption(
                    "Consigner toute confirmation ou exclusion dans un ledger daté avec relecteur, puis générer un nouveau découpage candidat. Aucun regroupement ou retrait automatique ici."
                )
    else:
        st.json(audit["distributions"])
        if audit_path and (audit_path.parent / "catalogue.parquet").is_file():
            catalogue = pl.read_parquet(audit_path.parent / "catalogue.parquet")
            datasets = st.multiselect("Datasets", sorted(catalogue["dataset"].unique().to_list()))
            if datasets:
                catalogue = catalogue.filter(pl.col("dataset").is_in(datasets))
            categories = st.multiselect(
                "Catégories source", sorted(catalogue["original_label"].unique().to_list())
            )
            search = st.text_input("Rechercher un identifiant", "")
            if categories:
                catalogue = catalogue.filter(pl.col("original_label").is_in(categories))
            if search:
                catalogue = catalogue.filter(pl.col("image_id").str.contains(search, literal=True))
            st.caption(f"{len(catalogue)} lignes filtrées; aperçu limité à 500.")
            st.dataframe(
                catalogue.select(
                    [
                        c
                        for c in [
                            "image_id",
                            "dataset",
                            "original_label",
                            "age",
                            "sex",
                            "anatomical_site",
                            "image_type",
                            "skin_tone",
                            "audit_status",
                            "quality_flags",
                        ]
                        if c in catalogue.columns
                    ]
                ).head(500),
                width="stretch",
            )
            if len(catalogue) and st.checkbox(
                "Afficher une image HAM10000/PAD dont l’usage local est autorisé"
            ):
                root = Path(
                    st.text_input(
                        "Racine des images",
                        "."
                        if audit_path and "unified-v" in str(audit_path)
                        else "data/raw/ham10000",
                    )
                )
                identifier = st.selectbox("Image", catalogue["image_id"].head(500).to_list())
                row = catalogue.filter(pl.col("image_id") == identifier).row(0, named=True)
                if (
                    row["dataset"] in {"ham10000", "pad_ufes_20", "isic2016"}
                    and row.get("license")
                    and row.get("usage_status") == "reviewed"
                ):
                    st.image(str(safe_path(root, row["image_path"])), caption=identifier, width=400)
                else:
                    st.info("Visualisation bloquée : provenance ou autorisation à vérifier.")
elif page == "Data Split":
    closure_path = Path("data/splits/v0.5.0/split_comparison.json")
    if mode == "Résultats réels" and closure_path.is_file():
        with st.expander("Étude A / B / C et décision requise"):
            st.json(read_json(closure_path))
    comparison_path = Path("data/splits/v0.4.0/split_comparison.json")
    if mode == "Résultats réels" and comparison_path.is_file():
        comparison = read_json(comparison_path)
        st.caption("Comparaison de qualité des découpages, sans performance de modèle.")
        st.dataframe(
            [
                {
                    "Stratégie": name,
                    "Images": item["images"],
                    "Plus grand groupe provisoire": item["largest_component_images"],
                    "Paires suspectes traversantes": item["unconfirmed_cross_partition_pairs"],
                    **{
                        part: item["counts"][part]["images"]
                        for part in ["train", "validation", "test"]
                    },
                }
                for name, item in comparison["studies"].items()
            ],
            hide_index=True,
            width="stretch",
        )
        st.warning(
            "Proposition : allhash_guard_unique. Le regroupement conservateur traite les liens connus sans confirmer une identité clinique. Validation P2/P3 requise."
        )
    if not split:
        st.info("Découpage indisponible.")
    else:
        if not split.get("frozen"):
            st.warning(
                "DÉCOUPAGE CANDIDAT — revue scientifique de deux membres en attente. Ne pas lancer l’évaluation finale."
            )
        st.dataframe(
            [
                {"split": name, **item, "classes": json.dumps(item["classes"])}
                for name, item in split["counts"].items()
            ],
            width="stretch",
        )
        st.json(
            {
                "status": split.get("status"),
                "request": split["request"],
                "files": split["files"],
                "warnings": split["warnings"],
                "approval": split.get("approval"),
            }
        )
        if st.button("Vérifier les empreintes et les groupes"):
            from dermascan.split import verify_split

            try:
                verify_split(Path(split_choice).parent)
                st.success("Empreintes et absence de chevauchement connu vérifiées.")
            except (ValueError, OSError) as error:
                st.error(str(error))
elif page == "Model Leaderboard":
    records = []
    for filename in sorted(reports_root.rglob("metrics.json")) if reports_root.is_dir() else []:
        try:
            item = read_json(filename)
            if bool(item["synthetic"]) != (mode == "Démonstration synthétique"):
                continue
            records.append(
                {
                    "model": item["model_version"],
                    "dataset": item["dataset_version"],
                    "endpoint": item["endpoint"],
                    "reference_signature": item["provenance"]["reference_signature"],
                    **{
                        key: item["metrics"].get(key)
                        for key in ["n", "auroc", "auprc", "sensitivity", "specificity", "f1"]
                    },
                    "rejection_rate": item["rejection_rate"],
                }
            )
        except (ValueError, KeyError, OSError):
            continue
    st.caption(
        "Comparer uniquement les lignes avec les mêmes références, endpoint et protocole. Temps d’inférence indisponible tant que P3 ne le fournit pas."
    )
    st.dataframe(records, width="stretch")
    if not records:
        st.info("Non évalué — aucun résultat de modèle dans cet espace.")
elif page == "Experiment Tracking":
    directory = Path(st.text_input("Stockage MLflow local", "mlruns"))
    from dermascan.tracking import local_runs

    runs = local_runs(directory, mode == "Démonstration synthétique")
    st.write(f"{len(runs)} runs locaux dans cet espace.")
    st.caption(
        "Ouvrir MLflow avec `uv run mlflow ui --backend-store-uri ./mlruns --host 127.0.0.1`. Aucun transfert de données."
    )
    st.dataframe(runs, width="stretch")
elif page == "Reports" and not result:
    st.info("Non évalué — rapports de données disponibles; aucun score officiel de modèle.")
    for label, filename in [
        ("Clôture P2 0.6", "docs/p2/PROGRESS.md"),
        ("Analyse du graphe", "reports/v0.5.0/graph/graph_summary.json"),
        ("Résumé des données", "reports/real/unified-v0.4.0/data_summary.json"),
        ("Priorisation des similarités", "reports/v0.4.0/review/queue_summary.json"),
        ("Audit des masques", "reports/v0.4.0/masks/mask_audit_summary.json"),
        ("Performance du pipeline", "reports/v0.4.0/similarity_benchmark.json"),
        ("Avancement P2", "docs/p2/PROGRESS.md"),
        ("Rapport scientifique", "docs/p2/REPORT_V05.md"),
        ("Corrections de l’audit", "AUDIT_CORRECTIONS.md"),
        ("Second audit", "AUDIT_CORRECTIONS_V2.md"),
        ("Guide revue humaine", "GUIDE_REVUE_HUMAINE.md"),
        ("Procédure de gel", "docs/p2/FREEZE_PROTOCOL.md"),
    ]:
        target = Path(filename)
        if target.is_file():
            st.download_button(label, target.read_bytes(), target.name)
    figure_root = Path("reports/v0.4.0/figures")
    for target in sorted(figure_root.glob("*.png")):
        with st.expander(target.stem):
            st.image(str(target))
            pdf = target.with_suffix(".pdf")
            if pdf.is_file():
                st.download_button("Télécharger PDF", pdf.read_bytes(), pdf.name, key=pdf.stem)
elif not result:
    st.info(
        "Non évalué — P3 doit fournir les prédictions, puis P2 exécute evaluate-model après les trois approbations du protocole."
    )
elif page == "Model Evaluation":
    cols = st.columns(2)
    curves = result.get("curves", {})
    if curves.get("roc"):
        cols[0].plotly_chart(
            go.Figure(go.Scatter(x=curves["roc"]["fpr"], y=curves["roc"]["tpr"])).update_layout(
                title="ROC descriptive", xaxis_title="FPR", yaxis_title="Sensibilité"
            ),
            width="stretch",
        )
        cols[1].plotly_chart(
            go.Figure(
                go.Scatter(
                    x=curves["precision_recall"]["recall"],
                    y=curves["precision_recall"]["precision"],
                )
            ).update_layout(
                title="Précision-rappel", xaxis_title="Rappel", yaxis_title="Précision"
            ),
            width="stretch",
        )
    matrix = result["multiclass"]
    st.plotly_chart(
        go.Figure(
            go.Heatmap(
                z=matrix["confusion_matrix"],
                x=matrix["class_order"],
                y=matrix["class_order"],
                texttemplate="%{z}",
            )
        ).update_layout(
            title="Confusion catégorielle", xaxis_title="Prédiction", yaxis_title="Référence"
        ),
        width="stretch",
    )
    st.json(
        {
            "complete": result["metrics"],
            "accepted": result["accepted_metrics"],
            "per_class": matrix["per_class"],
        }
    )
elif page == "Fairness & Bias":
    st.caption(
        "Responsible AI : annotations fournies uniquement; petits effectifs, sélection et facteurs de confusion à examiner."
    )
    st.json(result["subgroup_metrics"]["skin_tone"])
    st.json(result["absolute_subgroup_gaps"])
    st.json(result.get("subgroup_gap_confidence_intervals", {}))
elif page == "Calibration & Uncertainty":
    rel = [r for r in result["calibration"]["after"]["reliability"] if r["n"]]
    figure = go.Figure(go.Scatter(x=[0, 1], y=[0, 1], name="Idéal"))
    figure.add_scatter(
        x=[r["confidence"] for r in rel], y=[r["accuracy"] for r in rel], name="Observé"
    )
    st.plotly_chart(
        figure.update_layout(
            title="Fiabilité top-label", xaxis_title="Confiance", yaxis_title="Exactitude"
        ),
        width="stretch",
    )
    curve = result["risk_coverage"]
    st.plotly_chart(
        go.Figure(
            go.Scatter(x=[x["coverage"] for x in curve], y=[x["risk"] for x in curve])
        ).update_layout(title="Risque multiclasse – couverture (descriptif)"),
        width="stretch",
    )
    st.caption(
        "Le risque multiclasse ne garantit pas la fiabilité de la décision binaire. Objectif de rejet à valider avant le test."
    )
    if result.get("binary_risk_coverage") is not None:
        curve = result["binary_risk_coverage"]
        st.plotly_chart(
            go.Figure(
                go.Scatter(x=[x["coverage"] for x in curve], y=[x["risk"] for x in curve])
            ).update_layout(title="Risque binaire – couverture (seuil fixé sur validation)"),
            width="stretch",
        )
        st.json(result["selective"])
        st.json(result.get("uncertainty_confidence_intervals", {}))
    st.json(result["calibration"])
    st.metric("Rejet", f"{result['rejection_rate']:.1%}")
elif page == "External Validation":
    st.json(result["subgroup_metrics"]["dataset"])
    st.json(result["subgroup_metrics"]["image_type"])
    st.caption(
        "Une image de Drive ne devient pas un test externe indépendant par son seul emplacement."
    )
elif page == "Error Analysis":
    st.subheader("Erreurs binaires au seuil fixé sur validation")
    st.dataframe(result.get("binary_errors", []), width="stretch")
    st.subheader("Erreurs catégorielles")
    st.dataframe(result.get("errors", []), width="stretch")
elif page == "Reports":
    from dermascan.evaluation import aggregate_export

    aggregate = aggregate_export(result)
    st.download_button(
        "Exporter les agrégats JSON",
        json.dumps(aggregate, indent=2, ensure_ascii=False),
        "performance_public.json",
        "application/json",
    )
    for name in ["evaluation.md", "evaluation.html"]:
        target = path.parent / name
        if target.is_file():
            st.download_button(f"Télécharger {name}", target.read_bytes(), name)
    st.caption(
        "PDF non généré automatiquement. Les figures HTML sont autonomes et disponibles dans le dossier du rapport."
    )
with st.expander("Limites et provenance"):
    for limitation in (
        result.get("limitations", [])
        if result
        else audit.get("limitations", [])
        if audit
        else ["Aucune performance clinique validée."]
    ):
        st.write("• " + limitation)
