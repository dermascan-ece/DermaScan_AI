"""Explicit local operator action: register existing evidence, never create approvals."""

import argparse
from pathlib import Path

from dermascan.io import write_json
from dermascan.research_api import BOUND_ARTIFACTS
from dermascan.scientific_references import REGISTRY, ReferenceRegistry, activate, file_ref

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("root", type=Path)
args = parser.parse_args()
root = args.root.resolve()
registry = ReferenceRegistry.model_validate_json((root / REGISTRY).read_bytes())
artifacts = dict(registry.artifacts)
for name, key in BOUND_ARTIFACTS.items():
    if (root / name).is_file():
        artifacts[key] = file_ref(root, root / name)
updated = registry.model_copy(update={"artifacts": artifacts})
result = activate(root, updated)
write_json(
    root / "reports/final-audit/history-binding.json",
    {
        "reference": result,
        "artifacts": {key: value.model_dump() for key, value in artifacts.items()},
        "approval_created": False,
        "historical_files_changed": False,
    },
)
print(result)
