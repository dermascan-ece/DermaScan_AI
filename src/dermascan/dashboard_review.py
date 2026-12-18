"""Local-only Streamlit review, persisted by protocol and independently declared reviewer."""

import json
from datetime import datetime
from pathlib import Path

import polars as pl
from PIL import Image, ImageOps

from dermascan.compat import UTC
from dermascan.io import fingerprint, safe_path, sha256
from dermascan.review_store import DECISIONS, ReviewStore


def authorized_image(column, row: dict, root: Path, width: int = 320) -> None:
    if not row.get("license") or row.get("usage_status") != "reviewed":
        column.info("Visualisation bloquée : provenance ou autorisation à vérifier.")
        return
    try:
        path = safe_path(root, row["image_path"])
        if row.get("image_hash") and sha256(path) != row["image_hash"]:
            raise ValueError("empreinte de l’image modifiée")
        with Image.open(path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.getexif().clear()
            image.info.clear()
            column.image(image, caption=row["image_id"], width=width)
    except (OSError, ValueError) as error:
        column.error(f"Image indisponible ou modifiée : {error}")


def review_panel(queue_path: Path, catalogue: Path, image_root: Path, ledger: Path) -> None:
    import streamlit as st

    st.markdown("### Revue croisée des similarités")
    if not queue_path.is_file():
        st.info(
            "Priorisation non disponible. Générer la file de revue avant de saisir des décisions."
        )
        return
    pairs = json.loads(queue_path.read_text(encoding="utf-8"))
    # The ledger identifies an unordered pair by its image IDs, including for
    # queues carrying older display identifiers. Filters must use the same key.
    pairs = [
        {**pair, "pair_id": fingerprint(sorted([pair["left"], pair["right"]]))} for pair in pairs
    ]
    protocol = "similarity-v1:" + sha256(queue_path) + ":" + sha256(catalogue)
    store = ReviewStore(ledger, protocol)
    consensus = store.consensus(pairs)
    statuses = {r["pair_id"]: r for r in consensus}
    st.caption(
        "Groupes de navigation, sans identité clinique confirmée. Score ordinal non calibré. Les cas de faible priorité ne sont pas déclarés indépendants."
    )
    st.metric(
        "Paires avec accord de deux réviseurs", sum(r["status"] == "agreed" for r in consensus)
    )
    st.progress(
        sum(r["status"] == "agreed" for r in consensus) / len(pairs) if pairs else 0,
        text=f"{sum(r['status'] == 'conflict' for r in consensus)} désaccords · {len(store.records())} décisions historisées",
    )
    profiles_path = Path("data/reviews/local_profiles.json")
    profiles = {}
    if profiles_path.is_file():
        try:
            profiles = json.loads(profiles_path.read_text(encoding="utf-8"))
            if not isinstance(profiles, dict) or not all(
                isinstance(k, str) and isinstance(v, str) and v.strip() for k, v in profiles.items()
            ):
                raise ValueError("profils invalides")
        except (ValueError, OSError):
            profiles = {}
            st.warning("Profils locaux illisibles : utiliser la saisie libre du nom.")
    profile = st.selectbox(
        "Identification locale du réviseur",
        ["Saisie libre"] + sorted(profiles),
        key="review_local_profile",
    )
    if profile != "Saisie libre" and profile != st.session_state.get("review_last_profile"):
        st.session_state["reviewer_name"] = profiles[profile]
    st.session_state["review_last_profile"] = profile
    reviewer = st.text_input("Nom du réviseur", key="reviewer_name")
    st.caption(
        "Profil local déclaratif : chaque personne sélectionne son identité. Ce choix n'authentifie pas une personne et ne vaut pas approbation du test."
    )
    levels = st.multiselect(
        "Niveaux de priorité",
        ["A", "B", "C", "D"],
        default=["A", "B", "C", "D"],
        key="review_levels",
    )
    bundles = sorted({p["review_bundle"] for p in pairs})
    bundle = st.selectbox("Groupe de revue", ["Tous"] + bundles, key="review_bundle")
    status = st.selectbox(
        "État des décisions", ["Tous", "pending", "conflict", "agreed"], key="review_status"
    )
    sample_only = st.checkbox("Échantillon de calibration humaine uniquement", key="review_sample")
    own_pending = st.checkbox("Paires que je n’ai pas encore examinées", key="review_own_pending")
    reviewer_name = st.session_state.get("reviewer_name", "").strip().casefold()
    own_ids = {r["pair_id"] for r in store.records() if r["reviewer"].casefold() == reviewer_name}
    sample_file = queue_path.parent / "human_calibration_sample.json"
    sample_ids = (
        {p["pair_id"] for p in json.loads(sample_file.read_text())}
        if sample_file.exists()
        else set()
    )
    selected = [
        p
        for p in pairs
        if p["level"] in levels
        and (bundle == "Tous" or p["review_bundle"] == bundle)
        and (status == "Tous" or statuses[p["pair_id"]]["status"] == status)
        and (not sample_only or p["pair_id"] in sample_ids)
        and (not own_pending or p["pair_id"] not in own_ids)
    ]
    st.caption(
        f"{len(selected)} paires filtrées; conservation et reprise automatiques des décisions enregistrées."
    )

    # Export remains available after completion or when a filter has no matches.
    def download_reviews():
        export = {
            "protocol_version": protocol,
            "records": store.records(),
            "consensus": store.consensus(pairs),
        }
        st.download_button(
            "Exporter les décisions et accords JSON",
            json.dumps(export, indent=2, ensure_ascii=False),
            file_name="p2_review_decisions.json",
            mime="application/json",
        )

    if not selected:
        st.info("Aucune paire dans ce filtre.")
        download_reviews()
        return
    max_page = max(1, (len(selected) + 49) // 50)
    if "review_page" in st.session_state and not 1 <= st.session_state["review_page"] <= max_page:
        st.session_state["review_page"] = 1
    page = st.number_input(
        "Page de 50 paires",
        min_value=1,
        max_value=max_page,
        value=1,
        key="review_page",
    )
    chunk = selected[(int(page) - 1) * 50 : int(page) * 50]
    choice = st.selectbox(
        "Paire à examiner",
        [p["pair_id"] for p in chunk],
        format_func=lambda identifier: next(
            f"{p['queue_position']} · {p['left']} / {p['right']}"
            for p in chunk
            if p["pair_id"] == identifier
        ),
        key="review_pair",
    )
    pair = next(p for p in chunk if p["pair_id"] == choice)
    frame = pl.read_parquet(catalogue)
    metadata = {
        r["image_id"]: r
        for r in frame.filter(pl.col("image_id").is_in([pair["left"], pair["right"]])).to_dicts()
    }
    current_assignments = {}
    for part in ["train", "validation", "test"]:
        current = Path("data/splits/v0.4.0/allhash_guard_unique") / f"{part}.parquet"
        if current.is_file():
            current_assignments.update(
                dict.fromkeys(pl.read_parquet(current)["image_id"].to_list(), part)
            )
    for column, side in zip(st.columns(2), ["left", "right"], strict=True):
        row = metadata[pair[side]]
        authorized_image(column, row, image_root)
        column.json(
            {
                "partition_candidat_actuel": current_assignments.get(
                    row["image_id"], row.get("split")
                ),
                **{
                    k: row.get(k)
                    for k in [
                        "dataset",
                        "original_label",
                        "patient_id",
                        "lesion_id",
                        "image_width",
                        "image_height",
                        "usage_status",
                    ]
                },
            }
        )
    st.caption(
        "Les partitions du candidat actuel sont dans les métadonnées ci-dessus. Les champs left_split/right_split historiques des signaux se rapportent à leur candidat d'origine."
    )
    st.json(
        {
            k: pair.get(k)
            for k in [
                "level",
                "reason",
                "left_split",
                "right_split",
                "dhash_distance",
                "phash_distance",
                "whash_distance",
                "best_ssim",
                "best_transform_hypothesis",
                "orb_inliers",
                "orb_inlier_fraction",
                "orb_spatial_coverage",
                "queue_score",
            ]
        }
    )
    st.dataframe([r for r in store.records() if r["pair_id"] == choice], hide_index=True)
    with st.form("human_review_form"):
        decision = st.selectbox("Décision proposée", DECISIONS, index=4, key="review_decision")
        reason = st.text_area("Justification", key="review_reason")
        confidence = st.slider("Confiance déclarée", 0.0, 1.0, 0.5, 0.05, key="review_confidence")
        batch = st.multiselect(
            "Autres paires de cette page déjà examinées à inclure explicitement",
            [p["pair_id"] for p in chunk if p["pair_id"] != choice],
            key="review_batch",
        )
        submitted = st.form_submit_button("Enregistrer la revue déclarée")
    if submitted:
        try:
            for candidate in chunk:
                if candidate["pair_id"] in [choice, *batch]:
                    store.append(
                        candidate,
                        reviewer,
                        decision,
                        reason,
                        confidence,
                        datetime.now(UTC).isoformat(),
                    )
            st.success(
                "Revue enregistrée. Un accord entre deux noms distincts est requis; aucune approbation du test automatique."
            )
        except ValueError as error:
            st.error(str(error))
    download_reviews()
    st.caption(
        "Noms déclaratifs, pas une authentification des personnes. Les corrections restent historisées. Le protocole est lié au hash de cette file; une nouvelle version ne réutilise pas silencieusement les décisions."
    )
