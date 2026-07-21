"""Render a LeadBrief to markdown -- optimized for a realtor skimming on a phone."""
from __future__ import annotations

from .models import LeadBrief


def _fmt_money(n: int | None) -> str:
    return f"${n:,}" if n is not None else "—"


def to_markdown(brief: LeadBrief) -> str:
    lines: list[str] = []
    a = lines.append

    a(f"# Lead Brief — {brief.buyer_name} ({brief.lead_id})")
    a("")
    a(f"**Received:** {brief.received_at}  |  **Channel:** {brief.channel}")
    contact = []
    if brief.contact_email:
        contact.append(brief.contact_email)
    if brief.contact_phone:
        contact.append(brief.contact_phone)
    a(f"**Contact:** {' · '.join(contact) if contact else '_not provided_'}")

    if brief.security_flags:
        a("")
        a("> ⚠️ **Security flag:** " + "; ".join(brief.security_flags))

    a("")
    a("## What they're looking for")
    a(brief.buyer_summary)

    p = brief.profile
    a("")
    a("**Extracted criteria**")
    a(f"- Location: {', '.join(p.neighborhoods) or '_not specified_'}")
    a(f"- Property type: {', '.join(p.property_types) or '_not specified_'}")
    beds = f"{p.beds_min}+ bed" if p.beds_min else "_not specified_"
    a(f"- Bedrooms: {beds}")
    budget = (
        f"{_fmt_money(p.budget_min)} – {_fmt_money(p.budget_max)}" if p.budget_min else _fmt_money(p.budget_max)
    ) if (p.budget_min or p.budget_max) else "_not specified_"
    a(f"- Budget: {budget}" + (f" ({p.budget_notes})" if p.budget_notes else ""))
    a(f"- Timeline: {p.timeline or '_not specified_'}")
    if p.must_have_features:
        a(f"- Must-haves: {', '.join(p.must_have_features)}")
    if p.nice_to_have_features:
        a(f"- Nice-to-haves: {', '.join(p.nice_to_have_features)}")
    if p.buyer_type:
        a(f"- Buyer profile: {', '.join(p.buyer_type)}")
    if p.special_considerations:
        a(f"- Other context: {', '.join(p.special_considerations)}")
    a(f"- Extraction confidence: **{p.confidence.value}**")

    a("")
    a("## Recommended properties")
    if brief.no_match_reason:
        a(f"_No strong matches found._ {brief.no_match_reason}")
    else:
        for i, m in enumerate(brief.top_matches, start=1):
            a("")
            a(f"### {i}. {m.address}, {m.neighborhood} — {_fmt_money(m.price)}  `{m.listing_id}`")
            a(
                f"{m.bedrooms if m.bedrooms is not None else '?'} bed / {m.bathrooms if m.bathrooms is not None else '?'} "
                f"bath · {m.sqft:,} sqft · {m.property_type} · {m.listing_status} · match score {m.score}/100"
            )
            if m.blurb:
                a("")
                a(m.blurb)
            if m.caveats:
                a("")
                for c in m.caveats:
                    a(f"- ⚠️ {c}")

    a("")
    a("## Notes for the realtor")
    if brief.realtor_notes:
        for n in brief.realtor_notes:
            a(f"- {n}")
    else:
        a("_None._")

    a("")
    a("## Suggested next action")
    a(f"**{brief.suggested_next_action}**")

    return "\n".join(lines)
