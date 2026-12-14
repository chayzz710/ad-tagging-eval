"""One prompt for all setups. Only the visual input changes between setups."""

LABEL_GUIDE = """
HOOK TYPE (dominant technique in the first 3 seconds):
- question: opens with a question to the viewer
- bold_claim: striking claim or statistic
- pain_point: shows or states a problem the viewer has
- face_intro: a person speaks to camera introducing themselves or the topic
- product_first: the product/app is the first thing shown
- text_led: large on-screen text carries the hook
- pattern_interrupt: unexpected visual or sound meant to stop the scroll

FORMAT (overall style of the ad):
- ugc: selfie-style, phone-shot, amateur feel
- talking_head: polished person-to-camera (creator, founder, expert)
- product_demo: mainly shows the product/app being used
- testimonial: customer review or before/after story
- motion_graphics: animation or kinetic text, no live action focus
- lifestyle_montage: cinematic B-roll, mood-driven

ANGLE (main persuasion strategy):
- problem_solution: names a problem, presents product as fix
- benefit_outcome: focuses on the result/gain
- social_proof: reviews, numbers of users, ratings, press
- offer_urgency: discount, free trial, limited time
- feature_explainer: explains how features work
- comparison: vs competitors or vs the old way
- brand_story: mission, founder story, values

CTA (final call to action):
- shop_now, offer_code, learn_more, signup_download, none

FACE_FIRST_SECOND: true if a human face is clearly visible within the first second.

Rules: pick exactly ONE label per field (the dominant one). If torn, choose the
label that best describes the first 3 seconds for hook and the majority of the
runtime for format.
""".strip()

INPUT_NOTES = {
    "A_native": "You are given the full video ad with audio.",
    "B_dense": (
        "You are given frames sampled densely from the ad (timestamps in seconds "
        "are written before each frame) plus the audio transcript."
    ),
    "C_sparse": (
        "You are given one keyframe per scene from the ad (timestamps in seconds "
        "are written before each frame) plus the audio transcript."
    ),
}


def build_prompt(setup: str) -> str:
    return f"""You are an expert performance-marketing creative strategist.
Tag this video ad using ONLY the label definitions below.

{INPUT_NOTES[setup]}

{LABEL_GUIDE}

Return JSON matching the schema."""
