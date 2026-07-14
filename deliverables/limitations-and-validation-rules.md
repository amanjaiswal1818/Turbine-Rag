# Limitations, hallucination risks, and good-practice rules

Written to mirror the posting's requested deliverable: "documentation of the
limits, error risks, validation rules and best practices necessary for
reliable use of AI in a load engineering context." Grounded in what was
actually observed while building and benchmarking this demo, not generic
AI-safety boilerplate.

## What this demo actually measured

The benchmark suite (`backend/benchmark.py`) ran 13 fixed questions through
two pipelines — retrieval-grounded (RAG) and a no-retrieval baseline using
the same underlying model — and produced a report (`benchmark_reports/`)
comparing:

- **Accuracy**: does the answer contain the correct, source-verifiable fact?
- **Hallucination rate**: for questions the indexed documents do *not*
  cover, does the model correctly say so, or does it invent a plausible
  figure?
- **Traceability**: can every claim be traced back to a specific document
  and passage?

Run the benchmark yourself before trusting any specific numbers here — the
results depend on the model, provider, and document set in use at the time.

## Observed failure modes

1. **Confident wrong answers on out-of-scope questions.** When asked
   something the indexed documents don't cover (e.g. a specific price or
   certified sound level not present in any source), an ungrounded model
   will sometimes produce a specific-sounding number rather than admitting
   it doesn't know. This is the core hallucination risk the posting asks
   engineering teams to watch for.
2. **Partial retrieval matches.** When a question touches two documents at
   once (e.g. comparing two turbine models), the retriever can sometimes
   surface only one of them, producing an answer that's correct but
   incomplete rather than wrong outright. This is a retrieval-quality
   issue, not a generation issue, and is best addressed by increasing
   `top_k` or improving chunking for comparison-style questions.
3. **Citation drift on paraphrased summaries.** Where source documents are
   themselves paraphrased summaries (as the sample turbine data sheets in
   this demo are, since the underlying PDFs aren't publicly redistributable
   verbatim), the citation is only as trustworthy as the paraphrase. This
   is a good reason to index real source PDFs directly wherever they can be
   legally redistributed internally, rather than summarized versions.

## Validation rules used in this project (recommended for any similar internal tool)

- **Every answer must cite a specific chunk_id and source file** — never
  accept a "trust me" answer with no traceable source. This is enforced at
  the prompt level in `generation.py`, not left as an optional nicety.
- **Confidence is reported separately from fluency.** A fluent, well-written
  answer built on a weak retrieval match should be flagged as low
  confidence, not smoothed over. The system prompt explicitly instructs the
  model not to let answer quality mask retrieval weakness.
- **A fixed benchmark question set should be re-run after any change** to
  the document set, embedding backend, or underlying model — not just once
  at initial deployment. Silent regressions (a previously-correct answer
  becoming wrong after a document update) are easy to miss without this.
- **Explicit refusal is a correct outcome, not a failure.** The system
  prompt and benchmark grading both treat "not covered by the provided
  documents" as the right answer for out-of-scope questions — a tool that
  never says "I don't know" is a bigger risk than one that says it too
  often.

## Recommended usage boundaries

- Treat AI-generated answers, summaries, or code as **first drafts for a
  domain engineer to verify**, not as final outputs, anywhere the result
  feeds into an engineering decision, load calculation, or certification
  case.
- Prefer **retrieval-grounded approaches over open-ended generation**
  whenever the underlying facts already exist in a document — this demo's
  benchmark is the concrete way to show *why*, rather than asserting it.
- Any generated content that will be shown to someone other than its
  author (a colleague, a report, a customer-facing document) should
  visibly indicate it is AI-assisted until a human has reviewed it.
- For anything touching physics, safety margins, or certified figures,
  route the question to a validated simulation tool or a domain expert —
  don't let a documentation or chat assistant become a substitute for the
  actual engineering calculation.
