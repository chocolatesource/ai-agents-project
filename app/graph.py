"""Stage: the human approval gate (week 8, written for this application).

One gated step: submitting a case, because it is the one irreversible thing
the application does. Everything else is retryable or reversible, and gating
it would only train the approver to click through.

`request_approval(payload, unattended)` runs a one-node LangGraph whose node
does nothing but call `interrupt(payload)`: above the interrupt, read only,
because a node re-executes from its first line on resume and whatever it
wrote before asking would happen twice (see labs/week08/starter/03_duplicate.py).

Unanswered approvals: after APPROVAL_TIMEOUT_S, or immediately when
`unattended` (batch mode, week 10), the verdict is "timeout" and nothing is
submitted. That protects the resident from a case filed with nobody having
looked at it; the cost is a case that waits, which is recoverable.

The payload carries the exact arguments and the evidence, never a summary
the model wrote. The decision record goes to artifacts/approvals.jsonl.
"""

from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from project.trace import repo_root

APPROVAL_TIMEOUT_S = 120.0
DB = Path("artifacts") / "approvals.sqlite"
LOG = Path("artifacts") / "approvals.jsonl"


class _State(TypedDict, total=False):
    decision: dict


def _ask(state: _State) -> dict:
    # Nothing above this line writes.
    return {"decision": interrupt(state["decision"])}


def _build(saver):
    g = StateGraph(_State)
    g.add_node("ask", _ask)
    g.add_edge(START, "ask")
    g.add_edge("ask", END)
    return g.compile(checkpointer=saver)


def _read_human(payload: dict, timeout: float) -> dict | None:
    """Ask on the terminal. None if nobody answers in time or no terminal."""
    if not sys.stdin or not sys.stdin.isatty():
        return None
    print("\nAPPROVAL NEEDED:", json.dumps(payload["arguments"], default=str))
    print("evidence:", payload["evidence"], "| missing:", payload["missing"])
    box: list[str] = []
    t = threading.Thread(
        target=lambda: box.append(input("approve / reject / edit <json>: ")),
        daemon=True)
    t.start()
    t.join(timeout)
    if not box:
        return None
    word, _, rest = box[0].strip().partition(" ")
    if word == "approve":
        return {"verdict": "approve", "by": "terminal"}
    if word == "edit":
        try:
            return {"verdict": "edit", "by": "terminal",
                    "arguments": json.loads(rest)}
        except json.JSONDecodeError:
            return {"verdict": "reject", "by": "terminal"}
    return {"verdict": "reject", "by": "terminal"}


def _log(payload: dict, answer: dict, unattended: bool) -> None:
    root = repo_root()
    record = {"ts": time.time(), "case_id": payload.get("case_id"),
              "unattended": unattended, "verdict": answer["verdict"],
              "by": answer.get("by"), "arguments": payload.get("arguments"),
              "edited": answer.get("arguments") or None}
    (root / LOG).parent.mkdir(parents=True, exist_ok=True)
    with (root / LOG).open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, default=str) + "\n")


def _cfg(case_id) -> dict:
    return {"configurable": {"thread_id": str(case_id)}}


def begin_approval(payload: dict) -> None:
    """Pause the graph at the gate and checkpoint. The process may then exit."""
    db = repo_root() / DB
    db.parent.mkdir(parents=True, exist_ok=True)
    with SqliteSaver.from_conn_string(str(db)) as saver:
        _build(saver).invoke({"decision": payload}, _cfg(payload.get("case_id")))


def finish_approval(case_id: str, answer: dict) -> dict:
    """Resume a paused case, possibly from a different process, and log it."""
    db = repo_root() / DB
    with SqliteSaver.from_conn_string(str(db)) as saver:
        graph = _build(saver)
        snap = graph.get_state(_cfg(case_id))
        if not snap.next:
            raise LookupError(f"nothing is paused for case {case_id!r}")
        payload = snap.tasks[0].interrupts[0].value
        graph.invoke(Command(resume=answer), _cfg(case_id))
    _log(payload, answer, unattended=False)
    return answer


def request_approval(payload: dict, unattended: bool = False,
                     timeout: float | None = None) -> dict:
    timeout = APPROVAL_TIMEOUT_S if timeout is None else timeout
    timeout_answer = {"verdict": "timeout", "by": "system", "arguments": {}}
    if not unattended:
        begin_approval(payload)
        answer = _read_human(payload, timeout) or timeout_answer
        # A timeout also resolves the paused checkpoint, so a late
        # finish_approval() for the same case is refused instead of
        # submitting a case after the fact.
        return finish_approval(str(payload.get("case_id")), answer)
    _log(payload, timeout_answer, unattended)
    return timeout_answer
