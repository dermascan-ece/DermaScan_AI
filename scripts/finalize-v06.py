"""Reuse verified medical metadata; create a new candidate handoff, never a freeze."""

import json
from pathlib import Path

from dermascan.data_package import build_package, verify_package
from dermascan.io import sha256, write_json
from dermascan.verification import verify_local

candidate = Path("data/splits/v0.4.0/allhash_guard_unique")
package = Path("data/packages/P3-v0.6.0-candidate")
if not package.exists():
    build_package(candidate, package)
manifest = verify_package(package)
if manifest["training_allowed"]:
    raise ValueError("This script must not turn a candidate into an approved protocol")
verify_local(
    Path("data/unified/v0.5.0/unified_catalogue.parquet"),
    Path("."),
    candidate,
    package,
    Path("reports/v0.6.0/integrity-fast.json"),
)
sources = [
    "reports/v0.5.0/graph/graph_summary.json",
    "reports/v0.5.0/cross_dataset_review/summary.json",
    "reports/v0.5.0/masks/mask_audit_summary.json",
    "data/splits/v0.5.0/split_comparison.json",
]
write_json(
    Path("reports/v0.6.0/reused_evidence.json"),
    {
        "recomputed_medical_results": False,
        "source_files": {name: sha256(Path(name)) for name in sources},
        "candidate_manifest_sha256": sha256(candidate / "split_manifest.json"),
        "package_manifest_sha256": sha256(package / "package_manifest.json"),
        "human_reviews": 0,
        "approvals": 0,
        "test_frozen": False,
    },
)
print(
    json.dumps({"package": str(package), "training_allowed": False, "new_medical_image_copies": 0})
)
