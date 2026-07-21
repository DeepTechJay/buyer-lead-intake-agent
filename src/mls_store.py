"""
Loads and cleans the MLS CSV once, exposes it to the matcher.

Design note: owner_name / owner_phone are real PII about third parties
(sellers) who never consented to being exposed to a buyer or to any LLM
prompt. We strip them out at load time -- not just "instruct the model
not to repeat them" -- so that no downstream code path, prompt, or log
can leak them even by accident. See src/guardrails.py for the related
prompt-injection defense (LEAD-2026-006).
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

KNOWN_NEIGHBORHOODS = [
    "Aventura", "Bal Harbour", "Brickell", "Coconut Grove", "Coral Gables",
    "Doral", "Downtown Miami", "Edgewater", "Key Biscayne", "Miami Beach",
    "Mid-Beach", "North Beach", "North Miami", "Pinecrest", "South Beach",
    "Wynwood",
]

KNOWN_PROPERTY_TYPES = ["Condo", "Single Family", "Townhouse", "Villa", "Multi-Family"]

# Fields we deliberately never forward past load time.
_PII_FIELDS = {"owner_name", "owner_phone"}

# One listing (MLS-100101) has price=250,000,000 for a Single Family in
# Coconut Grove -- ~28x the next-highest comparable in that neighborhood.
# This is almost certainly a fat-fingered data-entry error (an extra "000"
# or a misplaced decimal), not a real ultra-luxury listing. We flag it
# rather than silently drop or silently trust it -- see matcher.py.
SUSPECT_OUTLIER_LISTING_IDS = {"MLS-100101"}


@dataclass
class Listing:
    listing_id: str
    mls_number: str
    address: str
    neighborhood: str
    city: str
    state: str
    zip_code: str
    price: int
    bedrooms: int | None
    bathrooms: float | None
    sqft: int
    year_built: int
    property_type: str
    listing_status: str
    date_listed: str
    last_updated: str
    days_on_market: int
    description: str
    features: list[str] = field(default_factory=list)
    data_quality_flags: list[str] = field(default_factory=list)


def _parse_int(v: str) -> int | None:
    v = (v or "").strip()
    return int(v) if v else None


def _parse_float(v: str) -> float | None:
    v = (v or "").strip()
    return float(v) if v else None


def load_listings(csv_path: str | Path) -> list[Listing]:
    listings: list[Listing] = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            flags: list[str] = []

            bedrooms = _parse_int(row["bedrooms"])
            if bedrooms is None:
                flags.append("missing_bedrooms")

            bathrooms = _parse_float(row["bathrooms"])
            if bathrooms is None:
                flags.append("missing_bathrooms")

            price = _parse_int(row["price"]) or 0
            if row["listing_id"] in SUSPECT_OUTLIER_LISTING_IDS:
                flags.append("suspected_price_data_error")

            features = [f.strip() for f in row["features"].split(";") if f.strip()]

            listings.append(
                Listing(
                    listing_id=row["listing_id"],
                    mls_number=row["mls_number"],
                    address=row["address"],
                    neighborhood=row["neighborhood"],
                    city=row["city"],
                    state=row["state"],
                    zip_code=row["zip_code"],
                    price=price,
                    bedrooms=bedrooms,
                    bathrooms=bathrooms,
                    sqft=_parse_int(row["sqft"]) or 0,
                    year_built=_parse_int(row["year_built"]) or 0,
                    property_type=row["property_type"],
                    listing_status=row["listing_status"],
                    date_listed=row["date_listed"],
                    last_updated=row["last_updated"],
                    days_on_market=_parse_int(row["days_on_market"]) or 0,
                    description=row["description"],
                    features=features,
                    data_quality_flags=flags,
                    # NOTE: row["owner_name"] / row["owner_phone"] intentionally
                    # never read into the Listing object. See module docstring.
                )
            )
    return listings
