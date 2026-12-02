"""Text-similarity backends.

* ``EmbeddingBackend`` - Sentence-Transformers (default model all-MiniLM-L6-v2).
  Long documents are split into chunks, embedded, and mean-pooled so the whole
  resume contributes (the model truncates long inputs).
* ``TfidfBackend`` - TF-IDF (unigrams + bigrams, sublinear TF) and cosine
  similarity. Used automatically when sentence-transformers / torch is not
  installed or the model cannot be loaded, or when explicitly disabled.

Both expose ``similarity(a, b)`` and ``pairwise(list_a, list_b)``. Scores from
the two backends are on different scales, which is why rescaling bounds are
backend-specific (see config.SIMILARITY_BOUNDS).
"""
from __future__ import annotations

import logging
import re
from functools import lru_cache

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .config import DISABLE_EMBEDDINGS, EMBEDDING_MODEL_NAME, SYNTHETIC_JDS_DIR

log = logging.getLogger(__name__)


def _chunks(text: str, max_words: int = 120) -> list[str]:
    """Group lines into chunks of at most ``max_words`` words."""
    chunks, current, count = [], [], 0
    for line in text.split("\n"):
        words = line.split()
        if not words:
            continue
        if count + len(words) > max_words and current:
            chunks.append(" ".join(current))
            current, count = [], 0
        current.extend(words)
        count += len(words)
    if current:
        chunks.append(" ".join(current))
    return chunks or [text[:1000]]


class TfidfBackend:
    name = "tfidf"
    label = "TF-IDF cosine similarity (lexical)"

    def __init__(self, reference_corpus: list[str] | None = None):
        # A reference corpus gives more meaningful IDF weights than fitting on
        # only the two documents being compared.
        self.reference_corpus = reference_corpus or []

    def _vectorizer(self, docs: list[str]) -> TfidfVectorizer:
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True,
                              token_pattern=r"(?u)\b[\w+#./-]*\w[\w+#]*\b")
        vec.fit(docs + self.reference_corpus)
        return vec

    def similarity(self, a: str, b: str) -> float:
        vec = self._vectorizer([a, b])
        m = vec.transform([a, b])
        return float(cosine_similarity(m[0], m[1])[0, 0])

    def pairwise(self, list_a: list[str], list_b: list[str]) -> np.ndarray:
        if not list_a or not list_b:
            return np.zeros((len(list_a), len(list_b)))
        vec = self._vectorizer(list_a + list_b)
        return cosine_similarity(vec.transform(list_a), vec.transform(list_b))


class EmbeddingBackend:
    name = "embedding"

    def __init__(self, model_name: str = EMBEDDING_MODEL_NAME, local_files_only: bool = True):
        from sentence_transformers import SentenceTransformer  # heavy import, deferred

        self.model_name = model_name
        # local_files_only=True: the app never downloads models implicitly.
        # Run scripts/download_embedding_model.py once to fetch the model.
        self.model = SentenceTransformer(model_name, local_files_only=local_files_only)
        self.label = f"Sentence embeddings ({model_name.split('/')[-1]}) + cosine similarity"

    def _encode(self, texts: list[str]) -> np.ndarray:
        return np.asarray(self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False))

    def _doc_vector(self, text: str) -> np.ndarray:
        vecs = self._encode(_chunks(text))
        v = vecs.mean(axis=0)
        return v / (np.linalg.norm(v) or 1.0)

    def similarity(self, a: str, b: str) -> float:
        return float(np.dot(self._doc_vector(a), self._doc_vector(b)))

    def pairwise(self, list_a: list[str], list_b: list[str]) -> np.ndarray:
        if not list_a or not list_b:
            return np.zeros((len(list_a), len(list_b)))
        return self._encode(list_a) @ self._encode(list_b).T


def _reference_corpus() -> list[str]:
    if not SYNTHETIC_JDS_DIR.exists():
        return []
    return [p.read_text(encoding="utf-8") for p in sorted(SYNTHETIC_JDS_DIR.glob("*.txt"))]


def embedding_model_available(model_name: str = EMBEDDING_MODEL_NAME) -> bool:
    """Cheap check (no torch import) that sentence-transformers is installed and the
    model weights are present locally (a local folder or the Hugging Face cache)."""
    import importlib.util
    from pathlib import Path

    if importlib.util.find_spec("sentence_transformers") is None:
        return False
    local = Path(model_name)
    if local.is_dir():
        return any((local / f).exists() for f in ("model.safetensors", "pytorch_model.bin"))
    try:
        from huggingface_hub import try_to_load_from_cache
    except ImportError:  # pragma: no cover
        return False
    for filename in ("model.safetensors", "pytorch_model.bin"):
        if isinstance(try_to_load_from_cache(model_name, filename), str):
            return True
    return False


@lru_cache(maxsize=2)
def get_backend(prefer_embeddings: bool = True):
    """Return the best available backend (cached)."""
    if prefer_embeddings and not DISABLE_EMBEDDINGS and embedding_model_available():
        try:
            return EmbeddingBackend()
        except Exception as exc:  # noqa: BLE001 - ImportError, OSError (offline), torch errors...
            log.warning("Embedding backend unavailable (%s); falling back to TF-IDF.", exc)
    return TfidfBackend(_reference_corpus())


def resume_lines_for_evidence(text: str) -> list[str]:
    """Resume lines informative enough to serve as evidence (>= 4 words)."""
    out = []
    for line in text.split("\n"):
        line = re.sub(r"^[\s\-*•>]+", "", line).strip()
        if len(line.split()) >= 4:
            out.append(line)
    return out
