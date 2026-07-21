"""
Step 3 of the agent: turn the buyer profile + deterministically-scored
matches into realtor-facing prose. This LLM call cannot add, remove, or
re-rank properties -- it only explains picks it's given.
"""
from __future__ import annotations

import json
import logging

from .llm_client import LLMClient
from .matcher import MatchResult
from .models import BuyerProfile
from .prompts import BRIEF_WRITER_SYSTEM_PROMPT, BRIEF_WRITER_USER_TEMPLATE

logger = logging.getLogger(__name__)


def write_brief_narrative(
    profile: BuyerProfile,
    match_result: MatchResult,
    llm: LLMClient,
) -> dict:
    matches_payload = [
        {
            "listing_id": m.listing_id,
            "address": m.address,
            "neighborhood": m.neighborhood,
            "price": m.price,
            "bedrooms": m.bedrooms,
            "bathrooms": m.bathrooms,
            "sqft": m.sqft,
            "property_type": m.property_type,
            "listing_status": m.listing_status,
            "features": m.features,
            "score": m.score,
            "reasons": [r.model_dump() for r in m.reasons],
            "caveats": m.caveats,
        }
        for m in match_result.matches
    ]

    user = BRIEF_WRITER_USER_TEMPLATE.format(
        profile_json=json.dumps(profile.model_dump(), indent=2),
        matches_json=json.dumps(matches_payload, indent=2),
        no_match_reason=json.dumps(match_result.no_match_reason),
    )

    raw = llm.complete_json(
        system=BRIEF_WRITER_SYSTEM_PROMPT,
        user=user,
        tag=f"brief:{profile.lead_id}",
    )
    data = json.loads(raw) if isinstance(raw, str) else raw
    return data
