#!/usr/bin/env python3
"""
CLI entrypoint for the Buyer Lead Intake Agent.

Usage:
    python run.py                              # live mode, all 12 sample leads
    python run.py --offline                    # replay bundled fixture LLM responses
    python run.py --lead LEAD-2026-006          # process a single lead
    python run.py --inquiries path/to/file.json --mls path/to/listings.csv

Live mode requires ANTHROPIC_API_KEY to be set in the environment and the
`anthropic` + `pydantic` packages installed (see requirements.txt).
"""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from src.llm_client import LLMClient
from src.mls_store import load_listings
from src.orchestrator import LeadIntakeAgent
from src.render import to_markdown


def main() -> None:
    parser = argparse.ArgumentParser(description="Buyer Lead Intake Agent")
    parser.add_argument("--inquiries", default="data/sample_buyer_inquiries.json")
    parser.add_argument("--mls", default="data/miami_mls_listings.csv")
    parser.add_argument("--out", default="output/briefs")
    parser.add_argument("--lead", default=None, help="Only process this lead_id")
    parser.add_argument("--offline", action="store_true", help="Replay bundled fixture LLM responses instead of calling the live API")
    parser.add_argument("--fixtures", default="fixtures/llm_responses.json")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(levelname)s %(message)s")

    listings = load_listings(args.mls)
    leads = json.loads(Path(args.inquiries).read_text())
    if args.lead:
        leads = [l for l in leads if l["lead_id"] == args.lead]
        if not leads:
            raise SystemExit(f"No lead with id {args.lead} found in {args.inquiries}")

    llm = LLMClient(offline=args.offline, fixtures_path=args.fixtures)
    agent = LeadIntakeAgent(listings=listings, llm=llm)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    for lead in leads:
        brief = agent.process(lead)

        md_path = out_dir / f"{brief.lead_id}.md"
        md_path.write_text(to_markdown(brief))

        json_path = out_dir / f"{brief.lead_id}.json"
        json_path.write_text(brief.model_dump_json(indent=2))

        print(f"[{brief.lead_id}] {brief.buyer_name}: {len(brief.top_matches)} matches -> {md_path}")

    print(f"\nDone. {len(leads)} brief(s) written to {out_dir}/")


if __name__ == "__main__":
    main()
