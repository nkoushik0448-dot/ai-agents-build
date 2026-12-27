"""Ranker: keyword relevance + dedupe. Transparent scoring, reasons kept."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from .models import Item


def _age_hours(published: str) -> float | None:
    for parser in (lambda s: parsedate_to_datetime(s),
                   lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))):
        try:
            dt = parser(published)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return (datetime.now(timezone.utc) - dt).total_seconds() / 3600
        except Exception:
            continue
    return None


def _norm(title: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", title.lower()).strip()


def rank(items: list[Item], keywords: list[str], top_n: int) -> list[Item]:
    seen_urls, seen_titles, unique = set(), set(), []
    for it in items:
        key = _norm(it.title)[:80]
        if it.url in seen_urls or key in seen_titles:
            continue
        seen_urls.add(it.url)
        seen_titles.add(key)
        unique.append(it)
    for it in unique:
        hay = f"{it.title} {it.summary}".lower()
        it.score, it.score_reasons = 0.0, []
        for kw in keywords:
            if kw.lower() in hay:
                it.score += 2.0 if kw.lower() in it.title.lower() else 1.0
                it.score_reasons.append(kw)
        age = _age_hours(it.published) if it.published else None
        if age is not None:  # morning agent: fresh beats merely relevant
            bonus = 6.0 if age <= 24 else 4.0 if age <= 72 else 2.0 if age <= 168 else 0.0
            if bonus:
                it.score += bonus
                it.score_reasons.append(f"{age:.0f}h old")
    unique.sort(key=lambda i: i.score, reverse=True)
    return unique[:top_n]
