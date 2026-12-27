"""Shared data models for both social agents. Stdlib only."""
from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


@dataclass
class Item:
    """One collected source item (headline / release / manual update)."""
    title: str
    url: str
    source: str
    summary: str = ""
    published: str = ""          # ISO date if the feed provides one
    score: float = 0.0
    score_reasons: list = field(default_factory=list)

    @property
    def id(self) -> str:
        return hashlib.sha1(f"{self.url}|{self.title}".encode()).hexdigest()[:12]

    def to_dict(self) -> dict:
        d = asdict(self)
        d["id"] = self.id
        return d


@dataclass
class Draft:
    """One ready-for-approval draft. Never auto-posted (v1 rule)."""
    agent: str
    headline: str
    body: str
    source_urls: list
    image_path: str = ""
    status: str = "pending"      # pending | approved | rejected (human sets this)
    factcheck_warnings: list = field(default_factory=list)
    created_at: str = field(default_factory=now_iso)
    drafter: str = "mock"        # mock | openrouter | openai | anthropic

    @property
    def id(self) -> str:
        return hashlib.sha1(
            f"{self.agent}|{self.headline}|{self.created_at}".encode()
        ).hexdigest()[:12]

    def to_dict(self) -> dict:
        d = asdict(self)
        d["id"] = self.id
        return d
