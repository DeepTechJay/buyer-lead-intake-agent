import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.matcher import find_matches, score_listing
from src.mls_store import Listing
from src.models import BuyerProfile


def _listing(**overrides) -> Listing:
    base = dict(
        listing_id="MLS-TEST",
        mls_number="A00000000",
        address="1 Test St",
        neighborhood="Brickell",
        city="Miami",
        state="FL",
        zip_code="33131",
        price=500000,
        bedrooms=2,
        bathrooms=2.0,
        sqft=1200,
        year_built=2015,
        property_type="Condo",
        listing_status="Active",
        date_listed="2026-01-01",
        last_updated="2026-01-02",
        days_on_market=10,
        description="test",
        features=["Gym", "Balcony"],
        data_quality_flags=[],
    )
    base.update(overrides)
    return Listing(**base)


def _profile(**overrides) -> BuyerProfile:
    base = dict(lead_id="L1", buyer_name="Test Buyer", summary="test")
    base.update(overrides)
    return BuyerProfile(**base)


def test_budget_within_range_scores_full_marks():
    m = score_listing(_listing(price=500000), _profile(budget_max=700000))
    assert m is not None
    assert m.score_breakdown["budget"] == 35.0


def test_budget_far_over_excludes_listing():
    m = score_listing(_listing(price=2_000_000), _profile(budget_max=700000))
    assert m is None


def test_budget_slightly_over_is_a_flagged_stretch_not_exclusion():
    m = score_listing(_listing(price=770000), _profile(budget_max=700000))  # +10%
    assert m is not None
    assert any("stretch" in c.lower() or "over" in c.lower() for c in m.caveats)


def test_property_type_is_a_hard_filter():
    m = score_listing(_listing(property_type="Villa"), _profile(property_types=["Condo"]))
    assert m is None


def test_neighborhood_is_a_hard_filter_when_alternatives_exist():
    listings = [
        _listing(listing_id="A", neighborhood="Brickell"),
        _listing(listing_id="B", neighborhood="Wynwood"),
    ]
    result = find_matches(listings, _profile(neighborhoods=["Brickell"]))
    ids = {m.listing_id for m in result.matches}
    assert ids == {"A"}


def test_neighborhood_filter_falls_back_when_nothing_in_area():
    listings = [_listing(listing_id="B", neighborhood="Wynwood")]
    result = find_matches(listings, _profile(neighborhoods=["Brickell"]))
    assert len(result.matches) == 1
    assert any("outside" in c.lower() for c in result.matches[0].caveats)


def test_must_have_feature_missing_is_penalized_not_excluded():
    m = score_listing(_listing(features=["Pool"]), _profile(must_have_features=["Gym"]))
    assert m is not None
    assert m.score_breakdown["must_have_features"] < 30.0
    assert any("Gym" in c for c in m.caveats)


def test_no_listings_survive_gives_explanatory_reason_not_a_crash():
    listings = [_listing(price=5_000_000)]
    result = find_matches(listings, _profile(budget_max=250000, beds_min=4, neighborhoods=["Brickell"]))
    assert result.matches == []
    assert result.no_match_reason is not None
    assert "budget" in result.no_match_reason.lower() or "mismatch" in result.no_match_reason.lower()


def test_price_outlier_flag_surfaces_as_caveat():
    m = score_listing(_listing(data_quality_flags=["suspected_price_data_error"]), _profile())
    assert any("data entry error" in c.lower() for c in m.caveats)


def test_missing_bedroom_data_is_noted_not_silently_dropped():
    m = score_listing(_listing(bedrooms=None), _profile(beds_min=2))
    assert m is not None
    assert any("missing" in c.lower() for c in m.caveats)
