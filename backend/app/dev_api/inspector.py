import json
from backend.app.stores.context_store import context_store
from backend.app.stores.merchant_brain_store import merchant_brain_store
from backend.app.stores.conversation_store import conversation_store
from backend.app.stores.suppression_store import suppression_store

class DevInspector:
    def get_contexts(self, scope: str = None):
        if scope:
            return context_store.list_contexts(scope)
        return {s: context_store.list_contexts(s) for s in ['category', 'merchant', 'customer', 'trigger']}

    def get_merchant_brains(self):
        return {mid: brain.model_dump() for mid, brain in merchant_brain_store.list_brains().items()}

    def get_conversations(self):
        return conversation_store.list_conversations()

    def get_suppression_keys(self):
        return list(suppression_store._suppressed_keys.keys())

    def wipe_state(self):
        context_store.clear()
        merchant_brain_store.clear()
        conversation_store.clear()
        suppression_store.clear()
        return {'status': 'wiped'}

dev_inspector = DevInspector()
