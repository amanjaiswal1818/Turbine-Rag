"""
FastAPI server for the turbine technical assistant.

Endpoints:
  GET  /health         - liveness + index status
  POST /ingest         - (re)build the index from backend/../data
  POST /chat           - {"question": "..."} -> answer + structured sources
  GET  /sources        - list of currently indexed source documents

Run:
  cd backend
  export GROQ_API_KEY=sk-...       # or ANTHROPIC_API_KEY + LLM_PROVIDER=anthropic
  uvicorn main:app --reload --port 8000
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Load backend/.env (GROQ_API_KEY, LLM_PROVIDER, etc.) before anything else
# reads os.environ, so you don't have to export variables by hand every time
# you open a new terminal.
load_dotenv(Path(__file__).resolve().parent / ".env")

from generation import GenerationError, generate_answer, generate_documentation
from rag_store import RagStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(message)s")
logger = logging.getLogger("main")

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DOCASSISTANT_DATA_DIR = BASE_DIR / "data_docassistant"
INDEX_DIR = BASE_DIR / "backend" / ".index"
DOCASSISTANT_INDEX_DIR = BASE_DIR / "backend" / ".index_docassistant"

app = FastAPI(title="Turbine Technical Assistant", version="1.0.0")

# Wide-open CORS: this is a local demo app meant to be opened from a static
# HTML file (possibly file:// or a different local port), not a hosted
# multi-tenant service. Tighten allow_origins before deploying anywhere else.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

store = RagStore(index_dir=INDEX_DIR)
docassistant_store = RagStore(index_dir=DOCASSISTANT_INDEX_DIR)


@app.on_event("startup")
def startup() -> None:
    if store.load() and not store.is_stale(DATA_DIR):
        logger.info(f"Loaded existing index: {len(store.chunks)} chunks from {len(store.source_files)} files")
    else:
        if store.chunks:
            logger.info("data/ has changed since the index was last built — rebuilding...")
        else:
            logger.info("No existing index found. Building from data/ ...")
        try:
            n = store.build_from_directory(DATA_DIR)
            store.save()
            logger.info(f"Built index: {n} chunks")
        except Exception as e:
            logger.warning(f"Could not auto-build index at startup: {e}")

    if docassistant_store.load() and not docassistant_store.is_stale(DOCASSISTANT_DATA_DIR):
        logger.info(f"Loaded doc-assistant index: {len(docassistant_store.chunks)} chunks")
    else:
        if docassistant_store.chunks:
            logger.info("data_docassistant/ has changed since the index was last built — rebuilding...")
        else:
            logger.info("No existing doc-assistant index found. Building from data_docassistant/ ...")
        try:
            n = docassistant_store.build_from_directory(DOCASSISTANT_DATA_DIR)
            docassistant_store.save()
            logger.info(f"Built doc-assistant index: {n} chunks")
        except Exception as e:
            logger.warning(f"Could not auto-build doc-assistant index at startup: {e}")


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=7, ge=1, le=20)


class SourceItem(BaseModel):
    chunk_id: str
    source_file: str
    page: int | None
    snippet: str
    relevance: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceItem]
    confidence: str
    latency_ms: int


@app.get("/health")
def health():
    return {
        "status": "ok",
        "index_ready": store.is_ready,
        "n_chunks": len(store.chunks),
        "source_files": store.source_files,
        "embedding_backend": store.embedder.name,
    }


@app.get("/sources")
def sources():
    if not store.is_ready:
        raise HTTPException(status_code=503, detail="Index not built yet. Call POST /ingest first.")
    return {"source_files": store.source_files, "n_chunks": len(store.chunks)}


@app.post("/ingest")
def ingest():
    try:
        n = store.build_from_directory(DATA_DIR)
        store.save()
        return {"status": "ok", "n_chunks": n, "source_files": store.source_files}
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Ingestion failed")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {e}")


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    if not store.is_ready:
        raise HTTPException(
            status_code=503,
            detail="Index not built yet. Add documents to data/ and call POST /ingest.",
        )

    start = time.perf_counter()
    try:
        retrieved = store.search(req.question, top_k=req.top_k)
    except Exception as e:
        logger.exception("Retrieval failed")
        raise HTTPException(status_code=500, detail=f"Retrieval failed: {e}")

    try:
        result = generate_answer(req.question, retrieved)
    except GenerationError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        logger.exception("Generation failed")
        raise HTTPException(status_code=500, detail=f"Generation failed: {e}")

    latency_ms = int((time.perf_counter() - start) * 1000)
    return ChatResponse(
        answer=result["answer"],
        sources=result["sources"],
        confidence=result["confidence"],
        latency_ms=latency_ms,
    )


# ---------------- PoC 2: documentation assistant (OpenFAST / BHawC stand-in) ----------------

class DocAssistantRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=200)
    top_k: int = Field(default=6, ge=1, le=20)


class DocAssistantResponse(BaseModel):
    title: str
    purpose: str
    key_capabilities: list[str]
    recent_changes: list[str]
    known_limitations: list[str]
    sources: list[SourceItem]
    latency_ms: int


@app.get("/docassistant/health")
def docassistant_health():
    return {
        "index_ready": docassistant_store.is_ready,
        "n_chunks": len(docassistant_store.chunks),
        "source_files": docassistant_store.source_files,
    }


@app.post("/docassistant/ingest")
def docassistant_ingest():
    try:
        n = docassistant_store.build_from_directory(DOCASSISTANT_DATA_DIR)
        docassistant_store.save()
        return {"status": "ok", "n_chunks": n, "source_files": docassistant_store.source_files}
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Doc-assistant ingestion failed")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {e}")


@app.post("/docassistant/generate", response_model=DocAssistantResponse)
def docassistant_generate(req: DocAssistantRequest):
    if not docassistant_store.is_ready:
        raise HTTPException(
            status_code=503,
            detail="Doc-assistant index not built yet. Call POST /docassistant/ingest.",
        )

    start = time.perf_counter()
    try:
        retrieved = docassistant_store.search(req.topic, top_k=req.top_k)
    except Exception as e:
        logger.exception("Doc-assistant retrieval failed")
        raise HTTPException(status_code=500, detail=f"Retrieval failed: {e}")

    try:
        result = generate_documentation(req.topic, retrieved)
    except GenerationError as e:
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        logger.exception("Doc-assistant generation failed")
        raise HTTPException(status_code=500, detail=f"Generation failed: {e}")

    latency_ms = int((time.perf_counter() - start) * 1000)
    return DocAssistantResponse(
        title=result["title"],
        purpose=result["purpose"],
        key_capabilities=result["key_capabilities"],
        recent_changes=result["recent_changes"],
        known_limitations=result["known_limitations"],
        sources=result["sources"],
        latency_ms=latency_ms,
    )


# ---------------- Benchmark: RAG vs. no-retrieval baseline ----------------

BENCHMARK_JSON = BASE_DIR / "benchmark_reports" / "benchmark_results.json"


@app.get("/benchmark")
def get_benchmark():
    if not BENCHMARK_JSON.exists():
        raise HTTPException(
            status_code=404,
            detail="No benchmark report yet. Run `python benchmark.py` in backend/, "
            "or POST /benchmark/run (slower, runs live through the API process).",
        )
    return json.loads(BENCHMARK_JSON.read_text(encoding="utf-8"))


@app.post("/benchmark/run")
def run_benchmark_endpoint():
    """
    Runs the full benchmark suite synchronously. This makes ~2x len(TEST_CASES)
    live LLM calls, so it takes a while (and costs API credits) — prefer running
    `python benchmark.py` from a terminal for the initial report, and use this
    endpoint mainly if you want the frontend to be able to trigger a re-run.
    """
    import benchmark as benchmark_module

    try:
        report = benchmark_module.run_benchmark()
        summary = benchmark_module.summarize(report)
        report["summary"] = summary
        BENCHMARK_JSON.parent.mkdir(parents=True, exist_ok=True)
        BENCHMARK_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
        benchmark_module.write_markdown_report(
            report, summary, BENCHMARK_JSON.parent / "benchmark_report.md"
        )
        return report
    except Exception as e:
        logger.exception("Benchmark run failed")
        raise HTTPException(status_code=500, detail=f"Benchmark run failed: {e}")
