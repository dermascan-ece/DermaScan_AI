"""Standalone figures from aggregate/technical evidence, with no medical thumbnails."""

import json
import os
from pathlib import Path
from typing import cast

import polars as pl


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
