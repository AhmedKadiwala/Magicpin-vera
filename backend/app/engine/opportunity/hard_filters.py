from backend.app.schemas.trigger import TriggerContext
from backend.app.schemas.merchant import MerchantContext
from backend.app.stores.suppression_store import suppression_store

def is_eligible_opportunity(trigger_ctx: TriggerContext, merchant_ctx: MerchantContext = None) -> bool:
    if not trigger_ctx:
        return False
        
    if suppression_store.is_suppressed(trigger_ctx.suppression_key):
        return False
        
    return True
