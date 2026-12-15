"""One prompt for all setups. Only the visual input changes between setups."""

LABEL_GUIDE = """
HOOK TYPE (dominant technique in the first 3 seconds):
- question: opens with a question to the viewer
- bold_claim: striking claim, number or dollar amount
- pain_point: shows or states a problem the viewer has
- face_intro: a person speaks to camera introducing themselves or the topic
- product_first: the product/app is the first thing shown
- text_led: large on-screen text carries the hook
- pattern_interrupt: unexpected visual or sound meant to stop the scroll
→ If a number or dollar amount is the largest element on screen, choose bold_claim,
  even if it appears inside an app screen.

FORMAT (style for the majority of the runtime):
- ugc: selfie-style, phone-shot, amateur feel
- talking_head: polished person-to-camera (creator, founder, expert)
- product_demo: real screen recording or real footage of the app being USED
  (taps, scrolling, navigating)
- testimonial: customer review or before/after story
- motion_graphics: designed or animated graphics, INCLUDING static or animated
  mock-ups of an app screen that is not being used
- lifestyle_montage: cinematic B-roll of people and places, mood-driven
→ A mock-up of an app screen with nobody using it is motion_graphics, not product_demo.

ANGLE (main persuasion strategy):
- problem_solution: explicitly names a problem or pain the viewer has, THEN presents
  the product as the fix
- benefit_outcome: focuses on the result or gain, without first naming a problem
- social_proof: reviews, user counts, ratings, press
- offer_urgency: discount, free trial, limited time
- feature_explainer: mainly walks through what the product does or how it works
- comparison: vs competitors or vs the old way
- brand_story: mission, founder story, values
→ If the ad opens with a problem or pain point, choose problem_solution.
→ Choose feature_explainer only if most of the ad explains features and no problem is stated.

CTA (final call to action, shown or spoken):
- shop_now, offer_code, learn_more, signup_download, none
→ Choose none if there is no explicit button, text or spoken call to action.
  Being an app ad is not enough.

FACE_FIRST_SECOND: true if a human face is clearly visible within the first second.

Rules: pick exactly ONE label per field.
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