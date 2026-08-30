from typing import Dict, Any, Optional, Tuple, List
from backend.app.schemas.merchant import MerchantContext
from backend.app.schemas.category import CategoryContext
from backend.app.schemas.trigger import TriggerContext
from backend.app.schemas.customer import CustomerContext

class StrategyRegistry:
    @staticmethod
    def get_template_params(kind: str, merchant_ctx: MerchantContext, category_ctx: CategoryContext = None, trigger_ctx: TriggerContext = None, customer_ctx: CustomerContext = None) -> Tuple[str, List[str]]:
        owner = merchant_ctx.identity.owner_first_name or merchant_ctx.identity.name
        
        if kind == 'research_digest':
            top_item = None
            if category_ctx and category_ctx.digest:
                top_item = category_ctx.digest[0]
            source = top_item.source if top_item else ''
            title = top_item.title if top_item else ''
            return 'vera_research_digest_v1', [owner, source, title]

        elif kind == 'perf_dip':
            perf = merchant_ctx.performance
            views = str(perf.views) if perf else ''
            ctr = f'{perf.ctr*100:.1f}%' if perf else ''
            return 'vera_perf_dip_v1', [owner, views, ctr]

        elif kind == 'recall_due':
            cust_name = customer_ctx.identity.name if customer_ctx else ''
            return 'vera_recall_due_v1', [owner, cust_name]

        elif kind == 'perf_spike':
            perf = merchant_ctx.performance
            views = str(perf.views) if perf else ''
            return 'vera_perf_spike_v1', [owner, views]

        else:
            return 'vera_generic_nudge_v1', [owner, merchant_ctx.identity.locality]

strategy_registry = StrategyRegistry()
