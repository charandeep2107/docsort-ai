import os
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

base = Path(sys.argv[1] if len(sys.argv) > 1 else "dist/docsort-server")
with tempfile.TemporaryDirectory() as name:
    folder = Path(name) / "test"
    folder.mkdir()
    (folder / "a.txt").write_text("Java internship certificate of completion")
    p = subprocess.Popen(
        [
            str(base / ("docsort-server.exe" if os.name == "nt" else "docsort-server")),
            name + "/data",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        token = secrets.token_hex(32)
        p.stdin.write(token + "\n")
        p.stdin.flush()
        port = p.stdout.readline().strip().split()[-1]
        with httpx.Client(
            base_url="http://127.0.0.1:" + port,
            headers={"Authorization": "Bearer " + token},
            timeout=120,
            trust_env=False,
        ) as client:
            time.sleep(1)
            for req in [
                dict(action="add", text=str(folder)),
                dict(action="search", text="internship"),
                dict(action="research"),
                dict(action="state"),
            ]:
                r = client.post("/api", json=req)
                print(req["action"], r.status_code, r.text[:130], flush=True)
                if req["action"] == "state" and r.json().get("experiment"):
                    print([a["model"] for a in r.json()["experiment"]["models"]])
                r.raise_for_status()
    finally:
        p.stdin.close()
        p.wait(timeout=25)
