"""Fact-check gate: mechanical checks every draft must pass before approval.

This does not verify truth — it enforces the guardrails that can be checked
in code: source link present, no banned phrasing, team-name formatting,
no invented-claim language for the LinkedIn agent. The human approval
gate is the final check. Warnings are attached to the draft, never hidden.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .models import Draft


def check(draft: Draft, agent_dir: Path) -> Draft:
    cfg = json.loads((agent_dir / "config.json").read_text(encoding="utf-8"))
    w: list[str] = []
    body = draft.body
    if not draft.source_urls:
        w.append("NO SOURCE LINK — every claim needs a source")
    for url in draft.source_urls:
        if url not in body:
            w.append(f"source link missing from post text: {url}")
    for phrase in cfg.get("banned_phrases", []):
        if phrase.lower() in body.lower():
            w.append(f"banned phrase present: '{phrase}'")
    for phrase in cfg.get("required_phrases", []):
        if phrase not in body:
            w.append(f"required phrase missing: '{phrase}'")
    # Numbers in the draft that do not appear in the headline are a classic
    # invention signal — flag for the human, don't silently pass.
    headline_numbers = set(re.findall(r"\d[\d,.]*", draft.headline))
    allowed = headline_numbers | set(re.findall(
        r"\d[\d,.]*", " ".join(cfg.get("required_phrases", []))))
    for num in set(re.findall(r"\d[\d,.]*", body)):
        if num not in allowed and num not in " ".join(draft.source_urls):
            w.append(f"number '{num}' not in source headline — verify before approving")
    draft.factcheck_warnings = w
    return draft
