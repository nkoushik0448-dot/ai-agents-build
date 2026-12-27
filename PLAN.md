# Two Morning Social Agents v1 — Build Plan
Chosen by Koushik Dec 26, 2026: build TWO DIFFERENT agents tomorrow morning (Sun Dec 27, 2026, America/Toronto) — corrected from his earlier "both in one agent" pick minutes before. Start time: 9:00 AM (chosen by Koushik; kickoff scheduled in the "ai agents build" chat).

## Two separate agents, one shared core library
Each agent is its own project folder with its own sources, voice profile, templates, approval sheet, and logs — fully independent to run, change, or sell separately. They import the same core pipeline code (Collector -> Ranker -> Drafter -> Fact-check -> Image/template -> Approval gate -> Ready-to-post pack -> Logger) so we build the engine once and configure it twice.
No auto-posting ever in v1. Koushik approves and posts himself.

### Agent 1: YS JAGAN 2.0 TEAM CANADA
- Sources: Sakshi e-paper headlines, YSRCP/YS Jagan news, team updates Koushik provides
- Output: 2-3 draft posts/day, Telugu/English, softer respectful tone, team name bold in captions
- Image: template poster, team logo placed whole/uncut programmatically (never AI-redrawn), exact faces only
- Guardrails: every claim source-linked; no old-group promotion without his approval/timing; nothing auto-sent

### Agent 2: Personal LinkedIn / AI job-search brand
- Sources: AI engineering news, LangGraph/agents releases, Guidewire-to-AI transition angles, his own build progress
- Output: 1 LinkedIn draft/day in his voice; honest framing (course-trained + building in public, no invented production claims)
- Image: simple text card template
- Guardrails: no invented metrics/employers/dates; claims defensible in interview

## Stack
Python + LangGraph (main, portfolio-grade for AI roles). LLM API: OpenAI or Claude (Koushik's key). News: RSS + search API free tier. Approval: Google Sheet or local page. n8n = quick alternative only.

## Tomorrow session (~3 hrs; core built once, configured twice)
1. 0:00-0:20 Setup: two project folders + shared core, keys, two voice-profile files
2. 0:20-1:00 Core collector + ranker; Agent 1 sources (Sakshi/YSRCP), Agent 2 sources (AI news)
3. 1:00-1:40 Core drafter + fact-check (source link required per claim); per-agent prompts
4. 1:40-2:10 Image templates (Agent 1 logo whole/uncut poster; Agent 2 LinkedIn card)
5. 2:10-2:30 Approval gate + ready-to-post pack export, separate sheet per agent
6. 2:30-3:00 Live run of BOTH agents on real morning news, fixes, READMEs

## Later versions
v2: scheduling via official platform APIs after approvals; analytics feedback loop
v3: DM reply drafts (approval-first; platform rules make full automation risky)
