"""Run the receipt-photo extractions (artifacts/week09_photo.json) through the
app's own run_checks and code_triage. No model call: it reads the saved fields."""
import json
from pathlib import Path

from app.checks import code_triage, run_checks

d = json.loads((Path(__file__).resolve().parents[3] / "artifacts" / "week09_photo.json").read_text())
rows = []
for r in d["rows"]:
    rep = run_checks(r["fields"])
    ok, why = code_triage(r["fields"], rep)
    rows.append({"variant": r["variant"], "may_skip_gate": ok, "reason": why, "fired": rep.fired})
    print(f"{r['variant']:<22} may_skip_gate={ok}  {why}")
out = Path(__file__).resolve().parents[3] / "artifacts" / "week09_photo_triage.json"
out.write_text(json.dumps(rows, indent=1))
