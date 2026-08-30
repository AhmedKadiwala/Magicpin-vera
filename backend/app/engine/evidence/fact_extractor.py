import json
from typing import List
from backend.app.schemas.evidence import FactItem, FactPack
from backend.app.schemas.merchant import MerchantContext
from backend.app.schemas.category import CategoryContext
from backend.app.schemas.trigger import TriggerContext
from backend.app.schemas.customer import CustomerContext

def extract_fact_pack(merchant_ctx: MerchantContext, category_ctx: CategoryContext = None, trigger_ctx: TriggerContext = None, customer_ctx: CustomerContext = None) -> FactPack:
    facts: List[FactItem] = []
    mid = merchant_ctx.merchant_id
    
    ident = merchant_ctx.identity
    facts.append(FactItem(
        fact_id=f'{mid}_name',
        source_type='merchant_identity',
        claim_text=f"Merchant name is '{ident.name}'",
        key_metrics={'name': ident.name, 'owner_first_name': ident.owner_first_name or ''}
    ))
    facts.append(FactItem(
        fact_id=f'{mid}_location',
        source_type='merchant_identity',
        claim_text=f"Locality is '{ident.locality}', city is '{ident.city}'",
        key_metrics={'locality': ident.locality, 'city': ident.city}
    ))
    
    if merchant_ctx.performance:
        perf = merchant_ctx.performance
        facts.append(FactItem(
            fact_id=f'{mid}_perf',
            source_type='merchant_performance',
            claim_text=f"Views: {perf.views}, Calls: {perf.calls}, Directions: {perf.directions}, CTR: {perf.ctr}",
            key_metrics={'views': perf.views, 'calls': perf.calls, 'directions': perf.directions, 'ctr': perf.ctr}
        ))
        if perf.delta_7d:
            facts.append(FactItem(
                fact_id=f'{mid}_delta7d',
                source_type='merchant_performance_delta',
                claim_text=f"7d delta: views {perf.delta_7d.views_pct*100:.1f}%, calls {perf.delta_7d.calls_pct*100:.1f}%",
                key_metrics={'views_pct': perf.delta_7d.views_pct, 'calls_pct': perf.delta_7d.calls_pct}
            ))

    if category_ctx:
        if category_ctx.peer_stats:
            ps = category_ctx.peer_stats
            facts.append(FactItem(
                fact_id=f'cat_peer_stats',
                source_type='category_peer_stats',
                claim_text=f"Peer avg CTR: {ps.avg_ctr}, avg rating: {ps.avg_rating}, avg reviews: {ps.avg_reviews}",
                key_metrics={'avg_ctr': ps.avg_ctr, 'avg_rating': ps.avg_rating, 'avg_reviews': ps.avg_reviews}
            ))
        for item in category_ctx.digest:
            facts.append(FactItem(
                fact_id=f'digest_{item.id}',
                source_type='category_digest',
                claim_text=f"Digest '{item.title}' from '{item.source}': {item.summary}",
                key_metrics={'title': item.title, 'source': item.source, 'trial_n': item.trial_n}
            ))

    if trigger_ctx:
        facts.append(FactItem(
            fact_id=f'trg_{trigger_ctx.id}',
            source_type='trigger_payload',
            claim_text=f"Trigger {trigger_ctx.kind}: {json.dumps(trigger_ctx.payload)}",
            key_metrics=trigger_ctx.payload
        ))

    if customer_ctx:
        facts.append(FactItem(
            fact_id=f'cust_{customer_ctx.customer_id}',
            source_type='customer_context',
            claim_text=f"Customer {customer_ctx.identity.name}, state {customer_ctx.state}, visits {customer_ctx.relationship.visits_total}",
            key_metrics={'name': customer_ctx.identity.name, 'visits': customer_ctx.relationship.visits_total}
        ))

    return FactPack(merchant_id=mid, facts=facts)
