"""
Document ingestion, chunking, FAISS indexing and retrieval.

Supports .pdf, .txt and .md files dropped into the data/ directory.
Every chunk keeps track of which source file (and, for PDFs, which page)
it came from, so retrieval can return real, checkable citations rather
than a generic "the documents say..." answer.
"""

from __future__ import annotations

import json
import hashlib
import logging
import re
from dataclasses import dataclass, asdict
from pathlib import Path

import faiss
import numpy as np

from embeddings import EmbeddingBackend, get_embedding_backend

logger = logging.getLogger("rag_store")

CHUNK_SIZE_WORDS = 220
CHUNK_OVERLAP_WORDS = 40


@dataclass
class Chunk:
    chunk_id: str
    source_file: str
    page: int | None
    text: str

    def to_dict(self) -> dict:
        return asdict(self)


def _split_words(text: str, size: int, overlap: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    chunks = []
    step = max(1, size - overlap)
    for start in range(0, len(words), step):
        piece = words[start : start + size]
        if not piece:
            break
        chunks.append(" ".join(piece))
        if start + size >= len(words):
            break
    return chunks


def _clean_text(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def load_pdf(path: Path) -> list[tuple[int, str]]:
    """Returns list of (page_number, page_text), 1-indexed pages."""
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as e:
            logger.warning(f"Failed to extract page {i} of {path.name}: {e}")
            text = ""
        pages.append((i, _clean_text(text)))
    return pages


def load_text_file(path: Path) -> list[tuple[int, str]]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    return [(1, _clean_text(text))]


def load_document(path: Path) -> list[tuple[int, str]]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return load_pdf(path)
    if suffix in (".txt", ".md", ".rst"):
        return load_text_file(path)
    raise ValueError(f"Unsupported file type: {suffix}")


def chunk_document(path: Path) -> list[Chunk]:
    pages = load_document(path)
    chunks: list[Chunk] = []
    counter = 0
    for page_num, page_text in pages:
        if not page_text.strip():
            continue
        for piece in _split_words(page_text, CHUNK_SIZE_WORDS, CHUNK_OVERLAP_WORDS):
            counter += 1
            chunks.append(
                Chunk(
                    chunk_id=f"{path.stem}::p{page_num}::c{counter}",
                    source_file=path.name,
                    page=page_num,
                    text=piece,
                )
            )
    return chunks


class RagStore:
    """
    Owns the FAISS index + chunk metadata + embedding backend, and
    persists all three to disk so the server doesn't need to re-embed
    the corpus on every restart.
    """

    def __init__(self, index_dir: Path, embedder: EmbeddingBackend | None = None):
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.embedder = embedder or get_embedding_backend()
        self.index: faiss.Index | None = None
        self.chunks: list[Chunk] = []
        self._fingerprint: str | None = None

    # ---------- building ----------

    def build_from_directory(self, data_dir: Path) -> int:
        data_dir = Path(data_dir)
        supported = [".pdf", ".txt", ".md", ".rst"]
        files = sorted(p for p in data_dir.glob("**/*") if p.suffix.lower() in supported)
        if not files:
            raise FileNotFoundError(
                f"No .pdf/.txt/.md files found in {data_dir}. Add source documents first."
            )

        all_chunks: list[Chunk] = []
        for f in files:
            try:
                doc_chunks = chunk_document(f)
                all_chunks.extend(doc_chunks)
                logger.info(f"Chunked {f.name}: {len(doc_chunks)} chunks")
            except Exception as e:
                logger.error(f"Skipping {f.name}: {e}")

        if not all_chunks:
            raise RuntimeError(
                "No text could be extracted from any document (PDFs may be scanned "
                "images without OCR). Add text-based documents."
            )

        texts = [c.text for c in all_chunks]
        vectors = self.embedder.embed_documents(texts)

        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)

        self.index = index
        self.chunks = all_chunks
        self._fingerprint = self._compute_fingerprint(data_dir)
        return len(all_chunks)

    @staticmethod
    def _compute_fingerprint(data_dir: Path) -> str:
        """
        A cheap fingerprint of the source corpus: filenames, sizes, and
        modification times. Used to detect "the documents changed since this
        index was last built" so a stale cached index is never silently
        served just because backend/.index/ happens to still exist on disk —
        this bit us directly: after expanding the corpus from 5 to 21 files,
        both the app and benchmark.py kept reusing the old 8-chunk index
        because nothing invalidated it.
        """
        supported = [".pdf", ".txt", ".md", ".rst"]
        files = sorted(p for p in Path(data_dir).glob("**/*") if p.suffix.lower() in supported)
        parts = [f"{f.relative_to(data_dir)}:{f.stat().st_size}:{int(f.stat().st_mtime)}" for f in files]
        raw = "|".join(parts)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def is_stale(self, data_dir: Path) -> bool:
        """True if data_dir's contents have changed since this index was built/loaded."""
        if self._fingerprint is None:
            return True
        return self._fingerprint != self._compute_fingerprint(data_dir)

    # ---------- persistence ----------

    def save(self) -> None:
        if self.index is None:
            raise RuntimeError("Nothing to save — build the index first.")
        faiss.write_index(self.index, str(self.index_dir / "index.faiss"))
        with open(self.index_dir / "chunks.jsonl", "w", encoding="utf-8") as f:
            for c in self.chunks:
                f.write(json.dumps(c.to_dict(), ensure_ascii=False) + "\n")
        self.embedder.save_state(self.index_dir)
        with open(self.index_dir / "meta.json", "w") as f:
            json.dump(
                {
                    "embedding_backend": self.embedder.name,
                    "n_chunks": len(self.chunks),
                    "fingerprint": self._fingerprint,
                },
                f,
            )

    def load(self) -> bool:
        index_path = self.index_dir / "index.faiss"
        chunks_path = self.index_dir / "chunks.jsonl"
        meta_path = self.index_dir / "meta.json"
        if not (index_path.exists() and chunks_path.exists()):
            return False
        self.index = faiss.read_index(str(index_path))
        self.chunks = []
        with open(chunks_path, encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                self.chunks.append(Chunk(**d))
        self.embedder.load_state(self.index_dir)
        if meta_path.exists():
            meta = json.loads(meta_path.read_text())
            self._fingerprint = meta.get("fingerprint")
        return True

    # ---------- retrieval ----------

    def search(self, query: str, top_k: int = 5) -> list[tuple[Chunk, float]]:
        if self.index is None or not self.chunks:
            raise RuntimeError("Index is empty. Ingest documents before querying.")
        q_vec = self.embedder.embed_query(query).reshape(1, -1)
        scores, indices = self.index.search(q_vec, min(top_k, len(self.chunks)))
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            results.append((self.chunks[idx], float(score)))
        return results

    @property
    def is_ready(self) -> bool:
        return self.index is not None and len(self.chunks) > 0

    @property
    def source_files(self) -> list[str]:
        return sorted({c.source_file for c in self.chunks})
