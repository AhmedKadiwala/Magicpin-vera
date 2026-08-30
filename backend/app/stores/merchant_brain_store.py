import threading
from typing import Dict, Optional, Any
from backend.app.schemas.merchant_brain import MerchantBrain
from backend.app.llm.supabase_client import supabase

class MerchantBrainStore:
    def __init__(self):
        self._lock = threading.RLock()
        self._brains: Dict[str, MerchantBrain] = {}

    def get_brain(self, merchant_id: str) -> Optional[MerchantBrain]:
        with self._lock:
            payload = supabase.get_brain(merchant_id)
            if not payload:
                return None
            brain = MerchantBrain(**payload)
            self._brains[merchant_id] = brain
            return brain

    def save_brain(self, brain: MerchantBrain):
        with self._lock:
            supabase.save_brain(brain.merchant_id, brain.model_dump(mode='json'))
            self._brains[brain.merchant_id] = brain

    def list_brains(self) -> Dict[str, MerchantBrain]:
        with self._lock:
            brains = {
                merchant_id: MerchantBrain(**payload)
                for merchant_id, payload in supabase.list_brains().items()
            }
            self._brains = brains
            return dict(brains)

    def clear(self):
        with self._lock:
            supabase.clear_brains()
            self._brains.clear()

merchant_brain_store = MerchantBrainStore()
