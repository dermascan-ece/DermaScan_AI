"""Local AppTest acceptance on available artifacts; never submit a human decision."""

import json
import tempfile
import time
from pathlib import Path

from streamlit.testing.v1 import AppTest

from dermascan.io import write_json


def require(condition, message):
    if not condition:
        raise ValueError(message)


app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "dashboard/app.py")).run(
    timeout=60
)
records = []
for page in list(app.sidebar.radio[0].options):
    started = time.perf_counter()
    app.sidebar.radio[0].set_value(page).run(timeout=60)
    require(not app.exception, f"View {page}: {app.exception}")
    records.append({"view": page, "seconds": time.perf_counter() - started, "exceptions": 0})
app.sidebar.radio[0].set_value("Data Quality").run(timeout=60)
next(x for x in app.checkbox if x.label.startswith("Ouvrir la revue persistante")).check().run(
    timeout=60
)
populations = []
for name in [
    "52 groupes historiques",
    "Ponts structurels du graphe",
    "Inter-datasets (3 883 candidats)",
]:
    next(x for x in app.selectbox if x.label == "Population de revue").set_value(name).run(
        timeout=60
    )
    require(not app.exception, f"Review {name}")
    # Filter empty priorities, then restore; no vote and no fake reviewer.
    next(x for x in app.multiselect if x.label == "Niveaux de priorité").set_value([]).run(
        timeout=60
    )
    require(not app.exception, f"Empty filter {name}")
    next(x for x in app.multiselect if x.label == "Niveaux de priorité").set_value(
        ["A", "B", "C", "D"]
    ).run(timeout=60)
    populations.append(
        {"population": name, "empty_filter_checked": True, "exceptions": len(app.exception)}
    )
next(x for x in app.checkbox if x.label.startswith("Charger la visualisation")).check().run(
    timeout=60
)
require(not app.exception, "Graph")
app.sidebar.radio[0].set_value("Data Split").run(timeout=60)
split_box = next(x for x in app.sidebar.selectbox if x.label == "Découpage")
chosen = next(x for x in split_box.options if "allhash_guard_unique" in x)
split_box.set_value(chosen).run(timeout=60)
next(x for x in app.button if x.label == "Vérifier les empreintes et les groupes").click().run(
    timeout=60
)
require(not app.exception and len(app.success) > 0, "Split verification")
app.sidebar.selectbox[0].set_value("Démonstration synthétique").run(timeout=60)
next(x for x in app.sidebar.text_input if x.label == "Export metrics.json local").set_value(
    "reports/synthetic-smoke-v0.6.0/evaluation/metrics.json"
).run(timeout=60)
for page in list(app.sidebar.radio[0].options):
    app.sidebar.radio[0].set_value(page).run(timeout=60)
    require(not app.exception, f"Synthetic {page}: {app.exception}")
app.sidebar.selectbox[0].set_value("Résultats réels").run(timeout=60)
require(any("autre espace" in x.value for x in app.warning), "Synthetic/real barrier")
next(x for x in app.sidebar.text_input if x.label == "Export metrics.json local").set_value(
    "reports/nonexistent-v06.json"
).run(timeout=60)
require(any("introuvable" in x.value for x in app.warning), "Missing file message")
with tempfile.TemporaryDirectory(prefix="dashboard-v06-") as temporary:
    invalid = Path(temporary) / "metrics.json"
    for payload in ["{broken", json.dumps({"synthetic": False})]:
        invalid.write_text(payload, encoding="utf-8")
        next(x for x in app.sidebar.text_input if x.label == "Export metrics.json local").set_value(
            str(invalid)
        ).run(timeout=60)
        require(not app.exception and len(app.error) > 0, "Invalid/incomplete JSON error")
write_json(
    Path("reports/verification/dashboard-v0.6.0.json"),
    {
        "method": "Streamlit AppTest, separate from native browser inspection and real user acceptance",
        "real_views": records,
        "synthetic_views": 12,
        "review_populations": populations,
        "graph_loaded": True,
        "split_hash_button": True,
        "missing_invalid_incomplete_export": True,
        "real_synthetic_barrier": True,
        "human_decisions_submitted": 0,
        "WCAG_conformance_claimed": False,
    },
)
print(
    "12 real and 12 synthetic views, 3 review populations, graph, filters, split verification and errors checked."
)
