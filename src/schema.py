"""Label set shared by ground truth and every model setup.

If you change a label here, update labels/label_guide.md too.
"""
from enum import Enum
from pydantic import BaseModel, Field


class HookType(str, Enum):
    question = "question"
    bold_claim = "bold_claim"
    pain_point = "pain_point"
    face_intro = "face_intro"
    product_first = "product_first"
    text_led = "text_led"
    pattern_interrupt = "pattern_interrupt"


class Format(str, Enum):
    ugc = "ugc"
    talking_head = "talking_head"
    product_demo = "product_demo"
    testimonial = "testimonial"
    motion_graphics = "motion_graphics"
    lifestyle_montage = "lifestyle_montage"


class Angle(str, Enum):
    problem_solution = "problem_solution"
    benefit_outcome = "benefit_outcome"
    social_proof = "social_proof"
    offer_urgency = "offer_urgency"
    feature_explainer = "feature_explainer"
    comparison = "comparison"
    brand_story = "brand_story"


class CTA(str, Enum):
    shop_now = "shop_now"
    offer_code = "offer_code"
    learn_more = "learn_more"
    signup_download = "signup_download"
    none = "none"


class AdTags(BaseModel):
    hook_type: HookType
    hook_description: str = Field(description="One sentence: what happens in the first 3 seconds")
    format: Format
    angle: Angle
    cta: CTA
    face_first_second: bool


# Fields scored in evaluation (hook_description is for reading, not scoring)
SCORED_FIELDS = ["hook_type", "format", "angle", "cta", "face_first_second"]
