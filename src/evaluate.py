"""Day 2: accuracy per field per setup, on the held-out test split.

Usage:  python src/evaluate.py --run 1
Fill PRICE_* from the model's pricing page to get cost per ad.
"""
import argparse
import csv
import json
from pathlib import Path
from statistics import mean

from schema import SCORED_FIELDS

ROOT = Path(__file__).resolve().parent.parent
SETUPS = ["A_native", "B_dense", "C_sparse"]
PRICE_IN_PER_M = 0.0   # USD per 1M input tokens  -> fill in
PRICE_OUT_PER_M = 0.0  # USD per 1M output tokens -> fill in


def norm(v):
    return str(v).strip().lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--split", default="test")
    args = ap.parse_args()

    with open(ROOT / "data" / "manifest.csv", newline="") as f:
        split_ids = {r["ad_id"] for r in csv.DictReader(f) if r["split"] == args.split}
    with open(ROOT / "labels" / "ground_truth.csv", newline="") as f:
        truth = {r["ad_id"]: r for r in csv.DictReader(f) if r["ad_id"] in split_ids}

    rows = []
    for setup in SETUPS:
        d = ROOT / "outputs" / setup / f"run{args.run}"
        preds = {p.stem: json.loads(p.read_text()) for p in d.glob("*.json")} if d.exists() else {}
        ids = [i for i in truth if i in preds]
        if not ids:
            continue
        row = {"setup": setup, "n": len(ids)}
        for field in SCORED_FIELDS:
            row[field] = round(mean(
                norm(preds[i]["tags"][field]) == norm(truth[i][field]) for i in ids), 3)
        row["avg_latency_s"] = round(mean(preds[i]["latency_s"] for i in ids), 2)
        row["avg_input_tokens"] = int(mean(preds[i]["input_tokens"] for i in ids))
        row["cost_per_ad_usd"] = round(mean(
            preds[i]["input_tokens"] / 1e6 * PRICE_IN_PER_M
            + preds[i]["output_tokens"] / 1e6 * PRICE_OUT_PER_M for i in ids), 5)
        rows.append(row)

    if not rows:
        print("no matching predictions yet")
        return
    cols = list(rows[0].keys())
    print(" | ".join(cols))
    for r in rows:
        print(" | ".join(str(r[c]) for c in cols))
    with open(ROOT / "outputs" / f"results_run{args.run}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
