import uuid
from typing import Dict, Any, Tuple, Optional
from datetime import datetime

from backend.app.schemas.api import ContextPushRequest, ContextPushResponse
from backend.app.schemas.category import CategoryContext
from backend.app.schemas.merchant import MerchantContext
from backend.app.schemas.customer import CustomerContext
from backend.app.schemas.trigger import TriggerContext
from backend.app.stores.context_store import context_store
from backend.app.stores.merchant_brain_store import merchant_brain_store
from backend.app.engine.merchant_brain.builder import build_merchant_brain

class ContextService:
    def process_context_push(self, req: ContextPushRequest) -> ContextPushResponse:
        valid_scopes = ['category', 'merchant', 'customer', 'trigger']
        if req.scope not in valid_scopes:
            return ContextPushResponse(
                accepted=False,
                reason='invalid_scope',
                details=f'Scope {req.scope} must be one of {valid_scopes}'
            )

        merchant_context = None
        try:
            if req.scope == 'category':
                CategoryContext(**req.payload)
            elif req.scope == 'merchant':
                merchant_context = MerchantContext(**req.payload)
            elif req.scope == 'customer':
                CustomerContext(**req.payload)
            elif req.scope == 'trigger':
                TriggerContext(**req.payload)
        except Exception as e:
            return ContextPushResponse(
                accepted=False,
                reason='invalid_payload',
                details=str(e)
            )

        success, reason, cur_ver = context_store.push_context(
            scope=req.scope,
            context_id=req.context_id,
            version=req.version,
            payload=req.payload,
            delivered_at=req.delivered_at
        )

        if not success:
            if reason == 'stale_version':
                return ContextPushResponse(
                    accepted=False,
                    reason='stale_version',
                    current_version=cur_ver
                )
            return ContextPushResponse(
                accepted=False,
                reason=reason or 'error',
                details='Failed to store context'
            )

        if merchant_context is not None:
            cat_dict = context_store.get_payload('category', merchant_context.category_slug)
            cat_ctx = CategoryContext(**cat_dict) if cat_dict else None
            brain = build_merchant_brain(merchant_context, cat_ctx)
            merchant_brain_store.save_brain(brain)

        ack_id = f'ack_{uuid.uuid4().hex[:10]}'
        stored_at = datetime.utcnow().isoformat() + 'Z'
        return ContextPushResponse(
            accepted=True,
            ack_id=ack_id,
            stored_at=stored_at
        )

context_service = ContextService()
