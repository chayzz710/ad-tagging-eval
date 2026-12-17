"""Copy downloaded ads into data/videos/ as adNNN.mp4 and add rows to data/manifest.csv.

Expects filenames like: 2026-12-15_The_Dave_App_853378954405725.mp4
  -> brand "Dave", library_id 853378954405725

Usage:
  python src/add_ads.py "C:\\Users\\gk222\\Downloads\\new_ads" --dry-run   # preview
  python src/add_ads.py "C:\\Users\\gk222\\Downloads\\new_ads"             # do it
"""
import argparse
import csv
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIDEOS = ROOT / "data" / "videos"
MANIFEST = ROOT / "data" / "manifest.csv"
FIELDS = ["ad_id", "brand", "library_id", "ad_url", "started_running",
          "days_running", "filename", "split", "notes"]
NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})_(.+)_(\d{6,})$")

# Optional manual fixes if the automatic brand name looks wrong
BRAND_ALIASES = {
    # "EarnIn_Inc": "EarnIn",
}


def clean_brand(raw: str) -> str:
    if raw in BRAND_ALIASES:
        return BRAND_ALIASES[raw]
    words = raw.split("_")
    if words and words[0].lower() == "the":
        words = words[1:]
    if len(words) > 1 and words[-1].lower() in ("app", "inc", "llc"):
        words = words[:-1]
    return " ".join(words)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="folder with the downloaded .mp4 files")
    ap.add_argument("--split", default="test")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    rows = list(csv.DictReader(open(MANIFEST, newline="", encoding="utf-8")))
    existing_ids = {r["library_id"] for r in rows if r.get("library_id")}
    nums = [int(m.group(1)) for r in rows if (m := re.match(r"ad(\d+)", r["ad_id"]))]
    nums += [int(m.group(1)) for p in VIDEOS.glob("ad*.mp4")
             if (m := re.match(r"ad(\d+)", p.stem))]
    next_num = max(nums, default=0) + 1

    new_rows = []
    for path in sorted(Path(args.src).glob("*.mp4")):
        m = NAME_RE.match(path.stem)
        if not m:
            print(f"SKIP (name not recognised): {path.name}")
            continue
        _, raw_brand, lib_id = m.groups()
        if lib_id in existing_ids:
            print(f"SKIP (already in manifest): {path.name}")
            continue
        ad_id = f"ad{next_num:03d}"
        row = {
            "ad_id": ad_id,
            "brand": clean_brand(raw_brand),
            "library_id": lib_id,
            "ad_url": f"https://www.facebook.com/ads/library/?id={lib_id}",
            "started_running": "",
            "days_running": "",
            "filename": f"{ad_id}.mp4",
            "split": args.split,
            "notes": "",
        }
        print(f"{path.name}  ->  {ad_id}.mp4  ({row['brand']})")
        if not args.dry_run:
            shutil.copy2(path, VIDEOS / row["filename"])
        new_rows.append(row)
        existing_ids.add(lib_id)
        next_num += 1

    if args.dry_run:
        print(f"\nDry run: {len(new_rows)} ads would be added. Nothing changed.")
        return
    if new_rows:
        text = MANIFEST.read_text(encoding="utf-8")
        with open(MANIFEST, "a", newline="", encoding="utf-8") as f:
            if text and not text.endswith("\n"):
                f.write("\n")
            csv.DictWriter(f, fieldnames=FIELDS).writerows(new_rows)
    print(f"\nAdded {len(new_rows)} ads to {MANIFEST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()