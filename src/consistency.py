"""How often does each setup give the same answer twice? (test set, run1 vs run2)"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETUPS = ["A_native", "B_dense", "C_sparse"]
FIELDS = ["hook_type", "format", "angle", "cta", "face_first_second"]

with open(ROOT / "data" / "manifest.csv", newline="") as f:
    test_ids = {r["ad_id"] for r in csv.DictReader(f) if r["split"].strip() == "test"}

print("setup | n | " + " | ".join(FIELDS) + " | all_fields_same")
for s in SETUPS:
    r1 = ROOT / "outputs" / s / "run1"
    r2 = ROOT / "outputs" / s / "run2"
    ids = sorted(i for i in test_ids
                 if (r1 / f"{i}.json").exists() and (r2 / f"{i}.json").exists())
    if not ids:
        continue
    t1 = {i: json.loads((r1 / f"{i}.json").read_text())["tags"] for i in ids}
    t2 = {i: json.loads((r2 / f"{i}.json").read_text())["tags"] for i in ids}

    per_field = [sum(t1[i][f] == t2[i][f] for i in ids) / len(ids) for f in FIELDS]
    all_same = sum(all(t1[i][f] == t2[i][f] for f in FIELDS) for i in ids) / len(ids)
    print(f"{s} | {len(ids)} | " + " | ".join(f"{v:.2f}" for v in per_field)
          + f" | {all_same:.2f}")

    flips = [(i, f, t1[i][f], t2[i][f]) for i in ids for f in FIELDS if t1[i][f] != t2[i][f]]
    for i, f, a, b in flips:
        print(f"    {i} {f}: {a} -> {b}")