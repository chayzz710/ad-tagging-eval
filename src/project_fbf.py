"""Project the token cost of true frame-by-frame (every frame) from measured runs."""
import csv, json
from pathlib import Path
from statistics import median
import cv2

ROOT = Path(__file__).resolve().parent.parent
proc = json.loads((ROOT / "data/processed.json").read_text())
with open(ROOT / "data/manifest.csv", newline="") as f:
    rows = [r for r in csv.DictReader(f) if r["split"].strip() == "test"]

def tokens(setup, ad):
    return json.loads((ROOT / f"outputs/{setup}/run1/{ad}.json").read_text())["input_tokens"]

out = []
for r in rows:
    ad, p = r["ad_id"], proc[r["ad_id"]]
    n_dense, n_sparse = len(p["dense_frames"]), len(p["sparse_frames"])
    if n_dense == n_sparse:
        continue
    b, c = tokens("B_dense", ad), tokens("C_sparse", ad)
    per_image = (b - c) / (n_dense - n_sparse)   # cancels prompt + transcript
    overhead = b - per_image * n_dense
    cap = cv2.VideoCapture(str(ROOT / "data/videos" / r["filename"]))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); cap.release()
    out.append((ad, per_image, total_frames, overhead + per_image * total_frames,
                tokens("A_native", ad), b, c))

print("ad | tokens/image | total frames | projected FBF | A | B | C")
for o in out:
    print(f"{o[0]} | {o[1]:.0f} | {o[2]} | {o[3]:,.0f} | {o[4]:,} | {o[5]:,} | {o[6]:,}")
fbf = median(o[3] for o in out)
print(f"\nMedian projected frame-by-frame tokens/ad: {fbf:,.0f}")
print(f"  vs native video: {fbf / median(o[4] for o in out):.0f}x")
print(f"  vs dense frames: {fbf / median(o[5] for o in out):.0f}x")
print(f"  vs sparse frames: {fbf / median(o[6] for o in out):.0f}x")