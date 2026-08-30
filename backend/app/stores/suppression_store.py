import threading
from typing import Dict, Any
from datetime import datetime

from backend.app.llm.supabase_client import supabase

class SuppressionStore:
    """
    Atomic Suppression Key Store preventing duplicate proactively initiated messages.
    """
    def __init__(self):
        self._lock = threading.RLock()
        self._suppressed_keys: Dict[str, str] = {}

    def is_suppressed(self, key: str) -> bool:
        with self._lock:
            suppressed = supabase.is_suppressed(key)
            if suppressed and key not in self._suppressed_keys:
                self._suppressed_keys.update(supabase.list_suppressions())
            return suppressed

    def suppress(self, key: str) -> bool:
        with self._lock:
            inserted, timestamp = supabase.suppress(key)
            if inserted:
                self._suppressed_keys[key] = timestamp
            return inserted

    def list_suppressions(self) -> Dict[str, str]:
        with self._lock:
            self._suppressed_keys = supabase.list_suppressions()
            return dict(self._suppressed_keys)

    def clear(self):
        with self._lock:
            supabase.clear_suppressions()
            self._suppressed_keys.clear()

suppression_store = SuppressionStore()
