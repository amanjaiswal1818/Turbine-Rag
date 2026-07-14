# Prioritized AI use cases — load engineering / aeroelasticity team

Written to mirror the internship posting's requested deliverable: "a
prioritized list of AI use cases for the team, with estimation of the value
added, faisability, risks, limits and prerequisites of validation." Framed
around what this demo project actually surfaced while building it, not as a
generic AI-adoption list.

Each use case is rated on a simple High / Medium / Low scale across value,
feasibility, and risk, plus what would need to be true before it could be
trusted in production.

---

## 1. Turbine documentation chatbot (built as this demo's PoC 1)

- **Value: High** — turns scattered PDFs/data sheets into a single
  queryable interface with traceable answers, reducing time spent manually
  searching documentation.
- **Feasibility: High** — the architecture (chunk → embed → retrieve →
  generate with enforced citations) is proven and works on both offline
  (TF-IDF) and neural (e5) embeddings, so it can start on a restricted
  internal network and be upgraded later.
- **Risk: Low-Medium** — main risk is retrieval quality on a much larger,
  messier internal corpus (scanned PDFs, inconsistent formatting) rather
  than the architecture itself.
- **Validation prerequisite:** a held-out question set with known-correct
  answers (as built in this demo's benchmark suite) run before any team
  relies on it, plus periodic re-checks as documents are added.

## 2. Aeroelastic-code documentation assistant (built as this demo's PoC 2, on OpenFAST as a BHawC stand-in)

- **Value: Medium-High** — internal codebases like BHawC accumulate tribal
  knowledge that isn't always written down; auto-drafting structured module
  documentation from release notes and source comments gives engineers a
  first draft to correct rather than starting from a blank page.
- **Feasibility: Medium** — works well on well-commented, well-documented
  release notes (as demonstrated here); feasibility drops if the internal
  code has inconsistent or missing comments, since the model can only
  document what's actually written somewhere.
- **Risk: Medium** — a wrong or incomplete auto-generated doc that isn't
  clearly marked as a draft could be mistaken for verified documentation.
- **Validation prerequisite:** every generated doc must carry a visible
  "AI-drafted, not yet reviewed" label until a domain engineer signs off,
  and the tool should always show which source chunks it drew from (as
  implemented here) so a reviewer can spot-check quickly.

## 3. Benchmarking / hallucination-rate monitoring (built as this demo's benchmark suite)

- **Value: High** — this is less a single-use chatbot feature and more an
  ongoing safety practice: a small, versioned set of known-answer questions
  that gets re-run whenever the underlying model, prompt, or document set
  changes, to catch silent quality regressions.
- **Feasibility: High** — cheap to run (a few dozen API calls), and the
  method generalizes to any of the other use cases on this list.
- **Risk: Low** — the main risk is complacency, i.e. treating a passing
  benchmark as a permanent guarantee rather than a point-in-time check.
- **Validation prerequisite:** the test question set should be maintained
  by someone with domain knowledge (not just the person who built the
  chatbot), and re-run on a schedule, not just once at launch.

## 4. Code-generation support for repetitive analysis scripts

- **Value: Medium** — engineers already write ad hoc scripts to post-process
  simulation output (plotting, comparing runs, unit conversions); an
  assistant that drafts these from a natural-language description could
  save time on the boilerplate parts.
- **Feasibility: Medium** — works well for generic data-wrangling code;
  much less reliable for anything touching the actual physics/engineering
  logic, where subtle errors are hard to catch by eye.
- **Risk: Medium-High** — a plausible-looking but subtly wrong calculation
  script is more dangerous than an obviously broken one, because it's more
  likely to be trusted without close review.
- **Validation prerequisite:** should be scoped explicitly to
  non-engineering-critical code (data loading, plotting, formatting) unless
  paired with the same kind of retrieval-grounding and citation approach
  used in this demo, so generated code is traceable to a known-correct
  reference implementation rather than the model's general training data.

## 5. AI-vs-traditional-calculation comparison workflow (the posting's "unsteady background flow" example)

- **Value: Medium-High, but conditional** — genuinely interesting if it
  works, since it tests whether an LLM can translate a scientific paper's
  equations into working code — but only valuable if the comparison is done
  rigorously (matching physical assumptions, not just matching final
  numbers by coincidence).
- **Feasibility: Low-Medium** — this is the most technically demanding item
  on this list; it requires the paper's math to be unambiguous enough for
  code generation, and a trustworthy reference implementation to compare
  against (OpenFAST, in the public analog used for this demo).
- **Risk: High** — easy to get a numerically "close enough" result for the
  wrong physical reasons, which could be more misleading than an obviously
  wrong result.
- **Validation prerequisite:** any such comparison needs sign-off from an
  aeroelasticity specialist on both the code's assumptions and the
  reference case parameters — this is not something to automate end-to-end
  without a domain expert in the loop.

## Cases where AI is not (yet) the right tool

- **Certified/regulatory load calculations** — anywhere a result feeds into
  a certification or safety case, the traceability bar is much higher than
  "cites a document" — full reproducibility and sign-off chains matter more
  than speed. AI assistance should stay firmly in the "drafting and
  cross-checking" role here, never the final calculation.
- **Anything requiring guaranteed numerical precision** — LLM-generated
  code or figures should always be treated as a first draft to verify
  against a trusted solver, not a replacement for one.
