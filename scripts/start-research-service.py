"""Start an owned localhost service without inheriting launcher console handles."""

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("kind", choices=["api", "classic"])
parser.add_argument("--code", type=Path, required=True)
parser.add_argument("--data", type=Path, required=True)
parser.add_argument("--port", type=int, required=True)
args = parser.parse_args()
if not 1024 <= args.port <= 65535:
    raise ValueError("Invalid local port")
code, data = args.code.resolve(), args.data.resolve()
proof = code / "reports/verification"
proof.mkdir(parents=True, exist_ok=True)
suffix = "/api/v1/health" if args.kind == "api" else "/_stcore/health"
url = f"http://127.0.0.1:{args.port}"


def ready():
    try:
        with urllib.request.urlopen(url + suffix, timeout=1) as response:
            value = response.read()
        if args.kind == "api":
            return json.loads(value).get("scope") == "P2-local-research"
        return value.strip() == b"ok"
    except (OSError, ValueError):
        return False


if not ready():
    with socket.socket() as check:
        if check.connect_ex(("127.0.0.1", args.port)) == 0:
            raise RuntimeError("Port occupied by another application; choose a different port")
    if args.kind == "api":
        command = [
            sys.executable,
            "-m",
            "uvicorn",
            "dermascan.research_api:create_app",
            "--factory",
            "--host",
            "127.0.0.1",
            "--port",
            str(args.port),
            "--no-access-log",
            "--log-config",
            str(code / "scripts/research-logging.json"),
        ]
    else:
        command = [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(code / "dashboard/app.py"),
            "--server.address",
            "127.0.0.1",
            "--server.port",
            str(args.port),
            "--server.headless",
            "true",
            "--browser.gatherUsageStats",
            "false",
        ]
    flags = (
        subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    )
    with (
        (proof / f"{args.kind}-{args.port}.log").open("ab") as stdout,
        (proof / f"{args.kind}-{args.port}.err.log").open("ab") as stderr,
    ):
        child = subprocess.Popen(
            command,
            cwd=data,
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
            close_fds=True,
            creationflags=flags,
            start_new_session=os.name != "nt",
        )
    (proof / f"{args.kind}-{args.port}.pid").write_text(str(child.pid))
    for _ in range(40):
        if ready():
            break
        if child.poll() is not None:
            raise RuntimeError("Service exited; inspect the local service log")
        time.sleep(0.5)
    else:
        raise RuntimeError("Service startup timed out; inspect the local service log")
print(f"{args.kind}: {url}")
