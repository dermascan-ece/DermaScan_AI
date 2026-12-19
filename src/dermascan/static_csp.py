"""CSP hashes for Next's static hydration scripts; no script unsafe-inline."""

import base64
import hashlib
from html.parser import HTMLParser
from pathlib import Path


class Scripts(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.inline = False
        self.parts: list[str] = []
        self.hashes: set[str] = set()

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.inline = "src" not in dict(attrs)
            self.parts = []

    def handle_data(self, data):
        if self.inline:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.inline:
            digest = base64.b64encode(
                hashlib.sha256("".join(self.parts).encode()).digest()
            ).decode()
            self.hashes.add("'sha256-" + digest + "'")
            self.inline = False


def static_policy(directory: Path | None) -> str:
    scripts = Scripts()
    if directory and directory.is_dir():
        for path in directory.rglob("*.html"):
            scripts.feed(path.read_text(encoding="utf-8"))
    script_sources = " ".join(["'self'", *sorted(scripts.hashes)])
    # ReactFlow, Motion and canvas dimensions require dynamic style attributes.
    return (
        f"default-src 'self'; script-src {script_sources}; script-src-attr 'none'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; "
        "worker-src 'self' blob:; font-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    )
