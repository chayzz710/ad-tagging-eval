# How many frames does AI need to tag a video ad?

Evaluating 3 setups for AI ad tagging against 40 hand-labeled Meta ads:
**A** native video · **B** dense frames + transcript · **C** one keyframe per scene + transcript.
Same model and same prompt for all three, so only the input changes.

## Setup
```bash
pip install -r requirements.txt     # also needs ffmpeg installed
export GEMINI_API_KEY=...  GROQ_API_KEY=...
```

## Run
```bash
python src/preprocess.py                    # scenes, pacing, frames, transcripts
python src/run_setups.py --setup all --run 1
python src/run_setups.py --setup all --run 2  # consistency check
python src/evaluate.py --run 1
```

## Data
`data/manifest.csv` lists every ad with its Meta Ad Library ID and link.
Videos are **not** committed (they belong to the advertisers); use the links to view them.
`labels/ground_truth.csv` holds my labels, made before looking at any model output.
Label definitions: `src/prompt.py`.

## Results
_TODO: table, confusion matrices, failure cases, recommendation._
