"""
Embedding backends for the turbine RAG assistant.

Two backends are provided:

  - "tfidf"  : scikit-learn TF-IDF + SVD, fully offline, zero external
               downloads. Always works, even with no internet connection
               (useful if you're demoing on a corporate/guest network that
               blocks Hugging Face). This is the DEFAULT.

  - "e5"     : sentence-transformers "intfloat/multilingual-e5-base", the
               same embedding model used in the InnovQube project. Higher
               retrieval quality, but downloads ~1.1GB of weights from
               Hugging Face on first run, so it needs an unrestricted
               internet connection at least once.

Both backends implement the same interface (`embed_documents`,
`embed_query`) so the rest of the pipeline (rag_store.py) never needs to
know which one is active. Switch via the EMBEDDING_BACKEND env var.
"""

from __future__ import annotations

import os
import pickle
from abc import ABC, abstractmethod
from pathlib import Path

import numpy as np


class EmbeddingBackend(ABC):
    name: str
    dim: int

    @abstractmethod
    def embed_documents(self, texts: list[str]) -> np.ndarray:
        """Embed a batch of passages. Returns (n, dim) float32, L2-normalized."""

    @abstractmethod
    def embed_query(self, text: str) -> np.ndarray:
        """Embed a single query. Returns (dim,) float32, L2-normalized."""

    def save_state(self, path: Path) -> None:
        """Persist any fitted state (e.g. a TF-IDF vocabulary). No-op by default."""

    def load_state(self, path: Path) -> bool:
        """Restore fitted state. Returns True if state was found and loaded."""
        return False


def _l2_normalize(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (mat / norms).astype("float32")


class TfidfEmbeddings(EmbeddingBackend):
    """
    Offline embedding backend: TF-IDF (word 1-2 grams) reduced to a dense
    space with truncated SVD (aka latent semantic analysis). This is a
    classic, dependency-light retrieval baseline that needs no downloads
    and no API keys — it is fitted on your own document corpus at
    ingestion time.

    Not as semantically rich as a neural embedding model, but perfectly
    serviceable for a focused, single-domain corpus (a few dozen turbine
    documents), and it means the demo can never fail because of a flaky
    network on-site.
    """

    name = "tfidf"

    def __init__(self, dim: int = 256):
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.decomposition import TruncatedSVD

        self.dim = dim
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=20000,
            sublinear_tf=True,
            stop_words="english",
        )
        self.svd = TruncatedSVD(n_components=dim, random_state=42)
        self._fitted = False

    def fit(self, texts: list[str]) -> None:
        n_components = min(self.dim, max(2, len(texts) - 1))
        if n_components != self.svd.n_components:
            from sklearn.decomposition import TruncatedSVD
            self.svd = TruncatedSVD(n_components=n_components, random_state=42)
            self.dim = n_components
        tfidf = self.vectorizer.fit_transform(texts)
        self.svd.fit(tfidf)
        self._fitted = True

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not self._fitted:
            self.fit(texts)
        tfidf = self.vectorizer.transform(texts)
        dense = self.svd.transform(tfidf)
        return _l2_normalize(dense)

    def embed_query(self, text: str) -> np.ndarray:
        if not self._fitted:
            raise RuntimeError(
                "TfidfEmbeddings must be fit on the document corpus before "
                "embedding queries. Run ingestion first."
            )
        tfidf = self.vectorizer.transform([text])
        dense = self.svd.transform(tfidf)
        return _l2_normalize(dense)[0]

    def save_state(self, path: Path) -> None:
        with open(path / "tfidf_state.pkl", "wb") as f:
            pickle.dump(
                {"vectorizer": self.vectorizer, "svd": self.svd, "dim": self.dim},
                f,
            )

    def load_state(self, path: Path) -> bool:
        state_file = path / "tfidf_state.pkl"
        if not state_file.exists():
            return False
        with open(state_file, "rb") as f:
            state = pickle.load(f)
        self.vectorizer = state["vectorizer"]
        self.svd = state["svd"]
        self.dim = state["dim"]
        self._fitted = True
        return True


class E5Embeddings(EmbeddingBackend):
    """
    Neural embedding backend using intfloat/multilingual-e5-base, same
    model used in the InnovQube project. Requires:

        pip install sentence-transformers torch

    and an unrestricted internet connection the first time it runs (to
    download weights from Hugging Face; cached locally afterwards).

    e5 models require "query: " / "passage: " prefixes on inputs — this
    is handled internally, callers just pass raw text.
    """

    name = "e5"

    def __init__(self, model_name: str = "intfloat/multilingual-e5-base"):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as e:
            raise ImportError(
                "E5Embeddings requires sentence-transformers. Install with:\n"
                "  pip install sentence-transformers torch"
            ) from e
        self.model = SentenceTransformer(model_name)
        self.dim = self.model.get_sentence_embedding_dimension()

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        prefixed = [f"passage: {t}" for t in texts]
        vecs = self.model.encode(prefixed, convert_to_numpy=True, show_progress_bar=False)
        return _l2_normalize(vecs)

    def embed_query(self, text: str) -> np.ndarray:
        vec = self.model.encode([f"query: {text}"], convert_to_numpy=True, show_progress_bar=False)
        return _l2_normalize(vec)[0]


def get_embedding_backend() -> EmbeddingBackend:
    """Factory: reads EMBEDDING_BACKEND env var, defaults to offline tfidf."""
    backend = os.environ.get("EMBEDDING_BACKEND", "tfidf").lower()
    if backend == "e5":
        return E5Embeddings()
    if backend == "tfidf":
        return TfidfEmbeddings(dim=int(os.environ.get("TFIDF_DIM", "256")))
    raise ValueError(f"Unknown EMBEDDING_BACKEND '{backend}'. Use 'tfidf' or 'e5'.")
