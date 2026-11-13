"""Homework: one photographed document of my own, through the sweep.

PHOTO-01.jpg is a phone photo of a German zoo-ticket receipt (Netto 18.00,
Steuer 0.00, Brutto 18.00, no VAT). Truth is read off the paper by me.

    python 04_photo.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks import GROUPS, run_checks
from perturb import SWEEP
from vision import read_group

from project.trace import write_json

IMG = Path(__file__).resolve().parent.parent / "images" / "PHOTO-01.jpg"
TRUTH = {"net": 18.00, "vat": 0.00, "total": 18.00}
rows = []
for variant in SWEEP:
    fields, fails, secs = {}, [], 0.0
    for group, names in GROUPS.items():
        res = read_group(IMG, group, names, variant=variant)
        secs += res.elapsed_s
        if res.ok:
            fields.update(res.fields)
        else:
            fails.append(f"{group}: {res.failure}")
            fields.update({f: None for f in names})
    rep = run_checks(fields)
    got = rep.parsed
    wrong = [k for k in TRUTH if got[k] is not None and abs(got[k] - TRUTH[k]) >= 0.01]
    refused = any(got[k] is None for k in TRUTH)
    outcome = ("WRONG" if wrong and rep.clean else "caught" if wrong
               else "refused" if refused else "read-right")
    rows.append({"variant": variant, "fields": fields, "parsed": got,
                 "checks_fired": rep.fired, "guard_failures": fails,
                 "amounts_outcome": outcome, "seconds": round(secs, 1)})
    print(f"{variant:<22}{outcome:<12}parsed={got}  fired={len(rep.fired)}  {secs:.0f}s")
write_json("artifacts/week09_photo.json", {"image": "PHOTO-01.jpg", "truth": TRUTH, "rows": rows})
