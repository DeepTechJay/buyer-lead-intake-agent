"""
Step 2 of the agent: score every MLS listing against a BuyerProfile.

Deliberately NOT an LLM call. Matching against ~300 structured rows is a
job for code: it's exact, fast, cheap, fully explainable, and it means
the "why is this a match" reasons handed to the brief-writing LLM are
always grounded in real fields rather than something the model could
hallucinate. The LLM step downstream only turns these reasons into prose
-- it cannot change the picks.

Scoring model (0-100):
  - budget fit         35 pts
  - must-have features 30 pts
  - bed/bath fit       15 pts
  - location fit       10 pts
  - nice-to-have feats  5 pts
  - listing freshness   5 pts  (Active status, penalize Pending/UC slightly)
"""
from __future__ import annotations

from dataclasses import dataclass

from .mls_store import Listing
from .models import BuyerProfile, MatchReason, PropertyMatch

TOP_N = 5

# Budget tolerance: how far over budget_max we're still willing to surface
# a listing, clearly flagged as a stretch, rather than showing nothing.
BUDGET_STRETCH_PCT = 0.12

STATUS_WEIGHT = {
    "Active": 1.0,
    "Active Under Contract": 0.5,
    "Pending": 0.0,
}


def _feature_set(listing: Listing) -> set[str]:
    return {f.lower() for f in listing.features}


def _score_budget(listing: Listing, profile: BuyerProfile) -> tuple[float, list[str]]:
    caveats = []
    if profile.budget_max is None:
        # No stated budget -- neutral score, don't penalize or reward.
        return 35.0 * 0.6, caveats

    price = listing.price
    budget_max = profile.budget_max
    budget_min = profile.budget_min or 0

    if price < budget_min:
        # Below stated min isn't inherently bad, mild note only if far below.
        return 35.0, caveats

    if price <= budget_max:
        # Full score, with a slight preference for using more of the budget
        # over being far under it, since "budget up to $2M" listings near
        # $2M tend to better match stated bedroom/pool requirements.
        return 35.0, caveats

    over_pct = (price - budget_max) / budget_max
    if over_pct <= BUDGET_STRETCH_PCT:
        caveats.append(
            f"${price:,} is {over_pct*100:.0f}% over the stated budget of ${budget_max:,} -- a stretch, not a hard match."
        )
        # Linear falloff within the stretch band.
        return 35.0 * (1 - over_pct / BUDGET_STRETCH_PCT), caveats

    return -1.0, caveats  # signals "exclude" to caller


def _score_features(listing: Listing, profile: BuyerProfile) -> tuple[float, float, list[MatchReason], list[str]]:
    have = _feature_set(listing)
    reasons: list[MatchReason] = []
    caveats: list[str] = []

    must = [f for f in profile.must_have_features]
    nice = [f for f in profile.nice_to_have_features]

    must_hits = [f for f in must if f.lower() in have]
    must_misses = [f for f in must if f.lower() not in have]
    nice_hits = [f for f in nice if f.lower() in have]

    must_score = 30.0 * (len(must_hits) / len(must)) if must else 30.0 * 0.6
    nice_score = 5.0 * (len(nice_hits) / len(nice)) if nice else 5.0 * 0.6

    if must_hits:
        reasons.append(MatchReason(
            label="Must-have features matched",
            detail=", ".join(must_hits),
        ))
    if must_misses:
        caveats.append(f"Missing requested feature(s): {', '.join(must_misses)}")
    if nice_hits:
        reasons.append(MatchReason(
            label="Nice-to-have features present",
            detail=", ".join(nice_hits),
        ))

    return must_score, nice_score, reasons, caveats


def _score_beds_baths(listing: Listing, profile: BuyerProfile) -> tuple[float, list[MatchReason], list[str]]:
    reasons = []
    caveats = []
    score = 15.0

    if profile.beds_min is not None:
        if listing.bedrooms is None:
            score -= 7.5
            caveats.append("Bedroom count missing from MLS data for this listing -- verify directly.")
        elif listing.bedrooms < profile.beds_min:
            deficit = profile.beds_min - listing.bedrooms
            score -= min(15.0, deficit * 7.5)
            caveats.append(f"{listing.bedrooms} bed is below the requested {profile.beds_min}+.")
        else:
            reasons.append(MatchReason(
                label="Bedroom count fits",
                detail=f"{listing.bedrooms} bed vs. {profile.beds_min}+ requested",
            ))

    if profile.baths_min is not None and listing.bathrooms is not None:
        if listing.bathrooms < profile.baths_min:
            score -= 3.0

    return max(score, 0.0), reasons, caveats


def _score_location(listing: Listing, profile: BuyerProfile) -> tuple[float, list[MatchReason]]:
    if not profile.neighborhoods:
        return 10.0 * 0.6, []
    if listing.neighborhood in profile.neighborhoods:
        return 10.0, [MatchReason(label="Neighborhood match", detail=listing.neighborhood)]
    return 0.0, []  # only reachable when enforce_location=False (fallback pass)


def _score_freshness(listing: Listing) -> tuple[float, list[str]]:
    weight = STATUS_WEIGHT.get(listing.listing_status, 0.5)
    caveats = []
    if listing.listing_status != "Active":
        caveats.append(f"Listing status is '{listing.listing_status}', not Active -- confirm it's still available before showing.")
    return 5.0 * weight, caveats


def score_listing(listing: Listing, profile: BuyerProfile, enforce_location: bool = True) -> PropertyMatch | None:
    breakdown: dict[str, float] = {}
    reasons: list[MatchReason] = []
    caveats: list[str] = list(listing.data_quality_flags)

    if "suspected_price_data_error" in listing.data_quality_flags:
        caveats.append(
            f"Listed price (${listing.price:,}) is a severe outlier vs. comparable "
            f"{listing.neighborhood} listings -- likely a data entry error. Confirm true price before presenting."
        )

    # Hard filter: property type, if buyer specified one.
    if profile.property_types and listing.property_type not in profile.property_types:
        return None

    # Hard filter: neighborhood, if buyer specified any. Only relaxed by the
    # fallback pass in find_matches() when this filter alone would produce
    # zero results anywhere.
    if enforce_location and profile.neighborhoods and listing.neighborhood not in profile.neighborhoods:
        return None

    budget_score, budget_caveats = _score_budget(listing, profile)
    if budget_score < 0:
        return None  # too far outside budget to even surface
    caveats += budget_caveats
    breakdown["budget"] = round(budget_score, 1)

    must_score, nice_score, feat_reasons, feat_caveats = _score_features(listing, profile)
    breakdown["must_have_features"] = round(must_score, 1)
    breakdown["nice_to_have_features"] = round(nice_score, 1)
    reasons += feat_reasons
    caveats += feat_caveats

    beds_score, bed_reasons, bed_caveats = _score_beds_baths(listing, profile)
    breakdown["beds_baths"] = round(beds_score, 1)
    reasons += bed_reasons
    caveats += bed_caveats

    loc_score, loc_reasons = _score_location(listing, profile)
    breakdown["location"] = round(loc_score, 1)
    reasons += loc_reasons

    fresh_score, fresh_caveats = _score_freshness(listing)
    breakdown["freshness"] = round(fresh_score, 1)
    caveats += fresh_caveats

    total = sum(breakdown.values())

    if profile.budget_max:
        reasons.insert(0, MatchReason(
            label="Within budget" if listing.price <= profile.budget_max else "Budget stretch",
            detail=f"${listing.price:,} vs. stated budget of ${profile.budget_max:,}",
        ))

    return PropertyMatch(
        listing_id=listing.listing_id,
        mls_number=listing.mls_number,
        address=listing.address,
        neighborhood=listing.neighborhood,
        price=listing.price,
        bedrooms=listing.bedrooms,
        bathrooms=listing.bathrooms,
        sqft=listing.sqft,
        property_type=listing.property_type,
        listing_status=listing.listing_status,
        days_on_market=listing.days_on_market,
        features=listing.features,
        description=listing.description,
        score=round(total, 1),
        score_breakdown=breakdown,
        reasons=reasons,
        caveats=caveats,
    )


@dataclass
class MatchResult:
    matches: list[PropertyMatch]
    no_match_reason: str | None


def _has_usable_search_criteria(profile: BuyerProfile) -> bool:
    return bool(
        profile.neighborhoods
        or profile.property_types
        or profile.beds_min
        or profile.budget_min
        or profile.budget_max
        or profile.must_have_features
    )


def find_matches(listings: list[Listing], profile: BuyerProfile, top_n: int = TOP_N) -> MatchResult:
    if not _has_usable_search_criteria(profile):
        return MatchResult(
            matches=[],
            no_match_reason=(
                "The inquiry doesn't give enough to search on yet (no location, budget, bedroom count, "
                "or feature requirements stated). Showing 'top' properties here would be arbitrary rather "
                "than a real match -- this lead needs a clarifying reply before a search is worth running."
            ),
        )

    scored = [m for m in (score_listing(l, profile, enforce_location=True) for l in listings) if m is not None]

    expanded_search = False
    if not scored and profile.neighborhoods:
        # Nothing in the requested area at all -- broaden rather than return
        # nothing, but make sure every surfaced listing says so explicitly.
        scored = [m for m in (score_listing(l, profile, enforce_location=False) for l in listings) if m is not None]
        expanded_search = True

    scored.sort(key=lambda m: m.score, reverse=True)

    if not scored:
        reason = _explain_zero_matches(listings, profile)
        return MatchResult(matches=[], no_match_reason=reason)

    top = scored[:top_n]
    if expanded_search:
        for m in top:
            if m.neighborhood not in profile.neighborhoods:
                m.caveats.insert(
                    0,
                    f"Outside the requested area ({', '.join(profile.neighborhoods)}) -- "
                    f"shown because no in-area listings matched the other criteria.",
                )

    return MatchResult(matches=top, no_match_reason=None)


def _explain_zero_matches(listings: list[Listing], profile: BuyerProfile) -> str:
    """Best-effort plain-English reason nothing cleared the bar, so the
    brief can tell the realtor *why* instead of silently showing nothing."""
    if profile.property_types:
        pool = [l for l in listings if l.property_type in profile.property_types]
    else:
        pool = listings

    if profile.neighborhoods:
        pool_loc = [l for l in pool if l.neighborhood in profile.neighborhoods]
    else:
        pool_loc = pool

    if profile.budget_max and pool_loc:
        cheapest = min(pool_loc, key=lambda l: l.price)
        if cheapest.price > profile.budget_max * (1 + BUDGET_STRETCH_PCT):
            return (
                f"No listings in {', '.join(profile.neighborhoods) or 'the requested area'} "
                f"come close to the stated budget of ${profile.budget_max:,}. The cheapest comparable "
                f"listing ({cheapest.listing_id}, {cheapest.address}) is ${cheapest.price:,}. "
                f"This is very likely a budget/expectations mismatch worth clarifying before searching further."
            )

    if profile.neighborhoods and not pool_loc:
        return (
            f"No active listings matching the requested property type in "
            f"{', '.join(profile.neighborhoods)}. Consider expanding the search area."
        )

    return (
        "No listings satisfied the combination of hard requirements given. "
        "Consider relaxing one constraint (budget, bedroom count, or location) and re-running."
    )
