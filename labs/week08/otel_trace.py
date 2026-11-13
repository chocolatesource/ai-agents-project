"""Homework: one run whose OpenTelemetry trace shows a retry, a fallback and the gate.

    python labs/week08/otel_trace.py

search is faulted with server_error@1.0 (every try fails, so it retries 3x,
then falls back to the cached keyword search). fees is flaky (fails once,
succeeds on the retry). The graph then pauses at the approval gate and a
second invoke resumes it. Spans are written to artifacts/week08_otel_trace.json.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "labs" / "week08" / "starter"))

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter, SpanExportResult

import retry as retry_mod
from faults import FaultPlan
from graph import build, initial
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

spans = []


class Collect(SpanExporter):
    def export(self, batch):
        for s in batch:
            spans.append({"name": s.name, "start_ns": s.start_time,
                          "end_ns": s.end_time,
                          "attributes": {k: v for k, v in s.attributes.items()}})
        return SpanExportResult.SUCCESS


provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(Collect()))
tracer = provider.get_tracer("week08")

# Wrap call_with_policy so each ladder, each attempt and the fallback is a span.
_orig = retry_mod.call_with_policy


def traced(fn, *args, policy, fallback=None, validate=None, **kw):
    name = getattr(fn, "__name__", "step")
    with tracer.start_as_current_span(f"step:{name}") as sp:
        res = _orig(fn, *args, policy=policy, fallback=fallback,
                    validate=validate, **kw)
        for a in res.attempts:
            with tracer.start_as_current_span(f"attempt:{name}#{a.n}") as asp:
                asp.set_attribute("error", a.error or "none")
                asp.set_attribute("slept_s", round(a.slept, 4))
        if res.used_fallback:
            with tracer.start_as_current_span(f"fallback:{name}"):
                pass
        sp.set_attribute("outcome", res.outcome)
        sp.set_attribute("tries", res.tries)
        sp.set_attribute("used_fallback", res.used_fallback)
        return res


import graph as graph_mod
graph_mod.call_with_policy = traced

DB = ROOT / "artifacts" / "week08_otel.sqlite"
DB.unlink(missing_ok=True)
cfg = {"configurable": {"thread_id": "RB-2026-0042"}}
plan = FaultPlan.parse("search:server_error@1.0,fees:flaky@1.0")

with tracer.start_as_current_span("run:RB-2026-0042"):
    with SqliteSaver.from_conn_string(str(DB)) as saver:
        g = build(plan, saver)
        with tracer.start_as_current_span("graph:until-gate"):
            out = g.invoke(initial("RB-2026-0042", "parking vignette"), cfg)
        payload = out["__interrupt__"][0].value
        with tracer.start_as_current_span("gate:approval") as gs:
            gs.set_attribute("action", payload["action"])
            gs.set_attribute("degraded", payload["degraded"])
            gs.set_attribute("missing", "; ".join(payload["missing"]))
            res = g.invoke(Command(resume={"verdict": "approve", "by": "a.muller"}), cfg)
            gs.set_attribute("verdict", res["decision"])   # read from the resumed state

out_path = ROOT / "artifacts" / "week08_otel_trace.json"
out_path.write_text(json.dumps(spans, indent=1))
for s in spans:
    print(f"{s['name']:<28}{s['attributes']}")
print("\nevents:", res["events"])
print("draft :", res["draft"])
