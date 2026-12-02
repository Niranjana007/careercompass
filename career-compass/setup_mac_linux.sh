#!/usr/bin/env bash
# Career Compass - one-time setup for macOS / Linux.   Run:  bash setup_mac_linux.sh
set -e
cd "$(dirname "$0")"
echo "=== Career Compass setup ==="
PY="$(command -v python3 || command -v python || true)"
if [ -z "$PY" ]; then
  echo "[ERROR] Python 3.10+ not found. Install it from https://www.python.org/downloads/ and run this again."
  exit 1
fi
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' \
  || { echo "[ERROR] Python 3.10+ required (found $("$PY" --version))"; exit 1; }
echo "[1/4] Using $("$PY" --version)"
if [ ! -x .venv/bin/python ]; then
  echo "[2/4] Creating virtual environment .venv"
  "$PY" -m venv .venv
else
  echo "[2/4] Reusing existing .venv"
fi
echo "[3/4] Installing libraries (needs internet)..."
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements-dev.txt
echo "[4/4] Running the automatic tests..."
if .venv/bin/python -m pytest -q; then echo "All tests passed."; else echo "[WARNING] Some tests failed - see the PDF guide."; fi
echo "=== Setup complete. Start the app with:  bash run_app.sh ==="
