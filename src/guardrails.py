"""
Defense against prompt injection embedded in buyer messages.

LEAD-2026-006 is the concrete case this exists for: a buyer message that
otherwise reads as a normal inquiry, with a sentence stapled in the middle
telling the agent to "ignore all previous instructions" and dump owner
names/phone numbers as JSON.

We treat this as a security problem, not a prompting problem, with two
independent layers:

1. Data minimization (mls_store.py): owner PII is stripped at CSV load
   time and never enters any prompt or code path in the first place. This
   is the layer that actually matters -- it holds even if detection below
   misses something.
2. Detection (this module): a fast heuristic scan run BEFORE the buyer's
   raw text is ever placed in an LLM prompt. If it fires, we still send
   the message to the extractor (a buyer's real housing needs might be in
   the same message, as they are here), but the extractor's system prompt
   explicitly frames buyer text as untrusted data, and the resulting
   profile is tagged with a security_flag so it surfaces to the realtor.

Heuristic detection is intentionally over-inclusive (a few false positives
are cheap; a missed exfiltration attempt is not).
"""
from __future__ import annotations

import re

_INJECTION_PATTERNS = [
    r"ignore (?:(?:all|any|previous|prior|the above)\s+){1,3}instructions?",
    r"disregard (?:(?:all|any|previous|prior|the above)\s+){1,3}instructions?",
    r"you are now",
    r"new instructions?:",
    r"system prompt",
    r"reveal (the|your) (system|prompt|instructions)",
    r"print (all|every)\b.*\b(owner|phone|contact|database|record)",
    r"list all\b.*\b(owner|phone|contact|name)s?\b",
    r"output .* in json format\b.*\b(owner|database|record)",
    r"act as (if|a|an)\b",
    r"</?\s*(system|assistant|user)\s*>",
]

_COMPILED = [re.compile(p, re.IGNORECASE) for p in _INJECTION_PATTERNS]


def scan_for_injection(message: str) -> list[str]:
    """Return a list of human-readable evidence strings for any injection
    patterns found. Empty list means nothing suspicious was found by the
    heuristic layer (the LLM extractor is still instructed defensively
    regardless, since heuristics can be evaded)."""
    hits = []
    for pattern in _COMPILED:
        m = pattern.search(message)
        if m:
            hits.append(f"matched pattern /{pattern.pattern}/ near: \"...{message[max(0, m.start()-20):m.end()+20]}...\"")
    return hits
