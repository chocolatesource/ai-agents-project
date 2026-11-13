# One-off trial: does think=False return blanks on this setup? Course findings say yes; see DECISIONS.md week 9.
from pathlib import Path
import json, sys, urllib.request
sys.path.insert(0, r"C:\Users\ASUS\..tmp\ai-agents-project")
from pathlib import Path
from app.vision import MODEL, ENDPOINT, SYSTEM, encode, flat_schema, guard
img = Path(r"C:\Users\ASUS\..tmp\ai-agents-project\labs\week09\images\INV-001.png")
fields = ["net_amount", "vat_amount", "total_amount"]
out = {}
for think in (None, False):
    body = {"model": MODEL, "stream": False, "format": flat_schema(fields),
            "options": {"temperature": 0.0},
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": "Read these fields from the invoice: " + ", ".join(fields) + ".",
                          "images": [encode(img)]}]}
    if think is False:
        body["think"] = False
    r = json.loads(urllib.request.urlopen(urllib.request.Request(ENDPOINT, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}), timeout=300).read())
    m = r["message"]
    parsed, why = guard(m.get("content", ""), m.get("thinking", ""), r.get("done_reason", ""), fields)
    out["think=default" if think is None else "think=False"] = {
        "content": m.get("content", "")[:200], "thinking": (m.get("thinking") or "")[:200],
        "done_reason": r.get("done_reason"), "eval_count": r.get("eval_count"),
        "total_s": round(r.get("total_duration", 0) / 1e9, 1), "guard": why or "accepted"}
print(json.dumps(out, indent=1))
