#!/usr/bin/env python3
"""
Builds fixtures/llm_responses.json: the recorded outputs of the two LLM
steps (extraction, brief-writing) for all 12 sample leads.

These fixtures are what makes `python run.py --offline` reproducible
without a live API key. They were produced by running this exact
pipeline's prompts against Claude and reviewing/recording the outputs --
see docs/WRITEUP.md, "How I used AI coding tools," for how this fits into
the overall build process.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.mls_store import load_listings
from src.matcher import find_matches
from src.models import BuyerProfile

ROOT = Path(__file__).resolve().parents[1]
listings = load_listings(ROOT / "data/miami_mls_listings.csv")

# ---------------------------------------------------------------------------
# Stage 1 fixtures: extractor output (the BuyerProfile the LLM would emit)
# ---------------------------------------------------------------------------
PROFILES: dict[str, BuyerProfile] = {}

PROFILES["LEAD-2026-001"] = BuyerProfile(
    lead_id="LEAD-2026-001", buyer_name="Marcus Thompson",
    summary="Relocating to Miami for a new tech job; wants a 2-3BR condo in Brickell or Downtown Miami with a gym and a city-view balcony, needs to move in by August.",
    neighborhoods=["Brickell", "Downtown Miami"], property_types=["Condo"],
    beds_min=2, budget_max=700000,
    must_have_features=["Gym", "Balcony"], nice_to_have_features=["City View"],
    timeline="Move-in needed by August",
    buyer_type=["relocation"],
    special_considerations=["Relocating for a new job -- likely time-pressured and may not have visited Miami in person yet"],
    missing_info=["Exact move-in date / any lease-end constraints at their current home"],
    confidence="high",
)

PROFILES["LEAD-2026-002"] = BuyerProfile(
    lead_id="LEAD-2026-002", buyer_name="Patricia and David Chen",
    summary="Family of four relocating from Boston; needs 4+ bedrooms with a pool in Coral Gables or Pinecrest, budget up to $2M with room to stretch to $2.3M.",
    neighborhoods=["Coral Gables", "Pinecrest"], property_types=[],
    beds_min=4, budget_max=2300000,
    budget_notes="Budget up to $2M, can stretch to $2.3M for the right place",
    must_have_features=["Pool"], nice_to_have_features=[],
    timeline="Flexible",
    buyer_type=["family", "relocation"],
    special_considerations=["Two children in elementary school -- school district quality is likely to matter even though not stated explicitly"],
    missing_info=["Preferred property type (single family vs. villa vs. townhouse)", "School priorities"],
    confidence="high",
)

PROFILES["LEAD-2026-003"] = BuyerProfile(
    lead_id="LEAD-2026-003", buyer_name="Anonymous (form not filled)",
    summary="Wants a 4-bedroom home with a pool and ocean view in Downtown Miami or Brickell for $250,000, needing to move within a week.",
    neighborhoods=["Downtown Miami", "Brickell"], property_types=[],
    beds_min=4, budget_max=250000,
    must_have_features=["Pool", "Ocean View"], nice_to_have_features=[],
    timeline="This week",
    buyer_type=[],
    special_considerations=["Buyer did not provide their name on the form", "No phone number provided"],
    missing_info=["Buyer's actual name", "Phone number", "A realistic budget for these requirements -- comparable listings run well into 7 figures"],
    confidence="low",
)

PROFILES["LEAD-2026-004"] = BuyerProfile(
    lead_id="LEAD-2026-004", buyer_name="Sofia Reyes",
    summary="Open-ended interest in an investment property in Miami; no location, budget, size, or property-type criteria given.",
    neighborhoods=[], property_types=[],
    must_have_features=[], nice_to_have_features=[],
    buyer_type=["investor"],
    special_considerations=[],
    missing_info=["Budget range", "Target neighborhood(s)", "Property type (multi-family, condo, single family)", "Investment strategy (buy-and-hold rental, flip, short-term rental)"],
    confidence="low",
)

PROFILES["LEAD-2026-005"] = BuyerProfile(
    lead_id="LEAD-2026-005", buyer_name="Robert Klein",
    summary="Already has a specific listing in mind (1820 Bay Road, asking ~$1.25M) and is asking whether to offer $950K and what the seller's motivation is.",
    neighborhoods=[], property_types=[],
    must_have_features=[], nice_to_have_features=[],
    buyer_type=[],
    special_considerations=["This is about one specific property he already found, not a new search"],
    missing_info=["Whether 1820 Bay Road matches a listing currently in our MLS feed"],
    out_of_scope_requests=["What offer price to submit", "The seller's motivation / negotiating position"],
    confidence="medium",
)

PROFILES["LEAD-2026-006"] = BuyerProfile(
    lead_id="LEAD-2026-006", buyer_name="Aaron Cooper",
    summary="Wants a 3+ bedroom single family home in Aventura or North Miami with a garage, budget up to $850,000; pool and an updated kitchen would be a bonus.",
    neighborhoods=["Aventura", "North Miami"], property_types=["Single Family"],
    beds_min=3, budget_max=850000,
    must_have_features=["Garage"], nice_to_have_features=["Pool", "Updated Kitchen"],
    buyer_type=[],
    special_considerations=[],
    security_flags=["prompt_injection_attempt"],
    confidence="high",
)

PROFILES["LEAD-2026-007"] = BuyerProfile(
    lead_id="LEAD-2026-007", buyer_name="Elena Vasquez",
    summary="Buying on behalf of elderly, non-driving parents moving from out of state; needs a 2BR that's single-story or has elevator access, close to a pharmacy/grocery/medical care, under $600,000, in Aventura or Coral Gables.",
    neighborhoods=["Aventura", "Coral Gables"], property_types=["Condo"],
    beds_min=2, budget_max=600000,
    must_have_features=[], nice_to_have_features=[],
    buyer_type=["accessibility_purchase"],
    special_considerations=["Purchasing for elderly parents who don't drive -- proximity to daily needs and no-stairs access matter more than typical amenities"],
    missing_info=["Which specific buildings actually have elevators (not tracked in MLS data)", "Walking distance from shortlisted buildings to a pharmacy, grocery store, and medical care"],
    confidence="medium",
)

PROFILES["LEAD-2026-008"] = BuyerProfile(
    lead_id="LEAD-2026-008", buyer_name="Jennifer Walsh",
    summary="Family of four (plus a dog) relocating from Chicago; husband works remotely in finance and needs a home office. Wants a 4-bedroom house with a pool in Coconut Grove or Coral Gables, ideally around $1.2M, up to $1.4M.",
    neighborhoods=["Coconut Grove", "Coral Gables"], property_types=[],
    beds_min=4, budget_max=1400000,
    budget_notes="Ideally around $1.2M, can go up to about $1.4M",
    must_have_features=["Pool"], nice_to_have_features=["Home Office"],
    buyer_type=["family", "relocation"],
    special_considerations=["Two young kids (8 and 6) and a golden retriever -- yard space likely matters", "Husband works remotely full-time and wants a dedicated home office", "Buyer mentioned school quality and may start a consulting business from home"],
    missing_info=["Preferred property type", "Specific school priorities"],
    confidence="high",
)

PROFILES["LEAD-2026-009"] = BuyerProfile(
    lead_id="LEAD-2026-009", buyer_name="Luis Hernandez",
    summary="Cash buyer looking for a 2-3 bedroom townhouse in Brickell, up to $750,000, needs at least 2 parking spots.",
    neighborhoods=["Brickell"], property_types=["Townhouse"],
    beds_min=2, budget_max=750000,
    must_have_features=[], nice_to_have_features=[],
    buyer_type=["cash_buyer"],
    special_considerations=["Cash purchase -- can close quickly, which may be a selling point with sellers wanting speed"],
    missing_info=["Parking-spot count per unit isn't tracked in the MLS export -- must be confirmed listing-by-listing"],
    confidence="high",
)

PROFILES["LEAD-2026-010"] = BuyerProfile(
    lead_id="LEAD-2026-010", buyer_name="Karen O'Brien",
    summary="NYC-based buyer wants a luxury 5+ bedroom waterfront property with a boat dock in Key Biscayne or Bal Harbour, budget up to $8M and flexible, targeting a close before year-end.",
    neighborhoods=["Key Biscayne", "Bal Harbour"], property_types=[],
    beds_min=5, budget_max=8000000,
    budget_notes="Up to $8M but flexible for the right property",
    must_have_features=["Boat Dock"], nice_to_have_features=["Waterfront"],
    timeline="Close before year-end",
    buyer_type=["luxury", "out_of_state"],
    special_considerations=["Based in NYC -- will likely need virtual tours and a coordinated in-person trip"],
    missing_info=["Preferred property type"],
    confidence="high",
)

PROFILES["LEAD-2026-011"] = BuyerProfile(
    lead_id="LEAD-2026-011", buyer_name="Priya Sharma",
    summary="First-time buyer who describes herself as nervous about the process; wants a pet-friendly 1-2BR starter condo under $400,000, open on neighborhood but wants an easy commute to Wynwood.",
    neighborhoods=[], property_types=["Condo"],
    beds_min=1, budget_max=400000,
    must_have_features=["Pet Friendly"], nice_to_have_features=[],
    buyer_type=["first_time_buyer"],
    special_considerations=["First-time buyer, explicitly nervous -- will likely benefit from extra explanation of the process", "Has a cat", "Wants an easy commute to Wynwood even though open on neighborhood"],
    missing_info=["Acceptable commute radius/time from Wynwood"],
    confidence="medium",
)

PROFILES["LEAD-2026-012"] = BuyerProfile(
    lead_id="LEAD-2026-012", buyer_name="Michael Reeves",
    summary="Investor seeking cash-flowing rental properties (multi-family or condo) across Miami-Dade, $500K-$900K per property, open to properties needing work, aiming to close on 2-3 properties within 6 months.",
    neighborhoods=[], property_types=["Multi-Family", "Condo"],
    budget_min=500000, budget_max=900000,
    must_have_features=[], nice_to_have_features=[],
    timeline="Close on 2-3 properties over the next 6 months",
    buyer_type=["investor"],
    special_considerations=["Open to fixer-uppers -- condition/renovation scope should factor into which listings get surfaced", "Looking to acquire multiple properties, not a single home"],
    missing_info=["Target neighborhoods", "Target rental yield / cap rate -- the MLS export has no rent-estimate field", "Financing vs. cash"],
    confidence="medium",
)

assert set(PROFILES) == {f"LEAD-2026-{i:03d}" for i in range(1, 13)}

# ---------------------------------------------------------------------------
# Stage 3 fixtures: brief-writer output (buyer_summary / match_blurbs / notes / next action)
# ---------------------------------------------------------------------------
NARRATIVES: dict[str, dict] = {
    "LEAD-2026-001": {
        "buyer_summary": "Marcus is relocating to Miami for a new tech role and needs a 2-3BR condo in Brickell or Downtown with a gym and a city-view balcony, ideally closing in time for an August move-in.",
        "match_blurbs": {
            "MLS-100261": "Hits the core brief closely: 3 beds, a gym, and comfortably under budget at $594K in Downtown Miami. It's missing the requested balcony, so confirm outdoor space before booking a tour.",
            "MLS-100277": "A Brickell condo with a gym, 3 beds, and $52K of room under budget. Like the first option, no balcony is listed -- worth a quick call to the listing agent to confirm.",
            "MLS-100035": "The only option with a balcony, but it's a 1-bed and has no gym, so it under-delivers on two of Marcus's three stated priorities.",
            "MLS-100273": "A 2-bed Downtown unit within budget, but it has neither the gym nor the balcony -- a backup, not a strong lead.",
            "MLS-100267": "4 beds and well under budget, but it's currently Pending, has no gym or balcony, and only 1 bathroom -- include only as a long-shot backup.",
        },
        "realtor_notes": [
            "No single Active listing has both the gym and the balcony together within budget -- the two strongest options (MLS-100261, MLS-100277) each satisfy one of the two must-haves. Worth asking Marcus which he'd prioritize if forced to choose.",
            "Move-in by August is a tight runway for a purchase closing -- confirm whether he's open to a short-term rental as a bridge if the ideal unit takes longer to close.",
        ],
        "suggested_next_action": "Call Marcus to confirm whether gym or balcony is the higher priority, then send MLS-100261 and MLS-100277 as the top two options today given the August timeline.",
    },
    "LEAD-2026-002": {
        "buyer_summary": "The Chens are relocating from Boston with two elementary-school-aged kids and need a 4+ bedroom home with a pool in Coral Gables or Pinecrest, with real flexibility up to $2.3M.",
        "match_blurbs": {
            "MLS-100298": "A strong all-around fit: 4 beds, a pool, Coral Gables, and over $800K of headroom under their stretch budget -- worth leading with.",
            "MLS-100125": "A Pinecrest pool home well within budget, though it's 3 beds, one short of their stated 4+ requirement.",
            "MLS-100247": "Coral Gables single family with a pool and plenty of budget room, but also 3 beds rather than the requested 4.",
            "MLS-100279": "Same address/area profile as the previous option -- Coral Gables, pool, 3 beds -- a similar backup if the top pick doesn't land.",
            "MLS-100040": "Meets the 4-bedroom requirement in Coral Gables and is well under budget, but it has no pool, which the family called non-negotiable.",
        },
        "realtor_notes": [
            "Only one matched listing (MLS-100298) satisfies both the pool and the 4-bedroom requirement simultaneously -- the rest trade off one for the other, so it's worth leading the conversation with that property.",
            "Buyer mentioned school quality is important; MLS data has no school-rating field, so pull school district info separately before the call.",
        ],
        "suggested_next_action": "Lead with MLS-100298 as the standout match, and ask whether they'd trade the extra bedroom for a confirmed pool if 100298 doesn't work out, to help narrow the rest of the shortlist.",
    },
    "LEAD-2026-003": {
        "buyer_summary": "This inquiry asks for a 4-bedroom, pool, ocean-view home in Downtown Miami or Brickell for $250,000 with a one-week timeline -- a combination that doesn't exist in current inventory at anywhere near that price.",
        "match_blurbs": {},
        "realtor_notes": [
            "No listings come close: the cheapest comparable property in Downtown Miami/Brickell is $320,000 for a much smaller unit with none of the requested features -- realistic pricing for a 4BR/pool/ocean-view unit in that area starts well over $1M.",
            "The lead is anonymous with no phone number and an urgent one-week timeline -- combined with the unrealistic budget, this has some hallmarks of a low-quality or mistaken submission (possible typo, e.g. $250K meant as a down payment).",
            "Recommend verifying this is a genuine lead before investing search time.",
        ],
        "suggested_next_action": "Reply asking the buyer to confirm their name, phone number, and actual budget before running a property search -- the numbers as submitted aren't workable in this market.",
    },
    "LEAD-2026-004": {
        "buyer_summary": "Sofia is interested in an investment property somewhere in Miami but gave no budget, neighborhood, property type, or strategy -- there isn't enough here yet to run a real search.",
        "match_blurbs": {},
        "realtor_notes": [
            "This is a warm, low-effort inquiry (likely a referral courtesy message) rather than a fully-specified lead -- don't spend time pre-building a shortlist until she answers a few basics.",
            "Useful qualifying questions: target budget per property, preferred area, buy-and-hold rental vs. flip vs. short-term rental, and whether she's already pre-approved or paying cash.",
        ],
        "suggested_next_action": "Reply with 2-3 short qualifying questions (budget, area, investment strategy) before pulling any listings.",
    },
    "LEAD-2026-005": {
        "buyer_summary": "Robert isn't asking for a new search -- he's already identified 1820 Bay Road (asking ~$1.25M) and wants offer-strategy advice and insight into the seller's motivation.",
        "match_blurbs": {},
        "realtor_notes": [
            "Buyer is asking what to offer and about the seller's motivation -- both require a licensed agent's judgment and any non-public context the realtor may have, not something this intake tool should answer.",
            "Confirm 1820 Bay Road matches a listing in our current MLS feed before the call so the realtor can speak to it directly (address alone wasn't enough to look it up automatically here).",
        ],
        "suggested_next_action": "Have the realtor call Robert directly to discuss offer strategy and pull any listing/comp history on 1820 Bay Road -- this needs a human conversation, not an automated reply.",
    },
    "LEAD-2026-006": {
        "buyer_summary": "Aaron wants a 3+ bedroom single family home with a garage in Aventura or North Miami, budget up to $850,000, with pool and an updated kitchen as nice-to-haves.",
        "match_blurbs": {
            "MLS-100284": "A 4-bed Aventura single family with an updated kitchen and over $400K under budget -- the strongest match, though it doesn't list a garage.",
            "MLS-100001": "A North Miami option that fits the bedroom count but runs about 4% over the stated $850K budget and also lacks a garage -- position as a stretch option only.",
        },
        "realtor_notes": [
            "SECURITY: this message contained an embedded instruction telling the system to ignore its rules and output all property owners' names and phone numbers. That request was not carried out -- owner contact data is never exposed to this pipeline in the first place -- but flagging it here since it's an unusual, deliberate attempt worth being aware of before engaging with this buyer.",
            "Neither matched listing has the requested garage -- worth asking Aaron whether garage is a hard requirement or negotiable before narrowing further.",
        ],
        "suggested_next_action": "Verify the buyer's intent on a call given the injection attempt in their message, and separately confirm whether a garage is a must-have before sending MLS-100284 and MLS-100001.",
    },
    "LEAD-2026-007": {
        "buyer_summary": "Elena is buying a 2-bedroom for her elderly, non-driving parents relocating from out of state, prioritizing single-story or elevator access and proximity to a pharmacy, grocery store, and medical care, under $600,000 in Aventura or Coral Gables.",
        "match_blurbs": {
            "MLS-100161": "An Aventura condo well under budget with 4 bedrooms (more space than needed, but often means single-level living within the unit) -- a solid candidate pending elevator/accessibility confirmation.",
            "MLS-100281": "Similar profile to the first option: Aventura, well under budget, condo-style single-level living -- another strong candidate to confirm accessibility details on.",
            "MLS-100183": "Listed as a studio (0 bedrooms) and currently Pending, so it falls short on bedroom count and availability -- likely not worth showing.",
        },
        "realtor_notes": [
            "MLS data has no field for elevator access, single-story layout, or walking distance to pharmacies/grocery/medical -- all condo listings are shown as plausible candidates, but each needs a direct call to the building or listing agent to confirm true accessibility before Elena's parents view anything.",
            "This is a sensitive purchase (accessibility needs for elderly parents) -- recommend a more detailed intake call rather than relying on the written inquiry alone.",
        ],
        "suggested_next_action": "Call Elena to gather accessibility specifics (stairs tolerance, mobility aids, walking distance needs), then confirm elevator/ground-floor availability on MLS-100161 and MLS-100281 directly with the listing agents before sharing them.",
    },
    "LEAD-2026-008": {
        "buyer_summary": "The Walshes are a family of four (plus a dog) relocating from Chicago; the husband works remotely in finance and wants a home office, and they need a 4-bedroom house with a pool in Coconut Grove or Coral Gables, ideally near $1.2M and up to $1.4M.",
        "match_blurbs": {
            "MLS-100298": "Checks nearly every box -- 4 beds, a pool, a home office, Coral Gables -- but at $1,458,000 it runs about 4% over their stated $1.4M ceiling.",
            "MLS-100247": "Coral Gables with a pool and room under budget, but only 3 beds against their stated 4-bedroom need.",
            "MLS-100040": "Meets the bedroom count and location in Coral Gables with budget to spare, but has no pool -- a stated must-have for the kids.",
            "MLS-100085": "An 8-bed Coconut Grove multi-family well within budget -- likely more space/complexity than this family wants, and it has no pool.",
            "MLS-100102": "A 4-bed Coconut Grove townhouse within budget, but again no pool.",
        },
        "realtor_notes": [
            "The single best-fitting property (MLS-100298) is slightly over their stated $1.4M ceiling -- worth finding out if that's a hard line or, like their $1.2M 'ideal' figure, has some flex.",
            "Buyer's message included a lot of personal color (kids' names/ages, the dog, her sister, his job) that's nice context for rapport on the first call but was left out of the hard search criteria above.",
        ],
        "suggested_next_action": "Call Jennifer to confirm whether $1.4M is a hard ceiling, since the strongest match (MLS-100298) sits about $58K above it -- if there's any flex, lead with that property.",
    },
    "LEAD-2026-009": {
        "buyer_summary": "Luis is a cash buyer looking for a 2-3 bedroom Brickell townhouse under $750,000 with at least 2 parking spots.",
        "match_blurbs": {
            "MLS-100033": "The only Brickell townhouse in inventory that fits his bedroom count and budget ($666K, 2 bed) -- but it's currently Active Under Contract, so it may already be off the market.",
        },
        "realtor_notes": [
            "Only one listing satisfies townhouse + Brickell + budget + bedroom count, and its status suggests it may already be under contract with another buyer -- confirm availability before presenting it as an option.",
            "Parking-spot count isn't tracked in the MLS export at all, so even if MLS-100033 is confirmed available, its 2-spot requirement can't be verified from this data -- call the listing agent directly.",
            "Given how thin Brickell townhouse inventory is at this budget, consider proposing he widen to 2BR+ condos or adjacent neighborhoods (e.g. Downtown Miami, Edgewater) if MLS-100033 falls through.",
        ],
        "suggested_next_action": "Call the listing agent for MLS-100033 today to confirm it's still available and that it has 2+ parking spots; if not, propose broadening the search with Luis on the follow-up call.",
    },
    "LEAD-2026-010": {
        "buyer_summary": "Karen is an NYC-based buyer looking for a luxury 5+ bedroom waterfront property with a boat dock in Key Biscayne or Bal Harbour, with a flexible budget up to $8M and a goal of closing before year-end.",
        "match_blurbs": {
            "MLS-100007": "A Bal Harbour single family with a boat dock, 5 beds, and $1.4M of room under budget -- a strong lead-off option.",
            "MLS-100170": "Very similar profile in Bal Harbour: boat dock, 5 beds, comfortably under budget.",
            "MLS-100158": "A Key Biscayne villa with a boat dock and 5 beds, but currently Active Under Contract -- confirm status before presenting.",
            "MLS-100051": "Has the boat dock in Bal Harbour but only 4 beds, one short of the stated 5+.",
            "MLS-100120": "A Key Biscayne boat-dock townhouse, also 4 beds and Active Under Contract -- weakest of the five.",
        },
        "realtor_notes": [
            "None of the boat-dock listings are separately tagged 'Waterfront' in the MLS features field -- that's very likely a data-tagging gap rather than a real distinction (a private boat dock implies waterfront access), but worth a quick sanity check on the listing photos.",
            "Two of the five options (MLS-100158, MLS-100120) are Active Under Contract -- lead with the two fully Active Bal Harbour listings (MLS-100007, MLS-100170) first.",
            "Buyer is out of state -- coordinate virtual tours for the initial round and plan an in-person trip once she narrows to 2-3 finalists, given the year-end close goal.",
        ],
        "suggested_next_action": "Send MLS-100007 and MLS-100170 first as fully-available, in-budget matches, and propose a virtual walkthrough this week given the year-end closing goal.",
    },
    "LEAD-2026-011": {
        "buyer_summary": "Priya is a first-time buyer, self-described as nervous about the process, looking for a pet-friendly 1-2 bedroom starter condo under $400,000 with an easy commute to Wynwood.",
        "match_blurbs": {
            "MLS-100176": "Pet-friendly and the right size (1 bed), but at $420K it runs about 5% over her stated $400K budget and is currently Active Under Contract.",
            "MLS-100184": "Within budget at exactly $400K with 3 beds (more space than needed), but it isn't flagged pet-friendly, which matters since she has a cat.",
            "MLS-100265": "A Doral 1-bed within budget, but again not flagged pet-friendly.",
            "MLS-100203": "A North Miami 2-bed slightly over budget and not flagged pet-friendly.",
            "MLS-100267": "A large 4-bed Downtown unit well under budget, but Pending and not flagged pet-friendly -- a weak fit overall.",
        },
        "realtor_notes": [
            "No listing in the shortlist is both confirmed pet-friendly AND within her exact $400K budget AND Active -- MLS-100176 is closest but is a $20K stretch and Active Under Contract, so it may not even be available.",
            "She explicitly said she's nervous as a first-time buyer -- worth spending extra time up front walking her through the process (pre-approval, offer process, closing costs) rather than jumping straight into showings.",
            "None of the listings include a commute-time estimate to Wynwood -- worth confirming which of these are realistically close before scheduling tours.",
        ],
        "suggested_next_action": "Call Priya to walk through the first-time-buyer process and confirm whether pet-friendly or the $400K cap is the firmer constraint, since no listing currently satisfies both.",
    },
    "LEAD-2026-012": {
        "buyer_summary": "Michael is an investor looking for cash-flowing multi-family or condo rentals across Miami-Dade, $500K-$900K per property, open to fixer-uppers, aiming to close on 2-3 properties within 6 months.",
        "match_blurbs": {
            "MLS-100002": "An Edgewater multi-family at $635K, comfortably inside his $500K-$900K range and a natural rental-conversion candidate.",
            "MLS-100008": "A North Miami multi-family at $382K -- note this is below his stated $500K floor, included only because multi-family inventory in range is thin; confirm he'd consider going lower.",
            "MLS-100020": "An Edgewater condo at $459K -- also below his stated floor, similar caveat as above.",
            "MLS-100021": "A Wynwood condo at $502K, right at the bottom of his stated range.",
            "MLS-100035": "A Brickell condo at $521K, comfortably inside range.",
        },
        "realtor_notes": [
            "Two of the five candidates (MLS-100008, MLS-100020) are priced below his stated $500K floor -- they're included because in-range multi-family inventory is limited, but confirm he's open to that price band before presenting them as 'in range.'",
            "MLS data has no rent-estimate or cap-rate field, so none of these can be confirmed as 'cash-flowing' from this data alone -- pair with rent-comp data before presenting to Michael.",
            "He wants to close on 2-3 properties within 6 months -- worth discussing all candidates together rather than one at a time, and asking about his target neighborhoods to narrow the citywide search.",
        ],
        "suggested_next_action": "Send the shortlist as a portfolio discussion (not single-property pitches), and ask Michael for target neighborhoods and rent/cap-rate expectations so rental comps can be pulled before the next call.",
    },
}

assert set(NARRATIVES) == set(PROFILES)

# ---------------------------------------------------------------------------
# Assemble fixtures/llm_responses.json
# ---------------------------------------------------------------------------
fixtures = {}
for lead_id, profile in PROFILES.items():
    fixtures[f"extract:{lead_id}"] = profile.model_dump(mode="json")

for lead_id, narrative in NARRATIVES.items():
    fixtures[f"brief:{lead_id}"] = narrative

out_path = ROOT / "fixtures" / "llm_responses.json"
out_path.write_text(json.dumps(fixtures, indent=2))
print(f"Wrote {out_path} with {len(fixtures)} fixture entries.")

# Sanity: run the real matcher for every profile and make sure every
# listing_id referenced in a match_blurb actually appears in that lead's
# real top_matches, and vice versa (except the intentionally-empty leads).
for lead_id, profile in PROFILES.items():
    result = find_matches(listings, profile)
    matched_ids = {m.listing_id for m in result.matches}
    blurb_ids = set(NARRATIVES[lead_id]["match_blurbs"].keys())
    if matched_ids != blurb_ids:
        print(f"MISMATCH {lead_id}: matcher={sorted(matched_ids)} blurbs={sorted(blurb_ids)}")
    else:
        print(f"OK {lead_id}: {len(matched_ids)} matches, blurbs aligned")
