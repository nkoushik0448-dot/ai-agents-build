"""Offline tests: ranker dedupe, fact-check guardrails, approval gate.
Run: python3 tests/test_pipeline.py   (no network, no API key needed)
"""
import csv
import io
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import approval, factcheck, llm, ranker  # noqa: E402
from core.models import Draft, Item  # noqa: E402

TEAM = ROOT / "agents" / "team_canada"
LINKEDIN = ROOT / "agents" / "linkedin_brand"


def test_ranker_dedupes_and_scores():
    items = [Item("YS Jagan in Pulivendula", "https://a.example/1", "s"),
             Item("YS Jagan in Pulivendula", "https://a.example/2", "s"),
             Item("Weather in Toronto", "https://a.example/3", "s")]
    ranked = ranker.rank(items, ["YS Jagan"], top_n=3)
    assert len(ranked) == 2 and ranked[0].score > ranked[1].score


def test_factcheck_team_rules():
    good = Draft("team_canada", "Jagan news",
                 "Update 🙏 **YS JAGAN 2.0 TEAM CANADA** Source: https://x.example/1",
                 ["https://x.example/1"])
    assert factcheck.check(good, TEAM).factcheck_warnings == []
    bad = Draft("team_canada", "Jagan news",
                "We are not affiliated. 5000 people came.", [])
    w = factcheck.check(bad, TEAM).factcheck_warnings
    assert any("NO SOURCE" in x for x in w)
    assert any("not affiliated" in x for x in w)
    assert any("**YS JAGAN 2.0 TEAM CANADA**" in x for x in w)
    assert any("5000" in x for x in w)


def test_factcheck_linkedin_no_invented_claims():
    bad = Draft("linkedin_brand", "AI news",
                "I led the AI team. Source: https://x.example/2",
                ["https://x.example/2"])
    w = factcheck.check(bad, LINKEDIN).factcheck_warnings
    assert any("led the AI team" in x for x in w)


def test_approval_gate_only_exports_approved():
    with tempfile.TemporaryDirectory() as td:
        agent_dir = Path(td)
        drafts = [Draft("team_canada", "A", "body A", ["https://x.example/a"]),
                  Draft("team_canada", "B", "body B", ["https://x.example/b"])]
        sheet = approval.write_sheet(agent_dir, drafts)
        rows = list(csv.DictReader(sheet.open(encoding="utf-8")))
        assert all(r["status"] == "pending" for r in rows)  # human gate default
        rows[0]["status"] = "approved"
        with sheet.open("w", newline="", encoding="utf-8") as f:
            wtr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            wtr.writeheader()
            wtr.writerows(rows)
        pack = approval.export_approved(agent_dir, sheet)
        exported = sorted(p.name for p in pack.glob("*.txt"))
        assert exported == [f"{rows[0]['id']}.txt"]


def test_openrouter_provider_mocked_http():
    old = {k: os.environ.get(k) for k in
           ("OPENROUTER_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY",
            "LLM_PROVIDER", "LLM_MODEL")}
    captured = {}

    class FakeResp(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): self.close()

    def fake_urlopen(req, timeout=0):
        captured["url"] = req.full_url
        captured["body"] = json.loads(req.data)
        captured["auth"] = req.headers.get("Authorization", "")
        return FakeResp(json.dumps(
            {"choices": [{"message": {"content": " draft "}}]}).encode())

    real = llm.urllib.request.urlopen
    try:
        os.environ.update(OPENROUTER_API_KEY="test-key",
                          LLM_PROVIDER="openrouter")
        os.environ.pop("LLM_MODEL", None)
        llm.urllib.request.urlopen = fake_urlopen
        text, provider = llm.complete("sys", "user")
        assert (text, provider) == ("draft", "openrouter")
        assert captured["url"] == "https://openrouter.ai/api/v1/chat/completions"
        assert captured["body"]["model"] == "openai/gpt-4o-mini"
        assert captured["auth"] == "Bearer test-key"
    finally:
        llm.urllib.request.urlopen = real
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.update({k: v})


if __name__ == "__main__":
    for name, fn in sorted(dict(globals()).items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
    print("All tests passed.")
