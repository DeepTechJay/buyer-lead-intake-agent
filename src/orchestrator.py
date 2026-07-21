"""
LeadIntakeAgent: chains guardrails -> extraction -> matching -> brief
writing for one inquiry, and renders the result.

This module is intentionally the only place that knows the full pipeline
shape, so the control flow (what runs, in what order, with what fallback
behavior) is readable in one spot rather than smeared across steps.
"""
from __future__ import annotations

import logging

from .brief_writer import write_brief_narrative
from .extractor import extract_profile
from .llm_client import LLMClient
from .matcher import find_matches
from .mls_store import Listing
from .models import LeadBrief

logger = logging.getLogger(__name__)


class LeadIntakeAgent:
    def __init__(self, listings: list[Listing], llm: LLMClient):
        self.listings = listings
        self.llm = llm

    def process(self, lead: dict) -> LeadBrief:
        lead_id = lead["lead_id"]
        logger.info("Processing %s", lead_id)

        # Stage 1: extract structured intent (LLM call #1 + guardrail scan)
        profile = extract_profile(
            lead_id=lead_id,
            buyer_name=lead["buyer_name"],
            channel=lead.get("channel", "unknown"),
            message=lead["message"],
            llm=self.llm,
        )

        # Stage 2: deterministic matching against MLS data (no LLM)
        match_result = find_matches(self.listings, profile)

        # Stage 3: narrative generation (LLM call #2), grounded in stage 2's
        # output only
        narrative = write_brief_narrative(profile, match_result, self.llm)

        blurbs = narrative.get("match_blurbs", {})
        for m in match_result.matches:
            m.blurb = blurbs.get(m.listing_id)

        realtor_notes = list(narrative.get("realtor_notes", []))

        # Belt-and-suspenders: make sure security flags and missing/out-of-scope
        # items always reach the realtor even if the narrative step under-reports them.
        for flag in profile.security_flags:
            note = f"SECURITY: this inquiry triggered a '{flag}' flag during intake."
            if not any(flag in n for n in realtor_notes):
                realtor_notes.insert(0, note)
        for item in profile.out_of_scope_requests:
            note = f"Buyer asked for something outside this agent's scope: {item}. Needs a human response."
            if note not in realtor_notes:
                realtor_notes.append(note)
        for item in profile.missing_info:
            note = f"Not specified by buyer: {item}."
            if not any(item in n for n in realtor_notes):
                realtor_notes.append(note)

        brief = LeadBrief(
            lead_id=lead_id,
            buyer_name=lead["buyer_name"],
            contact_email=lead.get("buyer_email") or None,
            contact_phone=lead.get("buyer_phone") or None,
            channel=lead.get("channel", "unknown"),
            received_at=lead.get("received_at", ""),
            buyer_summary=narrative.get("buyer_summary", profile.summary),
            profile=profile,
            top_matches=match_result.matches,
            no_match_reason=match_result.no_match_reason,
            realtor_notes=realtor_notes,
            suggested_next_action=narrative.get("suggested_next_action", "Review manually."),
            security_flags=profile.security_flags,
        )

        return brief
