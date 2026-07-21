"""
Thin wrapper around the Anthropic API used by both LLM steps
(extractor.py, brief_writer.py), plus an offline replay mode.

Why a wrapper instead of calling the SDK directly in each step:
- one place to swap models/providers
- one place to log every prompt/response pair to output/traces/ for
  auditability (useful when a realtor or engineer asks "why did the agent
  say that")
- one place to support --offline replay

Offline replay mode exists because this repository ships with the 12
sample leads already processed (see output/briefs/). To regenerate them
without a live API key, run with --offline: responses are read from
fixtures/llm_responses.json, which was produced by earlier live runs of
this exact pipeline against Claude. This is purely a reproducibility
convenience for grading/demo purposes -- the default mode is live.
"""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_MODEL = os.environ.get("LEAD_AGENT_MODEL", "claude-sonnet-4-5-20250929")


class LLMClient:
    def __init__(
        self,
        offline: bool = False,
        fixtures_path: str | Path = "fixtures/llm_responses.json",
        trace_dir: Optional[str | Path] = "output/traces",
        model: str = DEFAULT_MODEL,
    ):
        self.offline = offline
        self.model = model
        self.trace_dir = Path(trace_dir) if trace_dir else None
        if self.trace_dir:
            self.trace_dir.mkdir(parents=True, exist_ok=True)

        self._fixtures = {}
        if offline:
            fixtures_path = Path(fixtures_path)
            if not fixtures_path.exists():
                raise FileNotFoundError(
                    f"--offline was requested but {fixtures_path} does not exist."
                )
            self._fixtures = json.loads(fixtures_path.read_text())
        else:
            try:
                import anthropic  # noqa: F401
            except ImportError as e:
                raise RuntimeError(
                    "The 'anthropic' package is required for live mode. "
                    "Install it with `pip install anthropic`, or pass --offline "
                    "to replay the bundled fixture responses instead."
                ) from e
            if not os.environ.get("ANTHROPIC_API_KEY"):
                raise RuntimeError(
                    "ANTHROPIC_API_KEY is not set. Export it, or pass --offline "
                    "to replay the bundled fixture responses instead."
                )

    def complete_json(self, system: str, user: str, tag: str) -> str:
        """Send one prompt, return the raw text response (expected to be JSON)."""
        if self.offline:
            response_text = self._replay(tag)
        else:
            response_text = self._call_live(system, user)

        self._trace(tag, system, user, response_text)
        return response_text

    def _replay(self, tag: str) -> str:
        if tag not in self._fixtures:
            raise KeyError(f"No fixture response recorded for '{tag}' in fixtures file.")
        payload = self._fixtures[tag]
        return json.dumps(payload) if not isinstance(payload, str) else payload

    def _call_live(self, system: str, user: str) -> str:
        import anthropic

        client = anthropic.Anthropic()
        resp = client.messages.create(
            model=self.model,
            max_tokens=2000,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(block.text for block in resp.content if block.type == "text")
        return text.strip()

    def _trace(self, tag: str, system: str, user: str, response: str) -> None:
        if not self.trace_dir:
            return
        safe_tag = tag.replace(":", "__").replace("/", "_")
        out = self.trace_dir / f"{safe_tag}.json"
        out.write_text(
            json.dumps(
                {
                    "tag": tag,
                    "model": self.model if not self.offline else "offline-fixture-replay",
                    "system": system,
                    "user": user,
                    "response": response,
                },
                indent=2,
            )
        )
