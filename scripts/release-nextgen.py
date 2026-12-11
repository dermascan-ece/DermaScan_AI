"""Package committed code and allowlisted public proofs; never include datasets/runtime state."""

import argparse
import hashlib
import json
import os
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


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def write_zip(path: Path, items: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, value in sorted(items.items()):
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError("Unsafe archive path")
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 11, 0, 0, 0))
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
    parser.add_argument("--base", default="18e2da110a9499d885c26107190ac7eb87c5c847")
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
                "apps/research-dashboard/e2e/accessibility.spec.ts-snapshots/synthetic-home-"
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
        text = value.decode("utf-8-sig")
        for path in filter(None, roots):
            for representation in [path.replace("\\", "\\\\"), path, path.replace("\\", "/")]:
                text = text.replace(representation, "<LOCAL>")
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
