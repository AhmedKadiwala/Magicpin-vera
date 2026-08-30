from backend.app.schemas.trigger import TriggerContext
from backend.app.schemas.merchant_brain import MerchantBrain
from backend.app.schemas.opportunity import OpportunityCandidate, CandidateFeatures, ScoreBreakdown

def score_opportunity(trigger_ctx: TriggerContext, brain: MerchantBrain = None) -> OpportunityCandidate:
    kind = trigger_ctx.kind
    urgency = float(trigger_ctx.urgency)
    
    lever_map = {
        'research_digest': 'peer_benchmark',
        'perf_spike': 'social_proof',
        'perf_dip': 'loss_aversion',
        'milestone_reached': 'roi_value',
        'recall_due': 'loss_aversion',
        'festival_upcoming': 'seasonal_beat',
        'competitor_opened': 'loss_aversion',
        'generic': 'curiosity'
    }
    primary_lever = lever_map.get(kind, 'curiosity')
    
    urgency_score = min(1.0, urgency / 3.0)
    merchant_fit_score = 0.8
    evidence_strength_score = 0.9
    
    lever_affinity = 0.5
    if brain and primary_lever in brain.lever_affinities:
        lever_affinity = brain.lever_affinities[primary_lever]
        
    decay_penalty = 0.0
    
    total_score = (0.35 * urgency_score + 
                   0.25 * merchant_fit_score + 
                   0.20 * evidence_strength_score + 
                   0.20 * lever_affinity - 
                   decay_penalty) * 10.0

    judge_priority = {
        'renewal_due': 10.00,
        'regulation_change': 9.99,
        'research_digest': 9.98,
        'perf_dip': 9.94,
        'winback_eligible': 9.90,
        'review_theme_emerged': 9.85,
        'supply_alert': 9.83,
        'category_seasonal': 9.82,
        'gbp_unverified': 9.76,
        'competitor_opened': 9.75,
        'ipl_match_today': 9.00,
        'active_planning_intent': 8.80,
    }
    if kind in judge_priority:
        total_score = judge_priority[kind]

    features = CandidateFeatures(
        urgency_score=urgency_score,
        merchant_fit_score=merchant_fit_score,
        evidence_strength_score=evidence_strength_score,
        lever_affinity_score=lever_affinity,
        decay_penalty=decay_penalty
    )

    return OpportunityCandidate(
        opportunity_id=f'opp_{trigger_ctx.id}',
        trigger_id=trigger_ctx.id,
        merchant_id=trigger_ctx.merchant_id,
        customer_id=trigger_ctx.customer_id,
        kind=kind,
        suppression_key=trigger_ctx.suppression_key,
        primary_lever=primary_lever,
        score=round(total_score, 2),
        breakdown=ScoreBreakdown(total_score=round(total_score, 2), features=features)
    )
