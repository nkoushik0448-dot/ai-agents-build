"""Pipeline: Collector -> Ranker -> Drafter -> Fact-check -> Image ->
Approval gate -> Logger. Built as a LangGraph StateGraph when langgraph
is installed (pip install -r requirements.txt); otherwise the identical
nodes run sequentially so the project works before dependencies land.
The graph shape is the same either way — that is the portfolio point.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict

from . import approval, collector, drafter, factcheck, image_template, ranker
from .models import Draft, Item, now_iso


class State(TypedDict, total=False):
    agent: str
    agent_dir: str
    items: list
    ranked: list
    drafts: list
    log: list
    sheet: str


def _cfg(agent_dir: Path) -> dict:
    return json.loads((agent_dir / "config.json").read_text(encoding="utf-8"))


def node_collect(state: State) -> State:
    items, log = collector.collect(Path(state["agent_dir"]))
    return {"items": items, "log": state.get("log", []) + log}


def node_rank(state: State) -> State:
    cfg = _cfg(Path(state["agent_dir"]))
    ranked = ranker.rank(state["items"], cfg["keywords"], cfg["drafts_per_run"])
    return {"ranked": ranked,
            "log": state["log"] + [f"RANK top {len(ranked)} of {len(state['items'])} items"]}


def node_draft(state: State) -> State:
    agent_dir = Path(state["agent_dir"])
    drafts = [drafter.draft(state["agent"], agent_dir, it) for it in state["ranked"]]
    return {"drafts": drafts,
            "log": state["log"] + [f"DRAFT {len(drafts)} drafts ({drafts[0].drafter if drafts else 'none'})"]}


def node_factcheck(state: State) -> State:
    agent_dir = Path(state["agent_dir"])
    drafts = [factcheck.check(d, agent_dir) for d in state["drafts"]]
    flagged = sum(1 for d in drafts if d.factcheck_warnings)
    return {"drafts": drafts,
            "log": state["log"] + [f"FACTCHECK {flagged}/{len(drafts)} drafts flagged"]}


def node_image(state: State) -> State:
    agent_dir = Path(state["agent_dir"])
    cfg = _cfg(agent_dir)
    stamp = now_iso()[:10]
    for i, d in enumerate(state["drafts"], 1):
        out = agent_dir / "output" / f"{stamp}-{i}-{d.id}.jpg"
        if state["agent"] == "team_canada":
            logo = Path(cfg["logo_path"]).expanduser()
            image_template.team_poster(d.headline, logo, out)
        else:
            image_template.linkedin_card(d.headline, out)
        d.image_path = str(out)
    return {"drafts": state["drafts"],
            "log": state["log"] + [f"IMAGE {len(state['drafts'])} cards rendered"]}


def node_approval(state: State) -> State:
    sheet = approval.write_sheet(Path(state["agent_dir"]), state["drafts"])
    return {"sheet": str(sheet),
            "log": state["log"] + [f"APPROVAL sheet: {sheet} (all pending — human gate)"]}


NODES = [("collect", node_collect), ("rank", node_rank), ("draft", node_draft),
         ("factcheck", node_factcheck), ("image", node_image),
         ("approval", node_approval)]


def run(agent: str, agent_dir: Path) -> State:
    state: State = {"agent": agent, "agent_dir": str(agent_dir), "log": []}
    try:
        from langgraph.graph import END, StateGraph
        graph = StateGraph(State)
        for name, fn in NODES:
            graph.add_node(name, fn)
        graph.set_entry_point(NODES[0][0])
        for (a, _), (b, _) in zip(NODES, NODES[1:]):
            graph.add_edge(a, b)
        graph.add_edge(NODES[-1][0], END)
        state = graph.compile().invoke(state)
        state["log"].append("ENGINE LangGraph StateGraph")
    except ImportError:
        for _name, fn in NODES:
            state.update(fn(state))
        state["log"].append("ENGINE sequential fallback (install langgraph: pip install -r requirements.txt)")
    log_path = agent_dir / "logs" / f"run-{now_iso()[:10]}.log"
    log_path.parent.mkdir(exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(f"\n== {now_iso()} {agent} ==\n" + "\n".join(state["log"]) + "\n")
    return state
