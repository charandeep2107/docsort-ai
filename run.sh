#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ] || [ ! -f frontend/dist/index.html ]; then
 echo "Run ./setup.sh once first";exit 1
fi
exec npm start
