"""Exercise the exported collection against a temporary loopback Uvicorn worker."""

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx

with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
base = f"http://127.0.0.1:{port}"
process = subprocess.Popen(
    [
        sys.executable,
        "-m",
        "uvicorn",
        "api.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "--log-level",
        "warning",
    ]
)
try:
    headers = (
        {"Authorization": "Bearer " + os.environ["SMARTROBOR_TOKEN"]}
        if os.getenv("SMARTROBOR_TOKEN")
        else {}
    )
    with httpx.Client(base_url=base, headers=headers, trust_env=False) as client:
        for i in range(80):
            if process.poll() is not None:
                raise RuntimeError("Startup failed")
            try:
                client.get("/health").raise_for_status()
                break
            except httpx.ConnectError:
                time.sleep(0.25)
        for item in json.loads(
            Path("docs/SmartRobor.postman_collection.json").read_text()
        )["item"]:
            q = item["request"]
            res = client.request(
                q["method"],
                q["url"].replace("{{baseUrl}}", ""),
                content=q.get("body", {}).get("raw"),
                headers={"Content-Type": "application/json"},
            )
            res.raise_for_status()
            print(item["name"], res.status_code, res.json()["status"])
        assert client.get("/openapi.json").json() == json.loads(
            Path("docs/openapi.json").read_text()
        )
finally:
    process.terminate()
    process.wait(timeout=10)
