"""Drafter: turns one ranked item into a draft in the agent's voice.

With an LLM key: voice_profile.md is the system prompt; the item's title,
summary and source URL are the only facts allowed.
Without a key: a clearly-labelled mock template, so the whole pipeline
(approval gate included) can be tested end to end before keys exist.
"""
from __future__ import annotations

from pathlib import Path

from . import llm
from .models import Draft, Item

RULES = """
Hard rules:
- Use ONLY the facts in the item below. Invent nothing: no numbers, dates,
  quotes, or claims that are not in the item.
- End with the source link exactly as given.
- Output only the post text, nothing else.
"""


def draft(agent: str, agent_dir: Path, item: Item) -> Draft:
    voice = (agent_dir / "voice_profile.md").read_text(encoding="utf-8")
    if llm.available():
        user = (f"Item title: {item.title}\nSummary: {item.summary}\n"
                f"Source: {item.source}\nSource link: {item.url}\n{RULES}")
        try:
            body, provider = llm.complete(voice, user)
            return Draft(agent=agent, headline=item.title, body=body,
                         source_urls=[item.url], drafter=provider)
        except Exception as e:
            body = _mock(agent, item) + f"\n\n[LLM call failed: {e} — mock used]"
            return Draft(agent=agent, headline=item.title, body=body,
                         source_urls=[item.url], drafter="mock")
    return Draft(agent=agent, headline=item.title, body=_mock(agent, item),
                 source_urls=[item.url], drafter="mock")


def _mock(agent: str, item: Item) -> str:
    if agent == "team_canada":
        return (f"{item.title}\n\n"
                f"— **YS JAGAN 2.0 TEAM CANADA** 🇨🇦\n"
                f"Source: {item.url}\n\n"
                f"[MOCK DRAFT — connect an LLM key for the real Telugu/English draft]")
    return (f"{item.title}\n\n"
            f"My take as an engineer transitioning from Guidewire ClaimCenter "
            f"to AI engineering: [add your honest take here]\n\n"
            f"Source: {item.url}\n\n"
            f"[MOCK DRAFT — connect an LLM key for the real draft in your voice]")
