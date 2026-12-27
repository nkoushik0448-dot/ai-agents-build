# Two Morning Social Agents v1

Two **different** agents, one shared core library. Built Dec 27, 2026
session (plan: `PLAN.md`). **No auto-posting in v1 — Koushik approves
and posts himself. The human approval gate is mandatory.**

| | Agent 1 | Agent 2 |
|---|---|---|
| Folder | `agents/team_canada/` | `agents/linkedin_brand/` |
| For | **YS JAGAN 2.0 TEAM CANADA** | Koushik's LinkedIn / AI job-search brand |
| Output | 2–3 draft posts/run, Telugu/English, softer respectful tone, team name bold, logo whole/uncut poster | 1 LinkedIn draft/run, honest building-in-public framing, text card |
| Sources | YS Jagan/YSRCP news (Google News RSS), Sakshi e-paper + WhatsApp channels (manual — login/no-web-posts, never invented), team updates he adds | AI/LangGraph news, LangGraph GitHub releases, his own build progress |
| Guardrails | source link per claim; affiliated team, never "not affiliated"; no old-group promotion without his approval/timing | no invented production claims/metrics/employers/dates; course-trained framing |

## Pipeline (shared `core/`)
Collector → Ranker → Drafter → Fact-check → Image template →
**Approval gate** → Ready-to-post pack → Logger

Built as a LangGraph `StateGraph` when `langgraph` is installed;
otherwise the identical nodes run sequentially (logged either way).

## Run it
```bash
pip install -r requirements.txt        # langgraph + Pillow
cp .env.example .env                   # then add ONE key via secure entry
# Recommended: OPENROUTER_API_KEY (one key -> GPT/Claude/Gemini/Llama,
# LLM_MODEL picks the slug, default openai/gpt-4o-mini). Same key can
# also power the Runbook demo's OpenRouter provider.
export $(grep -v '^#' .env | xargs)    # or set the var in your shell

python3 run_agent.py team_canada       # drafts -> agents/team_canada/approval/
python3 run_agent.py linkedin_brand
```
No key yet? It still runs end to end with clearly-labelled **mock drafts**
so you can test the approval flow first.

## Approve & export
1. Open `agents/<agent>/approval/approval-YYYY-MM-DD.csv`.
2. Read each draft + fact-check warnings. Set `status` to `approved` or `rejected`. Edit `body` freely.
3. `python3 run_agent.py team_canada --export approval/approval-YYYY-MM-DD.csv`
4. Post the pack in `agents/<agent>/output/ready-YYYY-MM-DD/` yourself.

## Add your own items
Paste headlines/updates into `agents/<agent>/manual_items.json`:
`[{"title": "...", "url": "https://...", "source": "Sakshi e-paper", "summary": "..."}]`

## Tests
```bash
python3 -m pytest tests/ -q     # or: python3 tests/test_pipeline.py
```

## Later
v2: scheduling via official platform APIs *after* approval; analytics loop.
v3: DM reply drafts (approval-first).
