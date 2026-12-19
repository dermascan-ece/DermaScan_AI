"""Generate the checked-in development API contract without starting a server."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from dermascan.research_api import create_app


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    document = create_app().openapi()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OpenAPI écrit dans {args.output} ({args.output.stat().st_size} octets)")


if __name__ == "__main__":
    main()
