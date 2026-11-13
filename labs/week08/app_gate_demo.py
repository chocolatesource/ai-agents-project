"""Two-process demo of the APPLICATION's gate (app/graph.py), not the starter's.

    python labs/week08/app_gate_demo.py start  CASE-1
    python labs/week08/app_gate_demo.py resume CASE-1 approve
    python labs/week08/app_gate_demo.py resume CASE-2 reject
    python labs/week08/app_gate_demo.py resume CASE-3 edit

Each invocation is its own process. `resume` finds the paused case in
artifacts/approvals.sqlite and appends the decision to artifacts/approvals.jsonl.
"""
import sys

from app import graph

ARGS = {"category": "facilities", "urgency": "high", "due_date": None,
        "quote": "The badge reader at the town hall is broken."}


def main() -> int:
    mode, case = sys.argv[1], sys.argv[2]
    if mode == "start":
        graph.begin_approval({"action": "submit_case", "case_id": case,
                              "arguments": ARGS, "evidence": [ARGS["quote"]],
                              "degraded": False, "missing": []})
        print(f"{case}: paused at the gate, checkpoint written. Process exits.")
        return 0
    if mode == "timer":
        # A terminal is attached but nobody answers: proves the TIMER, not the no-tty shortcut.
        import builtins, io, time
        class Tty(io.StringIO):
            def isatty(self): return True
        sys.stdin = Tty()
        builtins.input = lambda *_: time.sleep(30) or "approve"
        payload = {"action": "submit_case", "case_id": case, "arguments": ARGS,
                   "evidence": [ARGS["quote"]], "degraded": False, "missing": []}
        t0 = time.time()
        out = graph.request_approval(payload, timeout=2.0)
        print(f"{case}: terminal attached, nobody answered; returned after "
              f"{time.time() - t0:.1f}s (timeout was 2.0s) -> {out}")
        return 0
    if mode == "timeout":
        payload = {"action": "submit_case", "case_id": case, "arguments": ARGS,
                   "evidence": [ARGS["quote"]], "degraded": False, "missing": []}
        out = graph.request_approval(payload, timeout=0.5)   # no terminal: unanswered
        print(f"{case}: unanswered approval -> {out}")
        try:
            graph.finish_approval(case, {"verdict": "approve", "by": "late"})
            print(f"{case}: LATE APPROVAL ACCEPTED (bug)")
        except LookupError as exc:
            print(f"{case}: late approval refused -> {exc}")
        return 0
    verdict = sys.argv[3]
    answer = {"verdict": verdict, "by": "a.muller"}
    if verdict == "edit":
        answer["arguments"] = dict(ARGS, urgency="low")
    out = graph.finish_approval(case, answer)
    print(f"{case}: resumed from a different process -> {out}")
    return 0


raise SystemExit(main())
