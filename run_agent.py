#!/usr/bin/env python3
"""Run one agent:  python3 run_agent.py team_canada | linkedin_brand
Export approved:  python3 run_agent.py team_canada --export approval/approval-YYYY-MM-DD.csv
Nothing is auto-posted. Drafts wait in the approval sheet for Koushik.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from core import approval, pipeline  # noqa: E402

AGENTS = {"team_canada", "linkedin_brand"}


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in AGENTS:
        print(__doc__)
        return 2
    agent = sys.argv[1]
    agent_dir = ROOT / "agents" / agent
    if "--export" in sys.argv:
        sheet = Path(sys.argv[sys.argv.index("--export") + 1])
        if not sheet.is_absolute():
            sheet = agent_dir / sheet
        pack = approval.export_approved(agent_dir, sheet)
        print(f"Ready-to-post pack: {pack}")
        return 0
    state = pipeline.run(agent, agent_dir)
    print("\n".join(state["log"]))
    for d in state["drafts"]:
        print(f"\n--- [{d.status}] {d.headline}")
        print(d.body)
        if d.factcheck_warnings:
            print("⚠ " + " | ".join(d.factcheck_warnings))
        print(f"image: {d.image_path}")
    print(f"\nApproval sheet: {state['sheet']}")
    print("Set status=approved in the sheet, then re-run with --export. Nothing auto-posts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
