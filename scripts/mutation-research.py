"""Bounded fault injection in isolated source copies; never mutate the checkout or datasets."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
proof = root / "reports/verification"
work = root / ".runtime/mutation-campaign"
work.mkdir(parents=True, exist_ok=True)
cases = [
    (
        "reference_cache_generation",
        "scientific_references.py",
        "if self.cached and self.cached.token == token:",
        "if self.cached:",
        "tests/p2/test_research_references.py::test_candidate_changes_invalidate_authorized_rows_and_stale_clients",
    ),
    (
        "partition_integrity",
        "scientific_references.py",
        "if sha256(safe_path(split, name)) != digest:",
        "if False:",
        "tests/p2/test_research_references.py::test_corruption_after_cache_population_fails_closed_even_if_mtime_restored[partition]",
    ),
    (
        "namespace_boundary",
        "scientific_references.py",
        'if (self.namespace == "real" and synthetic_rows) or (',
        "if False or (",
        "tests/p2/test_research_references.py::test_generated_cohort_cannot_be_promoted_by_renaming_its_namespace",
    ),
    (
        "current_reference_header",
        "research_api.py",
        "if expected_reference and expected_reference != token:",
        "if False:",
        "tests/p2/test_research_references.py::test_candidate_changes_invalidate_authorized_rows_and_stale_clients",
    ),
    (
        "post_response_integrity",
        "research_api.py",
        "if current and (",
        "if False and (",
        "tests/p2/test_research_references.py::test_corruption_during_response_discards_previously_authorized_rows",
    ),
    (
        "registered_preprocessing",
        "official_results.py",
        'if binding["model_info"] != info:',
        "if False:",
        "tests/p2/test_official_results.py::test_rehashed_but_incompatible_preprocessing_is_rejected",
    ),
    (
        "metric_reproduction",
        "official_results.py",
        "if actual != expected:",
        "if False:",
        "tests/p2/test_official_results.py::test_rehashed_fabricated_metric_is_rejected_by_engine_reproduction",
    ),
    (
        "probability_normalization",
        "statistical_inputs.py",
        "return p / p.sum(axis=1, keepdims=True)",
        "return p",
        "tests/p2/test_final_protocol.py::test_reported_three_class_roundoff_is_valid_through_full_pipeline",
    ),
]
results = []
for name, filename, original, replacement, test in cases:
    with tempfile.TemporaryDirectory(prefix=name + "-", dir=work) as directory:
        target = Path(directory).resolve()
        if not target.is_relative_to(work.resolve()):
            raise ValueError("Unsafe mutation workspace")
        source = target / "src/dermascan"
        shutil.copytree(
            root / "src/dermascan", source, ignore=shutil.ignore_patterns("__pycache__")
        )
        path = source / filename
        text = path.read_text(encoding="utf-8")
        if text.count(original) != 1:
            results.append(
                {"name": name, "status": "incompetent", "reason": "mutation target not unique"}
            )
            continue
        path.write_text(text.replace(original, replacement), encoding="utf-8")
        environment = {**os.environ, "PYTHONPATH": str(target / "src"), "OTEL_SDK_DISABLED": "true"}
        start = time.perf_counter()
        check = subprocess.run(
            [sys.executable, "-c", "import dermascan; print(dermascan.__file__)"],
            cwd=root,
            env=environment,
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
        if str(target) not in check.stdout.replace("/", os.sep):
            raise ValueError("Mutated source was not imported")
        try:
            run = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    test,
                    "-q",
                    "--basetemp=" + str(target / "pytest"),
                ],
                cwd=root,
                env=environment,
                capture_output=True,
                text=True,
                timeout=120,
            )
            status = (
                "killed"
                if run.returncode == 1 and "1 failed" in run.stdout
                else "survived"
                if run.returncode == 0
                else "incompetent"
            )
            log = run.stdout + run.stderr
        except subprocess.TimeoutExpired:
            status, log = "timeout", "Bounded 120 second execution exceeded"
        results.append(
            {
                "name": name,
                "status": status,
                "test": test,
                "wall_seconds": time.perf_counter() - start,
            }
        )
        (proof / ("advanced-mutation-" + name + ".log")).write_text(log, encoding="utf-8")
        (proof / "advanced-python-mutations.json").write_text(
            json.dumps(
                {
                    "scope": "Eight declared faults, synthetic isolated regression tests only; not a whole-project mutation score",
                    "results": results,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        print(name, status, flush=True)
