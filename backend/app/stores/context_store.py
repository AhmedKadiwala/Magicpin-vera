import threading
from typing import Dict, Any, Optional, Tuple
from datetime import datetime

from backend.app.llm.supabase_client import supabase

class ContextStore:
    """
    Thread-safe, atomic Context Store supporting category, merchant, customer, and trigger contexts.
    Enforces atomic versioning: higher version replaces lower version; same/lower version returns stale.
    """
    def __init__(self):
        self._lock = threading.RLock()
        self._store: Dict[str, Dict[str, Any]] = {
            'category': {},
            'merchant': {},
            'customer': {},
            'trigger': {}
        }
        self._versions: Dict[tuple[str, str], int] = {}
        self._start_time = datetime.utcnow()

    def push_context(self, scope: str, context_id: str, version: int, payload: Dict[str, Any], delivered_at: str) -> Tuple[bool, Optional[str], Optional[int]]:
        with self._lock:
            if scope not in self._store:
                return False, 'invalid_scope', None
            success, current_version, record = supabase.upsert_context(
                scope, context_id, payload, version, delivered_at
            )
            if not success:
                return False, 'stale_version', current_version
            self._store[scope][context_id] = record
            self._versions[(scope, context_id)] = version
            return True, None, version

    def get_context(self, scope: str, context_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            context = supabase.get_context(scope, context_id)
            if context:
                self._store.setdefault(scope, {})[context_id] = context
                self._versions[(scope, context_id)] = context['version']
            return context

    def get_payload(self, scope: str, context_id: str) -> Optional[Dict[str, Any]]:
        ctx = self.get_context(scope, context_id)
        return ctx.get('payload') if ctx else None

    def list_contexts(self, scope: str) -> Dict[str, Dict[str, Any]]:
        with self._lock:
            contexts = supabase.list_contexts(scope)
            self._store[scope] = contexts
            for context_id, context in contexts.items():
                self._versions[(scope, context_id)] = context['version']
            return dict(contexts)

    def count_contexts(self) -> Dict[str, int]:
        with self._lock:
            return {scope: len(self.list_contexts(scope)) for scope in self._store}

    def clear(self):
        with self._lock:
            supabase.clear_contexts()
            for s in self._store:
                self._store[s].clear()
            self._versions.clear()

context_store = ContextStore()
