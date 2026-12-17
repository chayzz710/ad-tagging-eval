# How many frames does AI need to tag a video ad?

AI creative-strategy tools tag every video ad (hook, format, messaging angle, CTA) and build performance insights on top of those tags. Some say their AI watches every ad **frame-by-frame**. That is thorough but expensive at scale, and if the tags are wrong, every insight built on them is wrong too.

This project measures the tradeoff. I hand-labeled 30 Meta video ads and compared three ways of feeding an ad to the same model:

| Setup | Input |
|---|---|
| **A. Native video** | Full video file with audio |
| **B. Dense frames** | 2 fps for the first 3 s, 1 fps after, plus timestamped transcript |
| **C. Sparse frames** | 1 keyframe per scene (plus a frame at 0.2 s), plus timestamped transcript |

Same model (`gemini-3.5-flash-lite`), same prompt, same label definitions, temperature 0. **Only the input changes.**

![Accuracy vs tokens per ad](assets/accuracy_vs_tokens.png)

## TL;DR

- **Dense frames don't earn their cost.** They cost ~3× more than sparse keyframes and ~11× more than native video, and beat neither on any field.
- **Sparse keyframes gave the best accuracy for the cost:** tied or best on hook, format and angle, at a third of dense-frame tokens.
- **Native video is by far the cheapest and fastest** ($0.0009 and 4.4 s per ad), but weakest on messaging angle (0.60 vs 0.85).
- **True frame-by-frame would cost ~465K tokens per ad** (projected): ~20× dense frames, ~235× native video. Since going from sparse to dense frames already added nothing, there's no sign every frame would help.
- **Label design mattered more than input type.** Clarifying the definitions once lifted format accuracy from ~0.5 to 0.8–0.9 on the dev set, a bigger jump than any difference between setups.

---

## Results: test set (20 held-out ads)

Each 0.05 = one ad.

| Setup | Hook | Format | Angle | CTA | Face in 1st s | Input tokens / ad | Cost / ad | Cost / 100K ads | Median latency |
|---|---|---|---|---|---|---|---|---|---|
| A. Native video | 0.75 | 0.70 | 0.60 | **0.80** | 1.00 | **2,286** | **$0.0009** | **$89** | **4.4 s** |
| B. Dense frames | **0.80** | 0.70 | 0.75 | 0.75 | 1.00 | 24,907 | $0.0077 | $767 | 15.0 s |
| C. Sparse frames | **0.80** | **0.75** | **0.85** | 0.70 | 1.00 | 7,921 | $0.0026 | $257 | 7.0 s |
| Frame-by-frame *(projected)* | – | – | – | – | – | ~465,000 | ~$0.14 | ~$14,000 | – |

### Consistency (same setup, run twice, temperature 0)

| Setup | Hook | Format | Angle | CTA | All fields identical |
|---|---|---|---|---|---|
| A. Native video | 0.95 | 0.95 | 0.80 | 1.00 | 70% of ads |
| B. Dense frames | 0.95 | 1.00 | 0.85 | 0.95 | 80% of ads |
| C. Sparse frames | 1.00 | 0.90 | 0.85 | 1.00 | 75% of ads |

Even at temperature 0, 20–30% of ads got at least one different tag on a second run. **Angle flips most**, matching it being the most ambiguous field.

### Frame-by-frame projection

I didn't run true frame-by-frame: a 30 s ad at 30 fps is ~900 images, which breaks free-tier limits and is exactly the cost problem this project is about. Instead I measured the cost of one image from my own runs: for each ad, the token difference between dense and sparse frames divided by the difference in frame count. That cancels out the prompt and transcript, and came to **~1,100 tokens per 512 px image**. Scaled to every frame, the median ad projects to **~465K input tokens**; the longest ad (~62 s) projects to ~2M, likely more than one request can hold. This is an estimate, not a measurement.

---

## Results: dev set (10 ads)

The dev set was used to debug the pipeline and tune the prompt **once**. These numbers are not held out.

| Setup | Hook | Format | Angle | CTA | Face | Tokens / ad |
|---|---|---|---|---|---|---|
| A. Native video | 0.5 | 0.8 | 0.6 | 1.0 | 0.9 | 2,278 |
| B. Dense frames | 0.8 | 0.8 | 0.7 | 0.9 | 1.0 | 25,336 |
| C. Sparse frames | 0.7 | 0.9 | 0.6 | 0.9 | 1.0 | 11,018 |

**Prompt v1 → v2.** The first round of errors was mostly *unanimous*: all three setups agreed with each other but not with me, which points to ambiguous definitions rather than what the model can see. I tightened the definitions once (e.g. "a mock-up of an app screen nobody is using is `motion_graphics`, not `product_demo`"), then locked the prompt before running the test set.

| Field | v1 (A / B / C) | v2 (A / B / C) |
|---|---|---|
| format | 0.5 / 0.5 / 0.4 | 0.8 / 0.8 / 0.9 |
| angle | 0.4 / 0.5 / 0.6 | 0.6 / 0.7 / 0.6 |

**A hypothesis that didn't hold up.** On the dev set, native video was clearly worst at hooks (0.5 vs 0.7–0.8), and I expected its low internal frame rate to miss what happens in the first seconds. On the held-out test set the gap shrank to one ad (0.75 vs 0.80), which is within noise at this size.

---

## What went wrong, and why

Errors came in two kinds. **Split errors** (setups disagree with each other) reflect what each input lets the model see. **Unanimous errors** (all setups agree, the human label differs) point to the label design. Most of the interesting ones were unanimous.

**1. Hook type mixes two different things.** I often labeled `face_intro` (a person on screen), while the models labeled what was *said* (`pain_point`, `bold_claim`). Both are right: the hook has a visual dimension and a message dimension, and one label can't hold both. *Fix: split it into `hook_visual` and `hook_message`.*

<img src="assets/ad028_face_vs_message.jpg" width="220"> *ad028: a person speaking to camera about a money problem. My label: `face_intro`. Two setups: `pain_point`.*

**2. `testimonial` is an angle, not a format.** Four customer-review ads I labeled `testimonial` were tagged `ugc` or `talking_head`. A customer filming themselves is both. Testimonial is really a persuasion strategy, already covered by the `social_proof` angle.

<img src="assets/ad027_testimonial_vs_ugc.jpg" width="220"> *ad027: my label `testimonial`; all setups said `ugc` or `talking_head`.*

**3. A number that means pain.** ad009's hook shows a **low account balance**. All setups tagged it `bold_claim`, because my v2 rule says "if a number is the largest element, choose bold_claim." The rule ignores what the number *means*. I kept the prompt locked rather than fixing it after seeing the result.

<img src="assets/ad009_low_balance.jpg" width="220"> *ad009 (dev set): low balance read as a bold claim.*

**4. Some hooks are ambiguous even for a human.** A static "you've been sent $250, tap to accept" app screen fits `bold_claim`, `product_first` and `text_led` at once. That caps how accurate any model can be.

<img src="assets/ad001_mock_app_screen.jpg" width="220"> *ad001 (dev set): one frame, three defensible hook labels.*

**5. The model over-predicts `problem_solution`.** Most wrong angle predictions were `problem_solution`, even after adding an explicit tie-breaker rule. Native and dense frames did this more than sparse.

Frames are shown for commentary only. Each ad is linked by its Meta Ad Library ID in [`data/manifest.csv`](data/manifest.csv); the videos themselves are not in this repo.

---

## Method

### Data
- **30 active US video ads** from the [Meta Ad Library](https://www.facebook.com/ads/library/), consumer fintech apps (cash advance, budgeting, banking)
- **Dev: 10 ads** (ad001–010) for debugging and one round of prompt tuning
- **Test: 20 ads** (ad011–030), held out; the prompt was locked before they were run
- **Labeled blind.** Test labels were committed to git *before* any model ran on those ads; the commit timestamps show it.

### Labels

| Field | Labels |
|---|---|
| `hook_type` (first 3 s) | question, bold_claim, pain_point, face_intro, product_first, text_led, pattern_interrupt |
| `format` | ugc, talking_head, product_demo, testimonial, motion_graphics, lifestyle_montage |
| `angle` | problem_solution, benefit_outcome, social_proof, offer_urgency, feature_explainer, comparison, brand_story |
| `cta` | shop_now, offer_code, learn_more, signup_download, none |
| `face_first_second` | true / false |
| pacing | cuts per 10 s from PySceneDetect, checked against my manual cut counts |

Full definitions and tie-breaker rules: [`src/prompt.py`](src/prompt.py). **Cut rule:** a cut is an instant jump where one frame to the next shows a completely different image; pans, zooms and animations don't count.

### Pipeline

```
Meta Ad Library → manifest.csv + .mp4
        │
  preprocess.py ── PySceneDetect (scenes, pacing)
        │       ── OpenCV (dense + sparse frames, 512 px)
        │       ── Groq Whisper (timestamped transcript)
        │
  run_setups.py ── Gemini, setups A / B / C → JSON tags + tokens + latency
        │
  evaluate.py        accuracy, tokens, cost, median latency
  consistency.py     run 1 vs run 2
  disagreements.py   per-ad errors
  project_fbf.py     frame-by-frame cost projection
```

Structured output is enforced with a Pydantic schema, so every response is a valid label. Retries (429 / 5xx / timeouts) are handled in my own code with the SDK's hidden retries switched off, so latency counts only the successful call.

---

## Limitations

- **Small sample:** 20 test ads, one niche, one labeler (me), so no inter-annotator agreement. Differences of one or two ads are noise.
- **Possible near-duplicates:** ad017/ad018 and ad021/ad022 have identical frame counts and token counts, so they may be the same creative with different ad copy. If so, the test set is effectively 18 unique ads.
- **One model.** I used `gemini-3.5-flash-lite` because full Flash was returning 503s and multi-minute latencies on the free tier; lite is also what you'd pick at scale for cost.
- **Latency is noisy** on a shared free tier, so I report the median and treat tokens as the reliable cost metric.
- **CTA barely varies** in this niche (almost all app installs), so it doesn't separate setups much.
- **No `static` format** in the label set; single-screen ads were labeled `motion_graphics`.

## What I'd do next

1. **Redesign the labels:** split hook into `hook_visual` + `hook_message`, move `testimonial` out of format, make the number rule depend on meaning (gain vs problem), add `static`. Validate v3 on a **fresh** set of ads, since this test set has been seen.
2. **Native video at a higher frame rate for the first 3 s only.** Gemini can sample video at a set fps; this might give hook-level detail at near-native cost.
3. **Fix the `problem_solution` bias** with few-shot examples or a two-step classifier.
4. **Run full Flash vs lite** on the test set at off-peak hours.
5. **A brand-compliance checker** (flag ads that break a brand guide), evaluated the same way.

---

## Reproduce

```bash
pip install -r requirements.txt        # also needs ffmpeg
# .env: GEMINI_API_KEY, GROQ_API_KEY, MODEL=gemini-3.5-flash-lite
python src/preprocess.py
python src/run_setups.py --setup all --run 1 --split test
python src/run_setups.py --setup all --run 2 --split test
python src/evaluate.py --run 1 --split test
python src/consistency.py
python src/disagreements.py
python src/project_fbf.py
```

Built by Charvi Sri Koppisetti · [GitHub](https://github.com/chayzz710) · [LinkedIn](https://linkedin.com/in/charvi-sri-koppisetti)