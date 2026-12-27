"""Collector: RSS/Atom feeds + manual items file. Stdlib only.

Source config (per agent, sources.json) entries:
  {"name": "...", "type": "rss", "url": "https://..."}
  {"name": "...", "type": "google_news", "query": "YS Jagan YSRCP"}
  {"name": "...", "type": "manual", "note": "login-blocked; paste into manual_items.json"}
  {"name": "...", "type": "link_only", "url": "...", "note": "no posts visible on web"}

Manual/link-only sources are reported, never invented from: if a source
cannot be read, the run log says so and no content is fabricated for it.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from .models import Item

UA = {"User-Agent": "Mozilla/5.0 (ai-agents-build collector; personal use)"}
ATOM = "{http://www.w3.org/2005/Atom}"


def _fetch(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _text(el, *tags: str) -> str:
    for t in tags:
        child = el.find(t)
        if child is not None and child.text:
            return child.text.strip()
    return ""


def _clean_link(link: str) -> str:
    """Unwrap Bing News redirect links to the real article URL."""
    if "bing.com/news/apiclick" in link:
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
        if qs.get("url"):
            return qs["url"][0]
    return link


def parse_feed(xml_bytes: bytes, source_name: str) -> list[Item]:
    root = ET.fromstring(xml_bytes)
    items: list[Item] = []
    # RSS 2.0
    for el in root.iter("item"):
        title, link = _text(el, "title"), _clean_link(_text(el, "link"))
        if title and link:
            items.append(Item(title=title, url=link, source=source_name,
                              summary=_text(el, "description")[:500],
                              published=_text(el, "pubDate")))
    # Atom
    for el in root.iter(f"{ATOM}entry"):
        title = _text(el, f"{ATOM}title")
        link_el = el.find(f"{ATOM}link")
        link = link_el.get("href", "") if link_el is not None else ""
        if title and link:
            items.append(Item(title=title, url=link, source=source_name,
                              summary=_text(el, f"{ATOM}summary")[:500],
                              published=_text(el, f"{ATOM}updated", f"{ATOM}published")))
    return items


def google_news_url(query: str, lang: str = "en-CA") -> str:
    q = urllib.parse.quote_plus(query)
    return f"https://news.google.com/rss/search?q={q}&hl={lang}&gl=CA&ceid=CA:en"


def bing_news_url(query: str) -> str:
    q = urllib.parse.quote_plus(query)
    return f"https://www.bing.com/news/search?q={q}&format=rss"


def collect(agent_dir: Path) -> tuple[list[Item], list[str]]:
    """Returns (items, run_log_lines). Failures are logged, never hidden."""
    log: list[str] = []
    items: list[Item] = []
    sources = json.loads((agent_dir / "sources.json").read_text(encoding="utf-8"))
    for src in sources:
        kind, name = src.get("type"), src.get("name", "?")
        if kind in ("manual", "link_only"):
            log.append(f"SKIP {name}: {src.get('note', 'manual source')}")
            continue
        url = google_news_url(src["query"]) if kind == "google_news" else src["url"]
        try:
            found = parse_feed(_fetch(url), name)
            items.extend(found)
            log.append(f"OK   {name}: {len(found)} items")
        except Exception as e:  # network, parse, HTTP — report, don't fabricate
            if kind == "google_news":
                # Google News RSS intermittently 503s; Bing News RSS is the
                # verified fallback for the same query (Dec 27, 2026).
                try:
                    found = parse_feed(_fetch(bing_news_url(src["query"])), name)
                    items.extend(found)
                    log.append(f"OK   {name}: {len(found)} items "
                               f"(Bing fallback; Google: {e})")
                    continue
                except Exception as e2:
                    log.append(f"FAIL {name}: Google {e}; Bing {e2}")
                    continue
            log.append(f"FAIL {name}: {type(e).__name__}: {e}")
    manual = agent_dir / "manual_items.json"
    if manual.exists():
        for m in json.loads(manual.read_text(encoding="utf-8")):
            if m.get("title") and m.get("url"):
                items.append(Item(title=m["title"], url=m["url"],
                                  source=m.get("source", "manual"),
                                  summary=m.get("summary", "")))
        log.append(f"OK   manual_items.json: loaded")
    return items, log
