"""Run setups A (native video), B (dense frames), C (sparse frames) on every ad.

Usage:  python src/run_setups.py --setup A_native --run 1
        python src/run_setups.py --setup all --run 1
Needs GEMINI_API_KEY. Writes outputs/<setup>/run<k>/<ad_id>.json
Same model for all setups, so the only thing that changes is the input.
"""
import argparse
import csv
import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=True)

from google import genai
from google.genai import errors, types

from prompt import build_prompt
from schema import AdTags

ROOT = Path(__file__).resolve().parent.parent
MODEL = os.environ.get("MODEL", "gemini-2.5-flash")  # check current model names
SETUPS = ["A_native", "B_dense", "C_sparse"]

client = genai.Client(
    http_options=types.HttpOptions(
        timeout=90_000,  # milliseconds: give up on a call after 90s
        retry_options=types.HttpRetryOptions(attempts=1),  # no hidden SDK retries
    )
)

def upload_video(path: Path):
    f = client.files.upload(file=str(path))
    while f.state.name == "PROCESSING":
        time.sleep(2)
        f = client.files.get(name=f.name)
    if f.state.name != "ACTIVE":
        raise RuntimeError(f"upload failed for {path.name}: {f.state.name}")
    return f


def frame_parts(frames: list[dict], transcript: str) -> list:
    parts = []
    for fr in frames:
        parts.append(f"t={fr['t']}s")
        parts.append(types.Part.from_bytes(
            data=(ROOT / fr["path"]).read_bytes(), mime_type="image/jpeg"))
    parts.append("TRANSCRIPT:\n" + (transcript or "(no speech)"))
    return parts

def thinking_config():
    if "2.5" in MODEL:
        return types.ThinkingConfig(thinking_budget=0)
    return types.ThinkingConfig(thinking_level="low")


def generate_with_retry(contents, max_tries=5):
    for attempt in range(max_tries):
        try:
            start = time.time()
            resp = client.models.generate_content(
                model=MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=AdTags,
                    temperature=0,
                    thinking_config=thinking_config(),
                ),
            )
            return resp, time.time() - start, attempt
        except Exception as e:
            retryable = (
                (isinstance(e, errors.APIError) and e.code in (429, 500, 503))
                or "timeout" in type(e).__name__.lower()
            )
            if retryable and attempt < max_tries - 1:
                wait = 10 * 2 ** attempt
                print(f"  {type(e).__name__}, retrying in {wait}s")
                time.sleep(wait)
            else:
                raise

def tag_ad(setup: str, row: dict, proc: dict) -> dict:
    if setup == "A_native":
        contents = [upload_video(ROOT / "data" / "videos" / row["filename"])]
    elif setup == "B_dense":
        contents = frame_parts(proc["dense_frames"], proc["transcript"])
    else:
        contents = frame_parts(proc["sparse_frames"], proc["transcript"])
    contents.append(build_prompt(setup))

    start = time.time()
    resp, latency, retries = generate_with_retry(contents)
    latency = time.time() - start
    usage = resp.usage_metadata
    return {
        "tags": json.loads(resp.text),
        "latency_s": round(latency, 2),  # model call only; upload time excluded
        "retries": retries,
        "input_tokens": usage.prompt_token_count,
        "output_tokens": usage.candidates_token_count,
        "model": MODEL,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--setup", default="all", choices=SETUPS + ["all"])
    ap.add_argument("--run", type=int, default=1)
    ap.add_argument("--split", default="all", choices=["dev", "test", "all"])
    args = ap.parse_args()

    processed = json.loads((ROOT / "data" / "processed.json").read_text())
    with open(ROOT / "data" / "manifest.csv", newline="") as f:
        rows = [r for r in csv.DictReader(f)
                if args.split == "all" or r["split"] == args.split]

    for setup in SETUPS if args.setup == "all" else [args.setup]:
        out_dir = ROOT / "outputs" / setup / f"run{args.run}"
        out_dir.mkdir(parents=True, exist_ok=True)
        for row in rows:
            ad_id = row["ad_id"]
            out = out_dir / f"{ad_id}.json"
            if out.exists() or ad_id not in processed:
                continue
            try:
                result = tag_ad(setup, row, processed[ad_id])
                out.write_text(json.dumps(result, indent=2))
                print(f"{setup} {ad_id}: {result['tags']['hook_type']} / "
                      f"{result['tags']['format']} ({result['latency_s']}s)")
            except Exception as e:  # keep going; rerun later fills gaps
                print(f"{setup} {ad_id} FAILED: {e}")
            time.sleep(1)  # be gentle with free-tier rate limits


if __name__ == "__main__":
    main()
