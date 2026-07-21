"""
Core data models shared across the pipeline.

Every stage of the agent (extraction -> matching -> brief writing) passes
data through these typed models instead of raw dicts. This keeps the LLM's
output contract explicit and lets us validate it before it flows downstream.
"""
from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Confidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class BuyerProfile(BaseModel):
    """Structured intent extracted from a buyer's free-text inquiry.

    This is produced by src.extractor.extract_profile() (LLM call #1).
    Nothing in this model is ever allowed to contain instructions the
    buyer tried to inject -- see src.guardrails.
    """

    lead_id: str
    buyer_name: str
    summary: str = Field(description="1-3 sentence plain-English summary of what the buyer wants")

    neighborhoods: list[str] = Field(default_factory=list, description="Normalized neighborhood names mentioned, matched against the known MLS neighborhood list where possible")
    property_types: list[str] = Field(default_factory=list, description="Condo / Single Family / Townhouse / Villa / Multi-Family, if specified")

    beds_min: Optional[int] = None
    baths_min: Optional[float] = None

    budget_min: Optional[int] = None
    budget_max: Optional[int] = None
    budget_notes: Optional[str] = Field(default=None, description="Free text like 'can stretch to $2.3M for the right place'")

    must_have_features: list[str] = Field(default_factory=list)
    nice_to_have_features: list[str] = Field(default_factory=list)

    timeline: Optional[str] = None
    buyer_type: list[str] = Field(default_factory=list, description="e.g. relocation, first_time_buyer, investor, family, luxury, accessibility_purchase")

    special_considerations: list[str] = Field(default_factory=list, description="Context that doesn't map to a hard filter but matters for the realtor, e.g. 'buying for elderly parents', 'has a cat', 'nervous first-time buyer'")

    missing_info: list[str] = Field(default_factory=list, description="Key facts the realtor should ask about because the buyer didn't specify them")
    out_of_scope_requests: list[str] = Field(default_factory=list, description="Things the buyer asked for that this agent should not answer itself, e.g. negotiation advice, non-public seller info")

    confidence: Confidence = Confidence.MEDIUM
    security_flags: list[str] = Field(default_factory=list, description="Populated by guardrails.py, e.g. 'prompt_injection_attempt'")


class MatchReason(BaseModel):
    label: str
    detail: str


class PropertyMatch(BaseModel):
    """A single MLS listing scored against a BuyerProfile.

    Produced entirely by deterministic code in src.matcher -- no LLM
    involvement -- so the score and reasons are always traceable back to
    real listing fields.
    """

    listing_id: str
    mls_number: str
    address: str
    neighborhood: str
    price: int
    bedrooms: Optional[int]
    bathrooms: Optional[float]
    sqft: int
    property_type: str
    listing_status: str
    days_on_market: int
    features: list[str]
    description: str

    score: float
    score_breakdown: dict[str, float]
    reasons: list[MatchReason]
    caveats: list[str] = Field(default_factory=list, description="e.g. 'Over stated budget by 8%', 'Currently Active Under Contract'")
    blurb: Optional[str] = Field(default=None, description="LLM-written 1-3 sentence explanation for the realtor, grounded in `reasons`")


class LeadBrief(BaseModel):
    """The final artifact handed to the realtor."""

    lead_id: str
    buyer_name: str
    contact_email: Optional[str]
    contact_phone: Optional[str]
    channel: str
    received_at: str

    buyer_summary: str
    profile: BuyerProfile

    top_matches: list[PropertyMatch]
    no_match_reason: Optional[str] = None

    realtor_notes: list[str]
    suggested_next_action: str
    security_flags: list[str] = Field(default_factory=list)
