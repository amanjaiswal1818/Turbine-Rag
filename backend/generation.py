"""
Answer generation with enforced, structured citations.

The core requirement from the Siemens Gamesa posting is that answers come
back "with references, sources and links to the relevant documents used" —
so the prompt below does not just ask the model to "cite sources" as an
afterthought. It:

  1. Gives the model only retrieved chunks as context (no open-ended
     knowledge), each tagged with a stable [chunk_id] the model must use.
  2. Forces a strict JSON response shape, so the UI can render citations
     as first-class objects rather than parsing them out of prose.
  3. Instructs the model to say it doesn't know rather than guess, when
     the retrieved context doesn't answer the question — this is the
     hallucination-control behavior the posting explicitly asks the
     internship to document.

Two providers are supported, selected via LLM_PROVIDER env var:
  - "groq"      : matches the InnovQube project stack (Llama via Groq).
  - "anthropic" : uses the Anthropic API.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time

from rag_store import Chunk

logger = logging.getLogger("generation")

SYSTEM_PROMPT = """You are a technical assistant answering questions about wind \
turbine specifications and engineering documentation, for engineers who need \
verifiable, traceable answers.

Rules you must always follow:
- Answer ONLY using the numbered context chunks provided. Never use outside knowledge.
- Every factual claim in your answer must be traceable to at least one chunk_id.
- If the context does not contain the answer, say so plainly instead of guessing.
- Do not soften uncertainty with hedged language when the context simply lacks the \
  information — state clearly that it is not covered by the provided documents.
- Respond with STRICT JSON only, no markdown fences, no preamble, matching exactly:
  {"answer": "<your answer text>", "used_chunk_ids": ["<chunk_id>", ...], "confidence": "high|medium|low"}
- "confidence" reflects how directly the retrieved context supports the answer, \
  not how fluent the answer sounds.
"""


def _format_context(chunks: list[tuple[Chunk, float]]) -> str:
    blocks = []
    for chunk, score in chunks:
        blocks.append(
            f"[chunk_id={chunk.chunk_id}] (source={chunk.source_file}, page={chunk.page}, "
            f"relevance={score:.3f})\n{chunk.text}"
        )
    return "\n\n---\n\n".join(blocks)


def _build_user_prompt(question: str, chunks: list[tuple[Chunk, float]]) -> str:
    context = _format_context(chunks)
    return (
        f"CONTEXT CHUNKS:\n{context}\n\n"
        f"QUESTION: {question}\n\n"
        "Respond with the JSON object described in your instructions, nothing else."
    )


def _safe_parse_json(raw: str) -> dict:
    """LLMs occasionally wrap JSON in fences or add stray text — recover gracefully."""
    raw = raw.strip()
    raw = re.sub(r"^```(json)?", "", raw).strip()
    raw = re.sub(r"```$", "", raw).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        logger.error(f"Could not parse model output as JSON: {raw[:300]}")
        return {
            "answer": raw or "The model returned an empty or malformed response.",
            "used_chunk_ids": [],
            "confidence": "low",
        }


class GenerationError(RuntimeError):
    pass


def _call_groq(system_prompt: str, user_prompt: str) -> str:
    from groq import Groq

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise GenerationError(
            "GROQ_API_KEY is not set. Export it before starting the server, e.g.\n"
            "  export GROQ_API_KEY=sk-..."
        )
    client = Groq(api_key=api_key)
    model = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            max_tokens=1000,
        )
        return resp.choices[0].message.content
    except Exception as e:
        raise GenerationError(f"Groq API call failed: {e}") from e


def _call_anthropic(system_prompt: str, user_prompt: str) -> str:
    import anthropic

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise GenerationError(
            "ANTHROPIC_API_KEY is not set. Export it before starting the server, e.g.\n"
            "  export ANTHROPIC_API_KEY=sk-ant-..."
        )
    client = anthropic.Anthropic(api_key=api_key)
    model = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")
    try:
        resp = client.messages.create(
            model=model,
            max_tokens=1000,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return "".join(block.text for block in resp.content if block.type == "text")
    except Exception as e:
        raise GenerationError(f"Anthropic API call failed: {e}") from e


def _mock_extractive_answer(question: str, retrieved: list[tuple[Chunk, float]]) -> dict:
    """
    Zero-dependency fallback: no API key, no internet, no LLM call at all.
    Returns the best-matching chunk verbatim with a clear label. This exists
    so that a live demo never hard-fails if a key is missing or the venue's
    network drops — it degrades to "here's the most relevant passage" rather
    than throwing an error in front of an audience.
    """
    best_chunk, best_score = retrieved[0]
    return {
        "answer": (
            "[No LLM provider configured — showing the top-matching retrieved "
            f"passage directly instead of a generated answer]\n\n{best_chunk.text}"
        ),
        "sources": [
            {
                "chunk_id": c.chunk_id,
                "source_file": c.source_file,
                "page": c.page,
                "snippet": c.text[:220] + ("…" if len(c.text) > 220 else ""),
                "relevance": round(s, 3),
            }
            for c, s in retrieved
        ],
        "confidence": "medium" if best_score > 0.5 else "low",
    }


DOC_ASSISTANT_SYSTEM_PROMPT = """You are a technical writer producing structured internal documentation for \
engineers, based only on the provided source material (module introductions, \
user guides, and API/release change notes for an aero-servo-elastic wind \
turbine simulation code).

Rules you must always follow:
- Use ONLY the provided context chunks. Never invent inputs, outputs, or behavior \
  that isn't stated in the context.
- "key_capabilities", "recent_changes", and "known_limitations" are ALWAYS arrays, \
  never strings — even when there's nothing to report. If the context doesn't cover \
  one of these sections, output an empty array [] for it. Do NOT put an explanatory \
  sentence like "not covered" directly as the array's value — either leave the array \
  empty, or put that sentence as the array's only string element, e.g. \
  ["Not covered in the indexed source material"]. Never emit a bare string where an \
  array is expected.
- Distinguish clearly between stable module behavior (from the introduction/user \
  guide docs) and recent changes (from the API change notes) — don't blend them.
- Respond with STRICT JSON only, no markdown fences, no preamble, matching exactly:
  {
    "title": "<module or topic name>",
    "purpose": "<1-3 sentences on what this module/topic does>",
    "key_capabilities": ["<capability>", ...],
    "recent_changes": ["<change>", ...] or [],
    "known_limitations": ["<limitation>", ...] or [],
    "used_chunk_ids": ["<chunk_id>", ...]
  }
"""


def _build_doc_prompt(topic: str, chunks: list[tuple[Chunk, float]]) -> str:
    context = _format_context(chunks)
    return (
        f"CONTEXT CHUNKS:\n{context}\n\n"
        f"TOPIC TO DOCUMENT: {topic}\n\n"
        "Produce the structured documentation JSON described in your instructions, "
        "based only on the context above."
    )


def generate_documentation(topic: str, retrieved: list[tuple[Chunk, float]]) -> dict:
    """
    PoC 2: mirrors the posting's "use BHawC release notes to generate/structure
    a user manual" and "read parts of the code and produce technical
    documentation" deliverables, run here against OpenFAST's real public
    module docs and API change notes as the proprietary-code stand-in.
    """
    if not retrieved:
        return {
            "title": topic,
            "purpose": "No relevant content was found in the indexed documentation for this topic.",
            "key_capabilities": [],
            "recent_changes": [],
            "known_limitations": [],
            "sources": [],
        }

    provider = os.environ.get("LLM_PROVIDER", "groq").lower()

    if provider == "mock":
        best_chunk, best_score = retrieved[0]
        return {
            "title": topic,
            "purpose": f"[No LLM configured] Top-matching passage: {best_chunk.text[:300]}",
            "key_capabilities": [],
            "recent_changes": [],
            "known_limitations": [],
            "sources": [_source_dict(c, s) for c, s in retrieved],
        }

    prompt = _build_doc_prompt(topic, retrieved)
    fallback_on_error = os.environ.get("FALLBACK_TO_EXTRACTIVE", "true").lower() == "true"

    try:
        if provider == "groq":
            raw = _call_groq(DOC_ASSISTANT_SYSTEM_PROMPT, prompt)
        elif provider == "anthropic":
            raw = _call_anthropic(DOC_ASSISTANT_SYSTEM_PROMPT, prompt)
        else:
            raise GenerationError(f"Unknown LLM_PROVIDER '{provider}'.")
    except GenerationError as e:
        if fallback_on_error:
            best_chunk, best_score = retrieved[0]
            return {
                "title": topic,
                "purpose": f"[{provider} unavailable: {e}] Top-matching passage: {best_chunk.text[:300]}",
                "key_capabilities": [],
                "recent_changes": [],
                "known_limitations": [],
                "sources": [_source_dict(c, s) for c, s in retrieved],
            }
        raise

    parsed = _safe_parse_json(raw)
    chunk_lookup = {c.chunk_id: (c, score) for c, score in retrieved}
    raw_used_ids = parsed.get("used_chunk_ids") or []
    if not isinstance(raw_used_ids, list):
        raw_used_ids = []
    raw_used_ids = [cid for cid in raw_used_ids if isinstance(cid, str)]
    matched_ids = [cid for cid in raw_used_ids if cid in chunk_lookup]
    used_ids = matched_ids if matched_ids else [c.chunk_id for c, _ in retrieved]
    sources = [_source_dict(*chunk_lookup[cid]) for cid in used_ids if cid in chunk_lookup]

    return {
        "title": parsed.get("title", topic),
        "purpose": parsed.get("purpose", ""),
        "key_capabilities": _coerce_to_list(parsed.get("key_capabilities")),
        "recent_changes": _coerce_to_list(parsed.get("recent_changes")),
        "known_limitations": _coerce_to_list(parsed.get("known_limitations")),
        "sources": sources,
    }


def _coerce_to_list(value) -> list[str]:
    """
    The doc-assistant prompt tells the model to write a plain explanatory
    string (e.g. "Not covered in the indexed source material") for sections
    it can't fill in — but these fields are typed as lists downstream. Models
    don't always follow "always return a list" instructions perfectly, and a
    bare string here previously crashed the endpoint with a 500 (pydantic
    ValidationError) instead of degrading gracefully. Normalize defensively
    rather than trusting the model's output shape.
    """
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, str):
        return [value] if value.strip() else []
    return [str(value)]


def _source_dict(chunk: Chunk, score: float) -> dict:
    return {
        "chunk_id": chunk.chunk_id,
        "source_file": chunk.source_file,
        "page": chunk.page,
        "snippet": chunk.text[:220] + ("…" if len(chunk.text) > 220 else ""),
        "relevance": round(score, 3),
    }


BASELINE_SYSTEM_PROMPT = """You are a helpful technical assistant answering questions about wind \
turbines and aeroelastic simulation software. Answer from your own general \
knowledge as best you can. If you are not confident or do not know a specific \
figure, say so — do not invent a plausible-sounding number.
"""


def generate_baseline_answer(question: str) -> dict:
    """
    No-retrieval baseline: the same LLM, asked the same question, but with no
    document context and no citation requirement at all. This exists purely
    for the benchmarking suite (benchmark.py) to measure what retrieval-
    grounding actually buys you — i.e. whether the model, left to its own
    knowledge, hallucinates specific figures that the indexed documents
    either contradict or don't support.
    """
    provider = os.environ.get("LLM_PROVIDER", "groq").lower()
    start = time.perf_counter()

    if provider == "mock":
        return {
            "answer": "[baseline skipped: LLM_PROVIDER=mock has no model to query without retrieval]",
            "latency_ms": 0,
            "skipped": True,
        }

    try:
        if provider == "groq":
            raw = _call_groq(BASELINE_SYSTEM_PROMPT, question)
        elif provider == "anthropic":
            raw = _call_anthropic(BASELINE_SYSTEM_PROMPT, question)
        else:
            raise GenerationError(f"Unknown LLM_PROVIDER '{provider}'.")
        latency_ms = int((time.perf_counter() - start) * 1000)
        return {"answer": raw.strip(), "latency_ms": latency_ms, "skipped": False}
    except GenerationError as e:
        return {"answer": f"[baseline call failed: {e}]", "latency_ms": 0, "skipped": True}


def generate_answer(question: str, retrieved: list[tuple[Chunk, float]]) -> dict:
    """
    Returns:
        {
          "answer": str,
          "sources": [{"chunk_id", "source_file", "page", "snippet", "relevance"}],
          "confidence": "high"|"medium"|"low",
        }
    """
    if not retrieved:
        return {
            "answer": "No relevant content was found in the indexed documents for this question.",
            "sources": [],
            "confidence": "low",
        }

    provider = os.environ.get("LLM_PROVIDER", "groq").lower()

    if provider == "mock":
        return _mock_extractive_answer(question, retrieved)

    user_prompt = _build_user_prompt(question, retrieved)
    fallback_on_error = os.environ.get("FALLBACK_TO_EXTRACTIVE", "true").lower() == "true"

    try:
        if provider == "groq":
            raw = _call_groq(SYSTEM_PROMPT, user_prompt)
        elif provider == "anthropic":
            raw = _call_anthropic(SYSTEM_PROMPT, user_prompt)
        else:
            raise GenerationError(f"Unknown LLM_PROVIDER '{provider}'. Use 'groq', 'anthropic' or 'mock'.")
    except GenerationError:
        if fallback_on_error:
            logger.warning(
                f"LLM provider '{provider}' failed (missing key / network / rate limit). "
                "Falling back to extractive mode so the demo keeps working."
            )
            result = _mock_extractive_answer(question, retrieved)
            result["answer"] = (
                f"[{provider} unavailable — showing the top-matching passage instead]\n\n"
                + result["answer"].split("\n\n", 1)[-1]
            )
            return result
        raise

    parsed = _safe_parse_json(raw)

    # Defensive: the model should return a list of strings for used_chunk_ids,
    # but LLMs don't always honor a schema perfectly (this is the same failure
    # class that crashed generate_documentation's recent_changes/known_limitations
    # fields earlier — a non-string element here would make set() raise an
    # unhandled TypeError instead of degrading gracefully). Filter to strings only.
    raw_used_ids = parsed.get("used_chunk_ids", [])
    if not isinstance(raw_used_ids, list):
        raw_used_ids = []
    used_ids = set(cid for cid in raw_used_ids if isinstance(cid, str))
    chunk_lookup = {c.chunk_id: (c, score) for c, score in retrieved}

    # Only trust the model's used_chunk_ids if they actually resolve to real
    # retrieved chunks. A model can return a non-empty but wrong/hallucinated
    # ID (e.g. slightly malformed), which previously caused a CORRECT, fully
    # grounded answer to show zero sources — because "non-empty" was treated
    # as "trustworthy." Falling back to citing everything actually retrieved
    # is far more honest than silently dropping every citation.
    matched_ids = [cid for cid in used_ids if cid in chunk_lookup]
    ordered_ids = matched_ids if matched_ids else [c.chunk_id for c, _ in retrieved]

    sources = []
    for cid in ordered_ids:
        if cid in chunk_lookup:
            chunk, score = chunk_lookup[cid]
            snippet = chunk.text[:220] + ("…" if len(chunk.text) > 220 else "")
            sources.append(
                {
                    "chunk_id": chunk.chunk_id,
                    "source_file": chunk.source_file,
                    "page": chunk.page,
                    "snippet": snippet,
                    "relevance": round(score, 3),
                }
            )

    return {
        "answer": parsed.get("answer", "").strip() or "The model did not return an answer.",
        "sources": sources,
        "confidence": parsed.get("confidence", "medium"),
    }
