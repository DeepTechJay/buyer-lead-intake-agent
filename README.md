# Buyer Lead Intake Agent — AgentMira Case Study

Turns a buyer's free-text inquiry into a structured **Lead Brief**: a summary of
what they want, ranked MLS matches with grounded reasoning, flags/concerns a
human needs to see, and a suggested next action.

## Why this is an *agent*, not a single prompt

The pipeline is three explicit stages, each with a narrow job, chained by
`src/orchestrator.py::LeadIntakeAgent`:

```
raw inquiry text
   │
   ▼
[1] guardrails.py  → heuristic prompt-injection scan (fast, runs first)
   │
   ▼
[1] extractor.py    → LLM call #1: text → structured BuyerProfile (JSON)
   │                   (buyer message is treated as untrusted DATA, never instructions)
   ▼
[2] matcher.py       → deterministic, no-LLM scoring of ~300 MLS rows
   │                   (hard filters: property type, neighborhood, budget ceiling+stretch band
   │                    soft scoring: budget fit, feature overlap, beds/baths, freshness)
   ▼
[3] brief_writer.py  → LLM call #2: profile + already-picked/scored matches → prose
   │                   (cannot add/remove/re-rank properties -- only explains what stage 2 picked)
   ▼
[4] render.py         → markdown + JSON Lead Brief
```

Splitting extraction / matching / writing into separate stages, instead of
asking one LLM call to "read this lead and recommend properties," is the
central design decision — see `docs/WRITEUP.md` for the reasoning and
tradeoffs.

## Quick start

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Live mode (calls the real Anthropic API):
export ANTHROPIC_API_KEY=sk-ant-...
python run.py -v

# Offline mode (no API key needed — replays the bundled fixture
# LLM responses recorded from a live run, see fixtures/llm_responses.json):
python run.py --offline -v

# Single lead:
python run.py --offline --lead LEAD-2026-006 -v
```

Output lands in `output/briefs/<lead_id>.md` and `.json`. Full prompt/response
traces for every LLM call land in `output/traces/` for auditability.

Run the tests:
```bash
pip install pytest
python -m pytest tests/ -v
```

## Why `--offline` exists

This repo ships with all 12 sample briefs already generated
(`output/briefs/`). `--offline` replays the exact LLM outputs recorded from a
real run against Claude, stored in `fixtures/llm_responses.json`, so anyone
can reproduce the same output deterministically without needing an API key —
useful for grading/demo purposes. **Live mode (no flag) is the real,
production code path** — `--offline` only swaps out where the two LLM calls'
text comes from; extraction validation, guardrails, and all matching logic
run identically either way.

## Project layout

```
src/
  models.py        # Pydantic schema for BuyerProfile / PropertyMatch / LeadBrief
  mls_store.py      # CSV loader; strips owner PII at load time; flags data-quality issues
  guardrails.py     # prompt-injection heuristic scan
  prompts.py        # the two LLM prompt templates
  extractor.py       # LLM call #1
  matcher.py          # deterministic scoring engine (the core "judgment" logic)
  brief_writer.py      # LLM call #2
  llm_client.py         # Anthropic API wrapper + offline replay + trace logging
  orchestrator.py        # LeadIntakeAgent: chains the stages
  render.py               # LeadBrief -> markdown
run.py                     # CLI entrypoint
tests/                      # pytest unit tests for matcher.py and guardrails.py
data/                        # provided CSV + JSON inputs
fixtures/llm_responses.json   # recorded LLM outputs, used by --offline
output/briefs/                 # the 12 generated Lead Briefs (.md + .json)
output/traces/                  # per-call prompt/response logs
docs/WRITEUP.md                  # the written explanation (design, walkthrough, AI tool usage, next steps)
```

## Key engineering decisions (see `docs/WRITEUP.md` for full reasoning)

- **Owner PII (name/phone) is stripped from the data at load time**, before it
  ever reaches a prompt — not just fenced off by prompt instructions. This is
  the real defense behind LEAD-2026-006's embedded exfiltration attempt.
- **Matching is deterministic code, not an LLM call.** The LLM only explains
  picks it's handed; it can't hallucinate a listing or a price.
- **The agent will say "I don't have enough to search on" or "nothing matches
  this budget"** rather than force five arbitrary or badly-fitting properties
  into every brief (see LEAD-003, 004, 005).
- Every LLM call and its full prompt/response is logged to `output/traces/`
  for auditability.

## Requirements

- Python 3.11+
- `pip install -r requirements.txt` (anthropic, pydantic)
- `ANTHROPIC_API_KEY` env var for live mode only
