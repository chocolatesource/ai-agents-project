"""Checklist item 12: a side effect ABOVE the interrupt runs twice.

    python 03_duplicate.py start
    python 03_duplicate.py resume

The node writes one line to an outside file before it calls interrupt().
The checkpointed state records nothing about that write, so the only honest
count is the file's.
"""
import sys
from pathlib import Path
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

OUT = Path(__file__).resolve().parents[3] / "artifacts" / "week08_duplicate_effect.log"
DB = OUT.with_suffix(".sqlite")


class S(TypedDict):
    side_effects: list[str]


def node(state: S) -> dict:
    with OUT.open("a") as f:                 # the WRONG place for a write
        f.write("EMAIL SENT to resident\n")
    decision = interrupt({"action": "submit_case"})
    return {"side_effects": ["email sent (as recorded in state)"]}


def main() -> int:
    mode = sys.argv[1]
    cfg = {"configurable": {"thread_id": "dup"}}
    if mode == "start":
        OUT.unlink(missing_ok=True); DB.unlink(missing_ok=True)
    with SqliteSaver.from_conn_string(str(DB)) as saver:
        g = StateGraph(S); g.add_node("n", node)
        g.add_edge(START, "n"); g.add_edge("n", END)
        g = g.compile(checkpointer=saver)
        if mode == "start":
            g.invoke({"side_effects": []}, cfg)
        else:
            out = g.invoke(Command(resume={"verdict": "approve"}), cfg)
            lines = OUT.read_text().splitlines()
            print(f"executed (file lines): {len(lines)}")
            print(f"recorded in state:     {len(out['side_effects'])}")
    return 0


raise SystemExit(main())
