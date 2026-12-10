"""Standalone figures from aggregate/technical evidence, with no medical thumbnails."""

import json
import os
from pathlib import Path
from typing import cast

import polars as pl


def closure_figures(reports: Path, comparison: Path, output: Path) -> list[str]:
    output.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str((output / ".matplotlib-cache").resolve()))
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    graph = json.loads((reports / "graph/graph_summary.json").read_text(encoding="utf-8"))[
        "largest_component"
    ]
    degree = graph["degree_distribution"]
    figure, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].bar([int(x) for x in degree], list(degree.values()), color="#236c8e")
    axes[0].set(
        yscale="log",
        xlabel="Degré (étoiles d’identité incluses)",
        ylabel="Photographies (log)",
        title=f"Composante provisoire : {graph['nodes']} photos",
    )
    axes[1].bar(
        ["Graphe conservé", "Sans tous les ponts\n(hypothèse seulement)"],
        [
            graph["nodes"],
            graph["largest_component_images_if_all_visual_bridge_bundles_were_removed"],
        ],
        color=["#236c8e", "#a96a2b"],
    )
    axes[1].set(ylabel="Photos dans la plus grande composante", title="Un noyau dense persiste")
    figure.tight_layout()
    names = []
    for extension in ["png", "svg", "pdf"]:
        path = output / f"graph_chaining.{extension}"
        figure.savefig(path, bbox_inches="tight")
        names.append(path.name)
    plt.close(figure)
    studies = json.loads(comparison.read_text(encoding="utf-8"))["studies"]
    figure, ax = plt.subplots(figsize=(7, 4))
    keys = ["A_conservative_existing", "C_exclude_unresolved_from_evaluation"]
    bottom = [0, 0]
    for part, color in zip(
        ["train", "validation", "test"], ["#236c8e", "#c5852e", "#6268a4"], strict=True
    ):
        values = [studies[k]["counts"][part]["images"] for k in keys]
        ax.bar(
            [
                "A : population conservée",
                f"C : {studies[keys[1]]['excluded_images']} cas exclus de l’évaluation",
            ],
            values,
            bottom=bottom,
            label=part,
            color=color,
        )
        bottom = [a + b for a, b in zip(bottom, values, strict=True)]
    ax.set(
        title="B non généré : aucune revue humaine réelle"
        if not studies["B_after_actual_review"]["generated"]
        else "B disponible dans le rapport comparatif",
        ylabel="Photographies candidates",
    )
    ax.legend()
    figure.tight_layout()
    for extension in ["png", "svg", "pdf"]:
        path = output / f"split_closure.{extension}"
        figure.savefig(path, bbox_inches="tight")
        names.append(path.name)
    plt.close(figure)
    return names


def figures(reports: Path, splits: Path, output: Path) -> list[str]:
    output.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str((output / ".matplotlib-cache").resolve()))
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130}
    )
    saved = []

    def save(figure, name):
        figure.tight_layout()
        for extension in ["svg", "png", "pdf"]:
            path = output / f"{name}.{extension}"
            figure.savefig(path, bbox_inches="tight")
            saved.append(path.name)
        plt.close(figure)

    queue = pl.read_parquet(reports / "review/queue.parquet")
    figure, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    for ax, key, title in zip(
        axes,
        ["phash_distance", "whash_distance", "best_ssim"],
        ["Distance pHash", "Distance wHash", "SSIM maximale (transformations)"],
        strict=True,
    ):
        ax.hist(queue[key].to_numpy(), bins=25, color="#256e91")
        ax.set_title(title)
        ax.set_ylabel("Paires candidates")
    figure.suptitle("7 030 candidats dHash : signaux de triage, sans identité confirmée", y=1.05)
    save(figure, "similarity_signals")
    figure, ax = plt.subplots(figsize=(7, 4.2))
    scatter = ax.hexbin(
        queue["phash_distance"], queue["best_ssim"], gridsize=30, mincnt=1, cmap="viridis"
    )
    figure.colorbar(scatter, ax=ax, label="Paires")
    ax.set(
        xlabel="Distance pHash",
        ylabel="SSIM maximale",
        title="Ressemblance technique ≠ même lésion",
    )
    save(figure, "similarity_density")
    comparison = json.loads((splits / "split_comparison.json").read_text())["studies"]
    names = list(comparison)
    x = list(range(len(names)))
    bottom = [0] * len(names)
    figure, ax = plt.subplots(figsize=(9, 4.5))
    for part, color in [("train", "#1e728e"), ("validation", "#d28a2e"), ("test", "#5762a8")]:
        values = [comparison[name]["counts"][part]["images"] for name in names]
        ax.bar(x, values, bottom=bottom, label=part, color=color)
        bottom = [a + b for a, b in zip(bottom, values, strict=True)]
    ax.set_xticks(x, ["pHash / tous IDs", "Tous hash / tous IDs", "Tous hash / SHA uniques"])
    ax.set(ylabel="Photographies", title="Comparaison sans métrique de modèle")
    ax.legend()
    save(figure, "candidate_sizes")
    masks = pl.read_parquet(reports / "masks/mask_morphology.parquet")
    figure, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].hist(masks["foreground_fraction"].to_numpy(), bins=40, color="#277c70")
    axes[0].set(xlabel="Fraction de pixels annotés", ylabel="Masques", title="Surface annotée")
    axes[1].hist(
        masks["connected_components"].to_numpy(),
        bins=range(1, cast(int, masks["connected_components"].max()) + 2),
        color="#ad7335",
    )
    axes[1].set(
        xlabel="Composantes connexes",
        ylabel="Masques",
        title="Signaux à revoir, sans exclusion automatique",
    )
    save(figure, "mask_morphology")
    frame = pl.read_parquet(splits / "allhash_guard_unique/train.parquet")
    counts = frame["original_label"].value_counts().sort("original_label")
    figure, ax = plt.subplots(figsize=(7, 4))
    ax.bar(counts["original_label"], counts["count"], color="#276f91")
    ax.set(
        xlabel="Codes source",
        ylabel="Photographies train",
        title="Déséquilibre des classes : train uniquement",
    )
    save(figure, "train_classes")
    return saved
