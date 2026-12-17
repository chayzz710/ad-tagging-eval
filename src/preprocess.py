"""Day 1: scenes, pacing, frames (dense + sparse) and transcript for every ad.

Usage:  python src/preprocess.py
Reads data/manifest.csv, writes data/frames/<ad_id>/... and data/processed.json
"""
import csv
import json
import os
import subprocess
from pathlib import Path

from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=True)

import cv2
from scenedetect import ContentDetector, detect

ROOT = Path(__file__).resolve().parent.parent
VIDEOS = ROOT / "data" / "videos"
FRAMES = ROOT / "data" / "frames"
OUT = ROOT / "data" / "processed.json"


def get_duration(path: Path) -> float:
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    n = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    return n / fps


def scene_times(path: Path) -> list[tuple[float, float]]:
    scenes = detect(str(path), ContentDetector())
    return [(s.get_seconds(), e.get_seconds()) for s, e in scenes]


def pacing_bucket(n_scenes: int, duration: float) -> tuple[float, str]:
    cuts_per_10s = max(n_scenes - 1, 0) / duration * 10 if duration else 0
    bucket = "slow" if cuts_per_10s < 2 else "medium" if cuts_per_10s <= 4 else "fast"
    return round(cuts_per_10s, 2), bucket


def dense_timestamps(duration: float, max_frames: int = 60) -> list[float]:
    """2 fps for the first 3 s, then 1 fps."""
    ts = [i * 0.5 for i in range(6)]
    t = 3.0
    while t < duration:
        ts.append(t)
        t += 1.0
    return [round(x, 2) for x in ts[:max_frames] if x < duration]


def sparse_timestamps(scenes, duration: float) -> list[float]:
    """Frame at 0.2 s (so the hook is never missed) + midpoint of each scene."""
    ts = [0.2]
    for s, e in scenes or [(0, duration)]:
        ts.append(round((s + e) / 2, 2))
    return sorted(set(t for t in ts if t < duration))


def save_frames(path: Path, timestamps: list[float], out_dir: Path) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(path))
    saved = []
    for t in timestamps:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, frame = cap.read()
        if not ok:
            continue
        h, w = frame.shape[:2]
        scale = 512 / max(h, w)
        frame = cv2.resize(frame, (int(w * scale), int(h * scale)))
        fp = out_dir / f"{t:07.2f}.jpg"
        cv2.imwrite(str(fp), frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        saved.append({"t": t, "path": str(fp.relative_to(ROOT))})
    cap.release()
    return saved

def has_audio(path: Path) -> bool:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a",
         "-show_entries", "stream=index", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    return bool(r.stdout.strip())

def transcribe(path: Path) -> str:
    """Groq Whisper. Needs GROQ_API_KEY. Returns '' if the ad has no speech."""
    if not has_audio(path):
        print(f"  {path.name}: no audio track, skipping transcript")
        return ""
    from groq import Groq

    audio = path.with_suffix(".mp3")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1",
         "-ar", "16000", str(audio)],
        check=True,
    )
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    with open(audio, "rb") as f:
        res = client.audio.transcriptions.create(
            file=(audio.name, f.read()),
            model=os.environ.get("WHISPER_MODEL", "whisper-large-v3-turbo"),
            response_format="verbose_json",
        )
    audio.unlink(missing_ok=True)
    segments = getattr(res, "segments", None) or []
    if segments:
        return "\n".join(
            f"[{s['start']:.1f}s] {s['text'].strip()}" if isinstance(s, dict)
            else f"[{s.start:.1f}s] {s.text.strip()}"
            for s in segments
        )
    return (res.text or "").strip()


def main():
    processed = json.loads(OUT.read_text()) if OUT.exists() else {}
    with open(ROOT / "data" / "manifest.csv", newline="") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        ad_id = row["ad_id"]
        if ad_id in processed:
            continue
        path = VIDEOS / row["filename"]
        if not path.exists():
            print(f"skip {ad_id}: {path.name} not found")
            continue
        print(f"processing {ad_id}")
        duration = get_duration(path)
        scenes = scene_times(path)
        cuts, bucket = pacing_bucket(len(scenes), duration)
        processed[ad_id] = {
            "duration": round(duration, 2),
            "n_scenes": len(scenes),
            "cuts_per_10s": cuts,
            "pacing": bucket,
            "dense_frames": save_frames(path, dense_timestamps(duration), FRAMES / ad_id / "dense"),
            "sparse_frames": save_frames(path, sparse_timestamps(scenes, duration), FRAMES / ad_id / "sparse"),
            "transcript": transcribe(path),
        }
        OUT.write_text(json.dumps(processed, indent=2))  # save after each ad

    print(f"done: {len(processed)} ads in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
