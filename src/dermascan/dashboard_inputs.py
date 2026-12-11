"""Validate local display artifacts before any view indexes their nested fields.

These are UI contracts, not scientific approval or a substitute for release seals.
"""

import math
from typing import Any


def finite_json(value: Any) -> None:
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Un nombre JSON est non fini (NaN/Inf)")
    if isinstance(value, dict):
        for item in value.values():
            finite_json(item)
    elif isinstance(value, list):
        for item in value:
            finite_json(item)


def obj(value: Any, keys: set[str], context: str) -> dict[str, Any]:
    if not isinstance(value, dict) or not keys.issubset(value):
        raise ValueError(f"{context} incomplet ou de structure invalide")
    return value


def nonnegative_integer(value: Any) -> bool:
    return type(value) is int and value >= 0


def probability(value: Any) -> bool:
    return type(value) in {int, float} and math.isfinite(value) and 0 <= value <= 1


def metrics_view(value: Any) -> dict[str, Any]:
    value = obj(
        value,
        {
            "schema_version",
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
            "confidence_intervals",
        },
        "Export metrics.json",
    )
    finite_json(value)
    provenance = obj(value.get("provenance", {}), set(), "Provenance")
    if provenance.get("external_cohort"):
        obj(provenance["external_cohort"], set(), "Provenance de cohorte externe")
    if value["schema_version"] != "1.0" or type(value["synthetic"]) is not bool:
        raise ValueError("Version d’export ou indicateur synthetic invalide")
    if not all(
        isinstance(value[k], str) and value[k].strip()
        for k in ["model_version", "dataset_version", "endpoint"]
    ):
        raise ValueError("Versions et endpoint doivent être renseignés")
    for key in ["metrics", "accepted_metrics", "confidence_intervals", "absolute_subgroup_gaps"]:
        obj(value[key], set(), key)
    if not nonnegative_integer(value["metrics"].get("n")):
        raise ValueError("Effectif d’évaluation invalide")
    if not all(probability(value[k]) for k in ["rejection_rate", "coverage"]) or not math.isclose(
        value["rejection_rate"] + value["coverage"], 1, abs_tol=1e-8
    ):
        raise ValueError("Couverture et taux de rejet incohérents")
    if not isinstance(value["limitations"], list) or not all(
        isinstance(x, str) for x in value["limitations"]
    ):
        raise ValueError("Les limites doivent être une liste de textes")
    obj(value["subgroup_metrics"], {"skin_tone", "dataset", "image_type"}, "Sous-groupes")
    for item in value["subgroup_metrics"].values():
        obj(item, set(), "Sous-groupe")
    multi = obj(
        value["multiclass"],
        {"class_order", "confusion_matrix", "per_class"},
        "Métriques multiclasses",
    )
    classes, matrix = multi["class_order"], multi["confusion_matrix"]
    if (
        not isinstance(classes, list)
        or len(classes) < 2
        or not all(isinstance(c, str) and c.strip() for c in classes)
        or len(set(classes)) != len(classes)
    ):
        raise ValueError("Ordre des classes invalide")
    obj(multi["per_class"], set(classes), "Résultats par classe")
    if (
        not isinstance(matrix, list)
        or len(matrix) != len(classes)
        or any(
            not isinstance(row, list)
            or len(row) != len(classes)
            or not all(nonnegative_integer(x) for x in row)
            for row in matrix
        )
    ):
        raise ValueError("Dimensions ou effectifs de la matrice de confusion invalides")
    if sum(sum(row) for row in matrix) != value["metrics"]["n"]:
        raise ValueError("Matrice de confusion incompatible avec l’effectif")
    calibration = obj(value["calibration"], {"after"}, "Calibration")
    after = obj(calibration["after"], {"reliability"}, "Calibration après ajustement")
    if not isinstance(after["reliability"], list):
        raise ValueError("Diagramme de fiabilité invalide")
    for item in after["reliability"]:
        obj(item, {"n", "accuracy", "confidence"}, "Bin de calibration")
        if not nonnegative_integer(item["n"]) or (
            item["n"] > 0 and not all(probability(item[k]) for k in ["accuracy", "confidence"])
        ):
            raise ValueError("Bin de calibration invalide")
    for name in ["risk_coverage", "binary_risk_coverage"]:
        if name == "binary_risk_coverage" and value.get(name) is None:
            continue
        if not isinstance(value[name], list):
            raise ValueError("Courbe risque-couverture invalide")
        for point in value[name]:
            obj(point, {"coverage", "risk"}, "Point de courbe")
            if not all(probability(point[k]) for k in ["coverage", "risk"]):
                raise ValueError("Risque ou couverture hors domaine")
    if value.get("binary_risk_coverage") is not None:
        obj(value.get("selective"), set(), "Résultats du rejet")
    for name in ["errors", "binary_errors"]:
        if name in value and (
            not isinstance(value[name], list)
            or not all(isinstance(row, dict) for row in value[name])
        ):
            raise ValueError("Liste d’erreurs invalide")
    curves = obj(value.get("curves", {}), set(), "Courbes")
    if curves.get("roc") and not curves.get("precision_recall"):
        raise ValueError("La courbe précision-rappel associée à la ROC est absente")
    for name, keys in [("roc", ["fpr", "tpr"]), ("precision_recall", ["precision", "recall"])]:
        if curves.get(name):
            item = obj(curves[name], set(keys), name)
            if not all(
                isinstance(item[k], list) and all(probability(x) for x in item[k]) for k in keys
            ) or len(item[keys[0]]) != len(item[keys[1]]):
                raise ValueError("Coordonnées de courbe invalides")
    return value


def audit_view(value: Any) -> dict[str, Any]:
    value = obj(
        value,
        {
            "total_images",
            "readable_images",
            "exact_duplicate_groups",
            "near_duplicate_candidates",
            "annotation_conflicts",
            "errors",
            "distributions",
            "status",
            "missing_metadata",
        },
        "Rapport d’audit",
    )
    finite_json(value)
    if (
        not all(
            nonnegative_integer(value[k])
            for k in ["total_images", "readable_images", "near_duplicate_candidates"]
        )
        or value["readable_images"] > value["total_images"]
    ):
        raise ValueError("Effectifs d’audit invalides")
    for key in ["exact_duplicate_groups", "annotation_conflicts", "errors"]:
        if not isinstance(value[key], list):
            raise ValueError("Listes d’audit invalides")
    obj(value["distributions"], {"original_label"}, "Distributions")
    obj(value["distributions"]["original_label"], set(), "Effectifs par catégorie")
    obj(value["missing_metadata"], set(), "Métadonnées manquantes")
    if "limitations" in value and (
        not isinstance(value["limitations"], list)
        or not all(isinstance(item, str) for item in value["limitations"])
    ):
        raise ValueError("Les limites de l’audit doivent être une liste de textes")
    if "synthetic" in value and type(value["synthetic"]) is not bool:
        raise ValueError("L’indicateur synthetic de l’audit doit être booléen")
    return value


def split_view(value: Any) -> dict[str, Any]:
    value = obj(
        value, {"counts", "request", "files", "warnings", "frozen"}, "Manifeste de découpage"
    )
    if type(value["frozen"]) is not bool or not isinstance(value["warnings"], list):
        raise ValueError("Statut du découpage invalide")
    obj(value["request"], set(), "Paramètres du découpage")
    obj(value["files"], set(), "Fichiers du découpage")
    counts = obj(
        value["counts"], {"train", "validation", "test", "external"}, "Effectifs du découpage"
    )
    for item in counts.values():
        obj(item, {"images", "groups", "classes"}, "Partition")
        if not all(nonnegative_integer(item[k]) for k in ["images", "groups"]):
            raise ValueError("Effectif de partition invalide")
        obj(item["classes"], set(), "Catégories de partition")
    return value


def summary_view(value: Any) -> dict[str, Any]:
    value = obj(
        value,
        {"version", "unique_readable_sha256", "quarantined_photographs", "datasets"},
        "Résumé des données",
    )
    datasets = obj(value["datasets"], set(), "Datasets")
    for item in datasets.values():
        obj(item, {"photographs", "unique_sha256", "license", "usage_status"}, "Résumé de dataset")
        if not isinstance(item["license"], list) or not all(
            isinstance(x, str) for x in item["license"]
        ):
            raise ValueError("Liste de licences invalide")
    return value
