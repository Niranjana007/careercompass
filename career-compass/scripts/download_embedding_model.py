"""Download the sentence-embedding model used for semantic matching (optional).

Career Compass never downloads models implicitly; without the model it uses the
TF-IDF backend. Run this once on a network that can reach the Hugging Face Hub:

    python scripts/download_embedding_model.py

If your network blocks the Hub's Xet storage, try:

    set HF_HUB_DISABLE_XET=1        (Windows)
    export HF_HUB_DISABLE_XET=1     (macOS/Linux)

Alternatively download the model elsewhere, copy the folder to this machine and
set CAREER_COMPASS_EMBEDDING_MODEL to the local folder path.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from career_compass.config import EMBEDDING_MODEL_NAME  # noqa: E402


def main() -> int:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        print("sentence-transformers is not installed. Run: pip install -r requirements-embeddings.txt")
        return 1
    print(f"Downloading {EMBEDDING_MODEL_NAME} ...")
    try:
        model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    except Exception as exc:  # noqa: BLE001
        print(f"Download failed: {exc}\nThe application will keep using the TF-IDF backend.")
        return 1
    dim = model.encode(["test sentence"]).shape[1]
    print(f"OK - model cached locally (embedding dimension {dim}). Restart the app to use it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
