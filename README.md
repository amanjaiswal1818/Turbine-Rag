# Turbine Technical Assistant — RAG Demo

A retrieval-augmented-generation chatbot that answers technical questions
about wind turbines with source-linked citations, plus a documentation
assistant and a benchmarking suite — covering all of the posting's core
deliverables except the paper-to-code comparison stretch goal (noted at the
bottom).

Built on **public data** (Siemens Gamesa public brochures, the NREL 5MW
reference turbine, real OpenFAST public documentation) as a stand-in for the
proprietary turbine data sheets / BHawC documentation referenced in the
posting.

## What's built

| Posting's deliverable | This project |
|---|---|
| Turbine documentation chatbot with sourced answers | **PoC 1** — `data/` corpus + Chat tab |
| BHawC release-notes -> user documentation | **PoC 2** — `data_docassistant/` (real OpenFAST docs) + Doc Assistant tab |
| Benchmarking report (AI vs. traditional / no-retrieval) | `backend/benchmark.py` + Benchmark tab |
| Prioritized AI use-case list | `deliverables/prioritized-ai-use-cases.md` |
| Limitations, hallucination risks, validation rules | `deliverables/limitations-and-validation-rules.md` |
| Paper -> recreate code -> compare to reference | *Not built — see note at bottom* |

## Architecture

```
data/*.txt|*.pdf              data_docassistant/*.rst
      |                              |
      v                              v
   chunk -> embed -> FAISS      chunk -> embed -> FAISS
   (rag_store.py)                (same code, 2nd index)
      |                              |
      v                              v
  generate_answer()          generate_documentation()
  (Q&A, cited sources)       (structured docs, cited sources)
      |                              |
      +-------------+  +-------------+
                    v  v
                 FastAPI (main.py)
                    |
      +-------------+-------------+
      v             v             v
  Chat tab   Doc Assistant tab  Benchmark tab
                              (backend/benchmark.py report)
```

- **embeddings.py** — two interchangeable backends:
  - `tfidf` (default): TF-IDF + SVD, fully offline, zero downloads, zero API
    keys. Always works, including on a restricted venue network.
  - `e5`: `intfloat/multilingual-e5-base` via sentence-transformers, same
    model used in the InnovQube project. Higher quality, needs an
    unrestricted internet connection the first time (downloads weights from
    Hugging Face).
- **rag_store.py** — chunks PDFs/text/rst files (page-aware for PDFs), embeds
  them, indexes with FAISS (`IndexFlatIP`, cosine similarity), and persists
  the index to disk. Used for both the turbine corpus and the doc-assistant
  corpus — same code, two separate indexes.
- **generation.py** — three generation functions, all with the same
  citation-enforcement approach:
  - `generate_answer()` — Q&A over the turbine corpus (PoC 1)
  - `generate_documentation()` — structured doc generation over the
    OpenFAST corpus (PoC 2)
  - `generate_baseline_answer()` — no-retrieval baseline, used only by the
    benchmark suite to measure what grounding actually buys you
  - Supports `groq` (default), `anthropic`, and `mock` (zero-dependency
    extractive fallback — see "Demo-day robustness" below)
- **benchmark.py** — runs a fixed 13-question suite through both the RAG
  pipeline and the no-retrieval baseline, grades each for correctness /
  hallucination / traceability, and writes a report.
- **main.py** — FastAPI server with two independent RAG stores and
  endpoints for chat, doc-assistant, and benchmark.
- **frontend/index.html** — single-file UI with three tabs (Chat, Doc
  Assistant, Benchmark), no build step.

## Quick start

```bash
cd backend
pip install -r requirements.txt
```

Open `backend/.env` in any text editor and paste in your real Groq (or
Anthropic) API key — it's already set up with `LLM_PROVIDER=groq` as the
default, you just need to replace the placeholder key. This file is loaded
automatically on startup, so you never need to `export` or `$env:` anything
in your terminal.

```bash
uvicorn main:app --reload --port 8000
```

Then open `frontend/index.html` directly in a browser. It talks to
`http://localhost:8000` by default and has three tabs: **Chat**, **Doc
Assistant**, and **Benchmark**.

The backend auto-builds **both** FAISS indexes (turbine + doc-assistant) from
`data/` and `data_docassistant/` on first startup.

### Generate the benchmark report

The Benchmark tab reads a pre-generated report rather than running live in
the browser (running it live would mean ~46 blocking LLM calls on page
load). Generate it once from a terminal:

```bash
cd backend
python benchmark.py
```

This writes `benchmark_reports/benchmark_report.md` (human-readable) and
`benchmark_reports/benchmark_results.json` (what the Benchmark tab reads via
`GET /benchmark`). Re-run it any time after changing documents, the model,
or the prompt, to check for regressions — that repeatability is the actual
point of the benchmark, not just the one-time number.

If you'd rather not put secrets in a plain file that might get committed to
git, `.env` is already listed in `.gitignore`, and `.env.example` is a safe
template to check in instead.

## Adding your own documents

Drop any `.pdf`, `.txt`, `.md`, or `.rst` file into `data/` (turbine corpus)
or `data_docassistant/` (documentation-assistant corpus). The index
auto-detects when the corpus has changed (by fingerprinting filenames,
sizes, and modification times) and rebuilds automatically on the next
server restart or `benchmark.py` run — you don't need to manually delete
`backend/.index/` or remember to call `/ingest` unless you want to force a
rebuild without restarting the server. PDFs are chunked page-by-page so
citations point to a real page number.

## Demo-day robustness

This was built assuming you might be demoing on an unfamiliar network with
no time to debug live. Three layers of fallback:

1. **Embedding backend defaults to `tfidf`** — no Hugging Face download, no
   internet dependency for retrieval at all.
2. **If the LLM call fails** (bad key, rate limit, no internet), the backend
   automatically falls back to returning the best-matching passage directly,
   clearly labeled, instead of crashing the request. Controlled by
   `FALLBACK_TO_EXTRACTIVE=true` (default). This applies to the chat and
   doc-assistant endpoints; the benchmark script instead marks the baseline
   as "skipped" when running in mock mode, since a benchmark result is only
   meaningful if it reflects a real comparison.
3. **`LLM_PROVIDER=mock`** — set this to skip the LLM entirely and run in
   pure extractive mode. Useful as a guaranteed-to-work rehearsal mode, or as
   your actual demo mode if you'd rather not depend on a live API call in
   front of an audience at all.

Before you go: run through the exact questions/topics you plan to ask, once
with your real provider, and confirm the answers and citations look right.
If you're worried about venue wifi, test with `LLM_PROVIDER=mock` as your
safety net and be ready to switch `LLM_PROVIDER` back if their network is
fine.

## What's deliberately out of scope (say this out loud in the interview)

One thing was scoped out on purpose:

- **Paper -> recreate code -> compare to reference** (the posting's
  "unsteady background flow" example). This is the most technically
  demanding item on their list — it requires an unambiguous enough paper,
  a trustworthy reference implementation, and ideally an aeroelasticity
  specialist checking that a numerically close result is also physically
  correct for the right reasons. Worth naming as "what I'd tackle with more
  time and the right domain reviewer," rather than attempting a rushed,
  possibly misleading version of it.

Being upfront that this uses public data as a stand-in for their proprietary
turbine data sheets and BHawC — and that this one item wasn't attempted
given the timeline — is a stronger position than overclaiming.

## Project structure

```
turbine-rag/
├── backend/
│   ├── main.py              FastAPI app: chat, doc-assistant, benchmark endpoints
│   ├── rag_store.py         chunking, FAISS indexing, retrieval (shared by both corpora)
│   ├── embeddings.py        tfidf (default) / e5 embedding backends
│   ├── generation.py        LLM calls: Q&A, doc generation, no-retrieval baseline
│   ├── benchmark.py         RAG vs. baseline benchmark suite (run from terminal)
│   ├── .env                 your API key goes here (gitignored)
│   ├── .env.example         safe template for .env
│   └── requirements.txt
├── data/                     PoC 1 corpus: public turbine data (indexed on startup)
├── data_docassistant/        PoC 2 corpus: real OpenFAST docs (indexed on startup)
├── deliverables/
│   ├── prioritized-ai-use-cases.md
│   └── limitations-and-validation-rules.md
├── benchmark_reports/        generated by `python benchmark.py` (not committed)
└── frontend/
    └── index.html            single-file UI: Chat / Doc Assistant / Benchmark tabs
```
