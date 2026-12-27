"""Approval gate (mandatory in v1): drafts land in a CSV sheet + JSON.
Koushik sets status=approved/rejected himself. Only approved drafts are
exported into the ready-to-post pack. Nothing is ever auto-posted.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from .models import Draft, now_iso

FIELDS = ["id", "created_at", "agent", "headline", "body", "image_path",
          "source_urls", "factcheck_warnings", "drafter", "status"]


def write_sheet(agent_dir: Path, drafts: list[Draft]) -> Path:
    out = agent_dir / "approval"
    out.mkdir(exist_ok=True)
    stamp = now_iso()[:10]
    csv_path = out / f"approval-{stamp}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for d in drafts:
            row = d.to_dict()
            row["source_urls"] = " ".join(d.source_urls)
            row["factcheck_warnings"] = " | ".join(d.factcheck_warnings)
            writer.writerow({k: row.get(k, "") for k in FIELDS})
    (out / f"approval-{stamp}.json").write_text(
        json.dumps([d.to_dict() for d in drafts], indent=2, ensure_ascii=False),
        encoding="utf-8")
    return csv_path


def export_approved(agent_dir: Path, sheet_csv: Path) -> Path:
    """Read the human-edited sheet; write ready-to-post pack for approved rows."""
    pack_dir = agent_dir / "output" / f"ready-{now_iso()[:10]}"
    pack_dir.mkdir(parents=True, exist_ok=True)
    approved = []
    with sheet_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["status"].strip().lower() == "approved":
                approved.append(row)
                (pack_dir / f"{row['id']}.txt").write_text(row["body"], encoding="utf-8")
    (pack_dir / "INDEX.md").write_text(
        "# Ready to post (human-approved)\n\n"
        + ("\n".join(f"- {r['id']}: {r['headline']}  (image: {r['image_path'] or 'none'})"
                     for r in approved) or "Nothing approved yet.")
        + "\n\nPost these yourself — v1 never auto-posts.\n", encoding="utf-8")
    return pack_dir
