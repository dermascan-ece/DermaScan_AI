"""Bounded ZAP scan of a fresh synthetic-only loopback instance, never the real data home."""

import argparse
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

parser = argparse.ArgumentParser()
parser.add_argument("--java", type=Path, required=True)
parser.add_argument("--zap", type=Path, required=True)
parser.add_argument("--code", type=Path, default=Path(__file__).resolve().parents[1])
args = parser.parse_args()
code = args.code.resolve()
proof = code / "reports/verification"
proof.mkdir(parents=True, exist_ok=True)
ports = [8544, 8098]
for port in ports:
    with socket.socket() as check:
        if check.connect_ex(("127.0.0.1", port)) == 0:
            raise RuntimeError("Dedicated audit port is occupied; do not attach to an existing app")
key = secrets.token_hex(24)
started = time.perf_counter()
receipt = {
    "scope": "fresh synthetic-only loopback instance",
    "target": "http://127.0.0.1:8544",
    "real_data_access": False,
    "max_active_minutes": 3,
    "threads_per_host": 2,
}
flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
with tempfile.TemporaryDirectory(prefix="dermascan-zap-", dir=code / ".runtime") as directory:
    isolated = Path(directory)
    environment = {
        **os.environ,
        "DERMASCAN_DATA_HOME": str(isolated / "empty-data"),
        "DERMASCAN_RESEARCH_STATE": str(isolated / "synthetic-state"),
        "DERMASCAN_ALLOW_REAL_REVIEWS": "0",
        "OTEL_SDK_DISABLED": "true",
    }
    (isolated / "empty-data").mkdir()
    server = zap = None
    with (proof / "advanced-zap-runtime.log").open("wb") as stream:
        try:
            server = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "dermascan.research_api:create_app",
                    "--factory",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8544",
                    "--no-access-log",
                ],
                cwd=code,
                env=environment,
                stdin=subprocess.DEVNULL,
                stdout=stream,
                stderr=stream,
                creationflags=flags,
                close_fds=True,
            )
            jar = args.zap.resolve()
            zap = subprocess.Popen(
                [
                    str(args.java.resolve()),
                    "-Xmx768m",
                    "-jar",
                    str(jar),
                    "-daemon",
                    "-host",
                    "127.0.0.1",
                    "-port",
                    "8098",
                    "-dir",
                    str(isolated / "zap-home"),
                    "-config",
                    "api.key=" + key,
                    "-config",
                    "api.addrs.addr.name=127.0.0.1",
                    "-config",
                    "api.addrs.addr.regex=false",
                    "-config",
                    "autoupdate.checkOnStart=false",
                    "-config",
                    "autoupdate.installAddonUpdates=false",
                    "-config",
                    "connection.timeoutInSecs=5",
                    "-config",
                    "scanner.threadPerHost=2",
                    "-config",
                    "scanner.maxScanDurationInMins=3",
                    "-config",
                    "scanner.maxRuleDurationInMins=1",
                ],
                cwd=jar.parent,
                stdin=subprocess.DEVNULL,
                stdout=stream,
                stderr=stream,
                creationflags=flags,
                close_fds=True,
            )
            with httpx.Client(timeout=30, trust_env=False) as client:

                def call(component, section, name, **parameters):
                    response = client.get(
                        "http://127.0.0.1:8098/JSON/"
                        + component
                        + "/"
                        + section
                        + "/"
                        + name
                        + "/",
                        params={"apikey": key, **parameters},
                    )
                    if not response.is_success:
                        raise RuntimeError(
                            "ZAP API HTTP " + str(response.status_code) + " for " + name
                        )
                    value = response.json()
                    if "code" in value and "message" in value:
                        raise RuntimeError("ZAP API rejected " + name + ": " + str(value["code"]))
                    return value

                for _ in range(90):
                    try:
                        receipt["zap_version"] = call("core", "view", "version")["version"]
                        if (
                            client.get("http://127.0.0.1:8544/api/v1/health").json()["scope"]
                            != "P2-local-research"
                        ):
                            raise ValueError("Unexpected local server")
                        break
                    except (httpx.HTTPError, ValueError):
                        time.sleep(1)
                else:
                    raise RuntimeError("ZAP startup timed out")
                context = call("context", "action", "newContext", contextName="P2-SYNTHETIC-ONLY")[
                    "contextId"
                ]
                call(
                    "context",
                    "action",
                    "includeInContext",
                    contextName="P2-SYNTHETIC-ONLY",
                    regex=r"http://127\.0\.0\.1:8544/api/v1/.*",
                )
                seeds = [
                    "health",
                    "overview",
                    "catalogue",
                    "graph",
                    "projection",
                    "reviews",
                    "masks",
                    "evaluation",
                ]
                for route in seeds:
                    call(
                        "core",
                        "action",
                        "accessUrl",
                        url="http://127.0.0.1:8544/api/v1/" + route + "?mode=synthetic",
                    )
                call(
                    "ascan",
                    "action",
                    "addScanPolicy",
                    scanPolicyName="P2LocalLow",
                    alertThreshold="MEDIUM",
                    attackStrength="LOW",
                )
                scan = call(
                    "ascan",
                    "action",
                    "scan",
                    url="http://127.0.0.1:8544/api/v1/",
                    recurse="true",
                    inScopeOnly="true",
                    contextId=context,
                    scanPolicyName="P2LocalLow",
                )["scan"]
                deadline = time.monotonic() + 240
                status = "0"
                while time.monotonic() < deadline:
                    status = call("ascan", "view", "status", scanId=scan)["status"]
                    if status == "100":
                        break
                    time.sleep(2)
                if status != "100":
                    call("ascan", "action", "stop", scanId=scan)
                receipt.update(
                    active_scan_status=status,
                    active_scan_completed=status == "100",
                    alerts=call("core", "view", "alerts", baseurl="http://127.0.0.1:8544/")[
                        "alerts"
                    ],
                    messages_sent=call(
                        "core", "view", "numberOfMessages", baseurl="http://127.0.0.1:8544/"
                    ),
                )
        finally:
            for child in [zap, server]:
                if child and child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait(timeout=10)
            receipt["wall_seconds"] = time.perf_counter() - started
            (proof / "advanced-zap.json").write_text(
                json.dumps(receipt, indent=2), encoding="utf-8"
            )
print(json.dumps({k: v for k, v in receipt.items() if k != "alerts"}, indent=2))
