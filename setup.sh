#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
echo "DocSort AI • $(uname -sm)"
node -e 'if(+process.versions.node.split(".")[0]<22)throw Error("Install Node 22.12+ or 24 LTS")'
if [ ! -x .venv/bin/python ]; then
  if command -v python3.12 >/dev/null; then
    python3.12 -m venv .venv
  else
    python3 -m pip install --target .bootstrap uv
    .bootstrap/bin/uv venv --python 3.12 --seed .venv
  fi
fi
.venv/bin/python -m scripts.setup
