"""Package committed code and allowlisted public proofs; never include datasets/runtime state."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROOFS = [
    "nextgen-baseline.xml",
    "nextgen-baseline-exit.txt",
    "nextgen-final.xml",
    "nextgen-coverage.json",
    "nextgen-code-map-final.json",
    "nextgen-ruff.txt",
    "nextgen-mypy-final.txt",
    "nextgen-typescript.txt",
    "nextgen-vitest-final.log",
    "nextgen-playwright.json",
    "nextgen-e2e-final-exit.txt",
    "nextgen-desktop-install-final2.log",
    "nextgen-desktop-install-final2-exit.txt",
    "nextgen-desktop-tests-final.log",
    "nextgen-desktop-tests-final-exit.txt",
    "nextgen-npm-ci-final.log",
    "nextgen-npm-ci-final-exit.txt",
    "nextgen-npm-audit.json",
    "nextgen-pip-audit.json",
    "nextgen-bandit.json",
    "nextgen-load-before.json",
    "nextgen-load-after.json",
    "nextgen-wasm-benchmark.json",
    "nextgen-stability.json",
    "nextgen-stability-summary.json",
    "nextgen-lighthouse.json",
    "nextgen-lighthouse-after.json",
    "nextgen-lighthouse-final.json",
    "nextgen-lighthouse-desktop.json",
    "nextgen-manual-receipt.json",
    "nextgen-data-validation-public.json",
    "nextgen-data-fast.json",
    "nextgen-launchers-receipt.json",
    "nextgen-openapi.json",
    "nextgen-dependency-licenses.json",
    "nextgen-safety-receipt.json",
    "nextgen-classic-acceptance.json",
    "nextgen-rust-tests.txt",
    "nextgen-rust-clippy.log",
    "nextgen-lighthouse-pre-render.json",
    "nextgen-patch-verification.json",
    "nextgen-frontend-map.json",
    "nextgen-benchmark-guard.json",
]

# Explicit public evidence only; never collect runtime directories or review/data records.
PROOFS += [
    "advanced-" + name
    for name in [
        "baseline-python.xml",
        "baseline-python-exit.txt",
        "baseline-coverage.json",
        "baseline-vitest.log",
        "baseline-playwright.json",
        "python.log",
        "python.xml",
        "coverage.json",
        "latest-reference-tests.log",
        "vitest.log",
        "typescript.log",
        "build.log",
        "ruff.txt",
        "mypy.log",
        "python-mutations.json",
        "stryker.json",
        "stryker.log",
        "api-before.json",
        "api-after.json",
        "api-profile-before.json",
        "api-profile-after.json",
        "api-comparison.json",
        "api-fair-protocol.json",
        "api-fair.log",
        "api-fair-exit.txt",
        "data-coherence.json",
        "reference-activation.json",
        "gpu.json",
        "gpu-raw-isolated.json",
        "background-headed.json",
        "background-native.json",
        "background-native-exit.txt",
        "background-native.log",
        "wasm-bulk.json",
        "rust-tests.log",
        "rust-clippy.log",
        "semgrep.json",
        "semgrep.log",
        "gitleaks-history.json",
        "gitleaks-history.log",
        "gitleaks-working.json",
        "gitleaks-working.log",
        "cargo-audit.json",
        "zap.json",
        "lighthouse.json",
        "browser-smoke.json",
        "manual-receipt.json",
        "presentation.json",
        "browser-stability.json",
        "python-stability.json",
        "stability-summary.json",
        "launcher-receipt.json",
        "validation-summary.json",
        "tested-source.json",
        "patch-verification.json",
        "desktop-install-initial-failed.log",
        "desktop-tests-interrupted.log",
        "desktop-launch.log",
        "desktop-classic.log",
        "desktop-verify.log",
        "desktop-benchmark.log",
        "desktop-security.log",
        "launchers-driver.log",
        "launchers-stderr-warning.log",
    ]
]


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def write_zip(path: Path, items: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, value in sorted(items.items()):
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError("Unsafe archive path")
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 13, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, value)
    with zipfile.ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Archive integrity failure")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--build", type=Path, default=ROOT / "apps/research-dashboard/out")
    parser.add_argument("--verification", type=Path, default=ROOT / "reports/verification")
    parser.add_argument("--base", default="258f13683b1c05490be2b46d8eb7a0437e0195ea")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for name in ["nextgen-desktop-install-final2-exit.txt", "nextgen-desktop-tests-final-exit.txt"]:
        if (args.verification / name).read_text(encoding="utf-8-sig").strip() != "0":
            raise ValueError("Desktop acceptance is not successful")
    browser_report = json.loads(
        (args.verification / "nextgen-playwright.json").read_text(encoding="utf-8-sig")
    )
    if browser_report["stats"]["unexpected"] or browser_report.get("errors"):
        raise ValueError("Browser acceptance contains failures")

    def git(*values: str) -> bytes:
        return subprocess.check_output(["git", *values], cwd=ROOT)

    commit = git("rev-parse", "HEAD").decode().strip()
    files = git("ls-tree", "-r", "-z", "--name-only", commit).decode().split("\0")
    source = {}
    for name in filter(None, files):
        if name.startswith(("reports/", ".runtime/", ".venv/", "work/")) or (
            name.startswith("data/") and name != "data/.gitkeep"
        ):
            raise ValueError("A private/runtime path is tracked; abort release")
        if Path(name).suffix.lower() in {
            ".parquet",
            ".sqlite",
            ".sqlite3",
            ".key",
            ".npz",
            ".onnx",
        }:
            raise ValueError("Unexpected data/model/key file in source")
        if Path(name).suffix.lower() in {".jpg", ".jpeg", ".png"} and not (
            name.startswith(
                (
                    "apps/research-dashboard/e2e/accessibility.spec.ts-snapshots/synthetic-home-",
                    "apps/research-dashboard/e2e/visual.spec.ts-snapshots/synthetic-workspace-",
                )
            )
        ):
            raise ValueError(
                "Unexpected image in source; only generated synthetic snapshots allowed"
            )
        source[name] = git("show", f"{commit}:{name}")
    built = {
        "apps/research-dashboard/out/" + p.relative_to(args.build).as_posix(): p.read_bytes()
        for p in args.build.rglob("*")
        if p.is_file()
    }
    receipt = json.loads(
        (args.verification / "advanced-launcher-receipt.json").read_text(encoding="utf-8-sig")
    )
    if not receipt.get("complete") or not receipt.get("all_passed"):
        raise ValueError("The seven-launcher acceptance is not complete")
    tested = json.loads((args.verification / "advanced-tested-source.json").read_text())
    for name, expected in tested["source_hashes"].items():
        if name not in source or digest(source[name]) != expected:
            raise ValueError("Committed runtime differs from the tested Desktop source")
    if {name: digest(value) for name, value in built.items()} != tested["build_hashes"]:
        raise ValueError("Production build differs from the tested Desktop build")
    if "apps/research-dashboard/out/index.html" not in built:
        raise ValueError("Production build missing")
    manifest = {
        "commit": commit,
        "base": args.base,
        "source": {k: digest(v) for k, v in source.items()},
        "production_build": {k: digest(v) for k, v in built.items()},
    }
    code = source | built | {"MANIFEST_CODE.json": json.dumps(manifest, indent=2).encode()}
    write_zip(args.output / "DermaScanAI_P2_NEXTGEN-code.zip", code)
    patch = git("diff", "--binary", args.base, commit)
    (args.output / "DermaScanAI_P2_NEXTGEN.patch").write_bytes(patch)

    roots = [str(ROOT), str(args.build.resolve().parents[2]), os.environ.get("USERPROFILE", "")]

    def public_text(value: bytes) -> bytes:
        text = value.decode(
            "utf-16" if value.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        )
        marker = (
            "&lt;LOCAL&gt;" if text.lstrip().startswith(("<?xml", "<testsuites")) else "<LOCAL>"
        )
        for path in filter(None, roots):
            for representation in [path.replace("\\", "\\\\"), path, path.replace("\\", "/")]:
                text = text.replace(representation, marker)
        text = re.sub(r"(?i)(apikey[=:%\s]+)[a-z0-9_-]+", r"\1<REDACTED>", text)
        return text.encode("utf-8")

    public = {}
    for name in PROOFS:
        path = args.verification / name
        if path.is_file():
            public["verification/" + name] = public_text(path.read_bytes())
    for browser in ["chromium", "firefox", "webkit", "chrome-windows"]:
        for name in [f"nextgen-axe-{browser}.json", f"nextgen-{browser}-home.png"]:
            path = args.verification / name
            if path.is_file():
                value = path.read_bytes()
                public["verification/" + name] = (
                    value if path.suffix == ".png" else public_text(value)
                )
    for path in (ROOT / "docs/nextgen").glob("*.md"):
        public["documents/" + path.name] = public_text(path.read_bytes())
    for theme in ["dark", "light"]:
        for index in range(8):
            path = args.verification / f"advanced-{index}-{theme}.png"
            if not path.is_file():
                raise ValueError("A required synthetic workspace capture is missing")
            public["captures/" + path.name] = path.read_bytes()
    for path in sorted((args.verification / "lighthouse-advanced").glob("page-*-run-*.json")):
        public["verification/lighthouse-advanced/" + path.name] = public_text(path.read_bytes())
    memory_plot = args.verification / "advanced-memory.png"
    if memory_plot.is_file():
        public["captures/advanced-memory.png"] = memory_plot.read_bytes()
    before = args.verification / "browser-v06/overview-0.jpg"
    after = args.verification / "nextgen-real-home.png"
    if after.is_file():
        public["captures/apres-command-center-agregats.png"] = after.read_bytes()
    if before.is_file():
        public["captures/avant-streamlit-historique.jpg"] = before.read_bytes()
    proof_manifest = {
        "commit": commit,
        "files": {k: digest(v) for k, v in public.items()},
        "scope": "Allowlisted aggregates, synthetic browser captures, historical aggregate-only Streamlit capture; no traces or datasets",
    }
    public["MANIFEST_PREUVES.json"] = json.dumps(proof_manifest, indent=2).encode()
    write_zip(args.output / "DermaScanAI_P2_NEXTGEN-preuves.zip", public)
    paths = [
        args.output / name
        for name in [
            "DermaScanAI_P2_NEXTGEN-code.zip",
            "DermaScanAI_P2_NEXTGEN-preuves.zip",
            "DermaScanAI_P2_NEXTGEN.patch",
        ]
    ]
    (args.output / "SHA256SUMS.txt").write_text(
        "\n".join(digest(p.read_bytes()) + "  " + p.name for p in paths) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "commit": commit,
                "source_files": len(source),
                "build_files": len(built),
                "public_proofs": len(public),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
