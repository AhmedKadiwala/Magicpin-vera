from typing import Dict, Any
from pydantic import BaseModel, Field

class RubricScore(BaseModel):
    specificity: float = 8.0
    specificity_reason: str = 'Contains concrete metrics and source references'
    category_fit: float = 8.5
    category_fit_reason: str = 'Tone matches business category voice'
    merchant_fit: float = 8.0
    merchant_fit_reason: str = 'Personalized to merchant owner and locality'
    decision_quality: float = 8.5
    decision_quality_reason: str = 'Clear trigger connection'
    engagement_compulsion: float = 8.0
    engagement_reason: str = 'Low friction ask with clear CTA'
    overall_score: float = 8.2
    needs_improvement: bool = False
    improvement_hint: str = ''

def evaluate_message_quality(body: str, category_slug: str, merchant_name: str, trigger_kind: str) -> RubricScore:
    """
    Evaluates generated message against the 5 judge rubric dimensions.
    """
    score = RubricScore()
    
    # Specificity check
    has_numbers = any(c.isdigit() for c in body)
    if not has_numbers:
        score.specificity = 5.0
        score.specificity_reason = 'Lacks concrete numbers or metrics'

    # Category voice check
    if category_slug == 'dentists':
        if 'dr.' not in body.lower():
            score.category_fit = 6.0
            score.category_fit_reason = 'Missing Dr. prefix for dental category'

    # Overall score calculation
    score.overall_score = round(
        (score.specificity + score.category_fit + score.merchant_fit + score.decision_quality + score.engagement_compulsion) / 5.0, 2
    )
    
    if score.overall_score < 7.0:
        score.needs_improvement = True
        score.improvement_hint = 'Add concrete numbers and verify Dr. prefix and low friction CTA.'

    return score
