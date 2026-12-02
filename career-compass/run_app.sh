#!/usr/bin/env bash
# Career Compass - start the app (macOS / Linux). Press Ctrl+C to stop.
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "The app is not set up yet. Run:  bash setup_mac_linux.sh"
  exit 1
fi
echo "Starting Career Compass at http://localhost:8501  (press Ctrl+C to stop)"
.venv/bin/python -m streamlit run app.py
