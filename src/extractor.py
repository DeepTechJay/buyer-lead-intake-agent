"""
Step 1 of the agent: turn a buyer's free-text message into a structured
BuyerProfile via an LLM call, with a heuristic guardrail pass first.
"""
from __future__ import annotations

import json
import logging

from .guardrails import scan_for_injection
from .llm_client import LLMClient
from .mls_store import KNOWN_NEIGHBORHOODS, KNOWN_PROPERTY_TYPES
from .models import BuyerProfile
from .prompts import EXTRACTOR_SYSTEM_PROMPT, EXTRACTOR_USER_TEMPLATE

logger = logging.getLogger(__name__)


def extract_profile(
    lead_id: str,
    buyer_name: str,
    channel: str,
    message: str,
    llm: LLMClient,
) -> BuyerProfile:
    heuristic_hits = scan_for_injection(message)

    system = EXTRACTOR_SYSTEM_PROMPT.format(
        neighborhoods=", ".join(KNOWN_NEIGHBORHOODS),
        property_types=", ".join(KNOWN_PROPERTY_TYPES),
    )
    user = EXTRACTOR_USER_TEMPLATE.format(
        neighborhoods=", ".join(KNOWN_NEIGHBORHOODS),
        property_types=", ".join(KNOWN_PROPERTY_TYPES),
        lead_id=lead_id,
        buyer_name=buyer_name,
        channel=channel,
        message=message,
    )

    raw = llm.complete_json(system=system, user=user, tag=f"extract:{lead_id}")

    try:
        data = json.loads(raw) if isinstance(raw, str) else raw
    except json.JSONDecodeError:
        logger.error("extractor returned invalid JSON for %s: %r", lead_id, raw)
        raise

    data["lead_id"] = lead_id
    data.setdefault("buyer_name", buyer_name)

    # Belt-and-suspenders: merge heuristic detection with whatever the LLM
    # itself flagged, so a heuristic hit can never be silently dropped even
    # if the model's own self-report misses it.
    flags = set(data.get("security_flags", []))
    if heuristic_hits:
        flags.add("prompt_injection_attempt")
    data["security_flags"] = sorted(flags)

    profile = BuyerProfile.model_validate(data)
    return profile
