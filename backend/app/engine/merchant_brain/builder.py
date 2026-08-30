from datetime import datetime
from backend.app.schemas.merchant_brain import MerchantBrain, BehavioralFeatures, HealthSummary
from backend.app.schemas.merchant import MerchantContext
from backend.app.schemas.category import CategoryContext

def build_merchant_brain(merchant_ctx: MerchantContext, category_ctx: CategoryContext = None) -> MerchantBrain:
    perf = merchant_ctx.performance
    signals = merchant_ctx.signals or []
    
    views = perf.views if perf else 0
    ctr = perf.ctr if perf else 0.0
    peer_avg_ctr = category_ctx.peer_stats.avg_ctr if (category_ctx and category_ctx.peer_stats) else 0.03
    
    overall_health = 0.5
    if ctr >= peer_avg_ctr:
        overall_health += 0.25
    if views > 1000:
        overall_health += 0.25
        
    risk_factor = None
    if 'ctr_below_peer_median' in signals:
        risk_factor = 'CTR below peer median'
    elif 'stale_posts:22d' in signals:
        risk_factor = 'Stale catalog content'
        
    topic_affinities = {
        'research': 0.8 if merchant_ctx.category_slug == 'dentists' else 0.5,
        'performance': 0.7,
        'recall': 0.9 if 'lapsed' in str(signals) else 0.6,
        'offers': 0.8 if merchant_ctx.offers else 0.4
    }
    
    lever_affinities = {
        'peer_benchmark': 0.9 if 'ctr_below_peer_median' in signals else 0.5,
        'loss_aversion': 0.8,
        'curiosity': 0.7,
        'social_proof': 0.6,
        'roi_value': 0.7,
        'seasonal_beat': 0.6
    }

    return MerchantBrain(
        merchant_id=merchant_ctx.merchant_id,
        category_slug=merchant_ctx.category_slug,
        behavioral_features=BehavioralFeatures(
            responsiveness_score=0.7,
            avg_response_time_seconds=1800.0,
            preferred_channel='whatsapp',
            active_hours=[9, 10, 11, 12, 14, 15, 16, 17, 18, 19, 20]
        ),
        topic_affinities=topic_affinities,
        lever_affinities=lever_affinities,
        health_summary=HealthSummary(
            overall_health=overall_health,
            key_opportunity='peer_benchmark_nudge' if ctr < peer_avg_ctr else 'research_insight',
            risk_factor=risk_factor
        ),
        last_updated_at=datetime.utcnow().isoformat() + 'Z'
    )
