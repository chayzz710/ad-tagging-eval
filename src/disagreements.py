import csv, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
SETUPS = ["A_native", "B_dense", "C_sparse"]
FIELDS = ["hook_type", "format", "angle", "cta"]

truth = {r["ad_id"]: r for r in csv.DictReader(open(ROOT / "labels/ground_truth.csv"))}
for ad, t in truth.items():
    for f in FIELDS:
        preds = []
        for s in SETUPS:
            p = ROOT / f"outputs/{s}/run1/{ad}.json"
            preds.append(json.load(open(p))["tags"][f] if p.exists() else "-")
        gt = t[f].strip()
        if any(p != gt for p in preds):
            print(f"{ad} {f:10} truth={gt:18} A={preds[0]:18} B={preds[1]:18} C={preds[2]}")