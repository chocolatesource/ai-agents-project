import time

import pytest

from app import graph, retry
from app.faults import ContractDrift, FaultPlan, ServerError


@pytest.fixture(autouse=True)
def _isolated_audit_trail(tmp_path, monkeypatch):
    """Tests must never write rows into the real artifacts/approvals.jsonl."""
    monkeypatch.setattr(graph, "repo_root", lambda: tmp_path)


def test_drift_is_not_retried():
    calls = []
    def fn():
        calls.append(1); return {"amount_eur": 60}
    def validate(v):
        if "fee_eur" not in v:
            raise ContractDrift("renamed")
    res = retry.call_with_policy(fn, policy=retry.StepPolicy(attempts=3, base_delay=0),
                                 validate=validate)
    assert len(calls) == 1 and res.outcome == "degraded"


def test_flaky_is_retried_then_succeeds():
    plan = FaultPlan.parse("t:flaky@1.0")
    res = retry.call_with_policy(lambda: plan.apply("t", 5),
                                 policy=retry.StepPolicy(attempts=3, base_delay=0))
    assert res.ok and res.tries == 2


def test_elapsed_cap_stops_the_ladder():
    def boom():
        raise ServerError("500")
    res = retry.call_with_policy(boom, policy=retry.StepPolicy(
        attempts=10, base_delay=1.0, jitter=False, max_elapsed=0.5))
    assert res.tries == 1


def test_a_timed_out_case_cannot_be_approved_later():
    payload = {"action": "submit_case", "case_id": "U-9", "arguments": {},
               "evidence": [], "missing": []}
    assert graph.request_approval(payload, timeout=0.1)["verdict"] == "timeout"
    with pytest.raises(LookupError):
        graph.finish_approval("U-9", {"verdict": "approve", "by": "late"})


def _submit_run(monkeypatch, decision, missing=False):
    from app import pipeline

    class Rec:
        quote = "The badge reader is broken."
        def model_dump(self):
            return {"category": "facilities", "urgency": "high", "quote": self.quote}
    monkeypatch.setattr(pipeline.extractor, "extract",
                        lambda client, system, text, *a, **k: (Rec(), {}))
    if missing:
        monkeypatch.setattr(pipeline, "_recall",
                            lambda run, subject, text: run.missing.append("memory") or [])
    monkeypatch.setattr(pipeline.graph, "request_approval",
                        lambda payload, unattended=False, **kw: decision)
    return pipeline.handle("The badge reader is broken.", route="request",
                           persist=False, unattended=True)


def test_edit_submits_the_edited_arguments_through_the_full_route(monkeypatch):
    trace = _submit_run(monkeypatch, {"verdict": "edit", "by": "a.muller",
                        "arguments": {"category": "facilities", "urgency": "low"}})
    assert "urgency low" in trace.output and trace.outcome == "ok"


def test_degraded_and_blocked_replies_name_what_is_missing(monkeypatch):
    ok = _submit_run(monkeypatch, {"verdict": "approve", "by": "a"}, missing=True)
    assert "missing memory" in ok.output.lower()
    blocked = _submit_run(monkeypatch, {"verdict": "timeout", "by": "system"}, missing=True)
    assert blocked.outcome == "blocked" and "Missing: memory" in blocked.output


def test_unattended_gate_returns_timeout_immediately():
    t = time.time()
    r = graph.request_approval({"action": "submit_case", "case_id": "U-1",
                                "arguments": {}, "evidence": [], "missing": []},
                               unattended=True)
    assert r["verdict"] == "timeout" and time.time() - t < 0.5


def test_unanswered_approval_times_out(monkeypatch):
    """A terminal is attached but nobody types: the timeout fires."""
    import io, sys
    class Tty(io.StringIO):
        def isatty(self): return True
        def readline(self, *a): time.sleep(5); return ""
    monkeypatch.setattr(sys, "stdin", Tty())
    monkeypatch.setattr("builtins.input", lambda *_: time.sleep(5) or "approve")
    t = time.time()
    r = graph.request_approval({"action": "submit_case", "case_id": "U-2",
                                "arguments": {}, "evidence": [], "missing": []},
                               timeout=0.3)
    assert r["verdict"] == "timeout" and time.time() - t < 2
