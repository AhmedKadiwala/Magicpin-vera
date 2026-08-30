import threading
from typing import Dict, Any, List, Optional
from datetime import datetime

from backend.app.llm.supabase_client import supabase

class ConversationStore:
    """
    Store for multi-turn conversation histories and state machine records.
    """
    def __init__(self):
        self._lock = threading.RLock()
        self._conversations: Dict[str, Dict[str, Any]] = {}

    def get_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            conversation = supabase.get_conversation(conversation_id)
            if conversation:
                self._conversations[conversation_id] = conversation
            return conversation

    def add_turn(self, conversation_id: str, merchant_id: str, role: str, message: str, action: str, turn_number: int):
        with self._lock:
            conversation = supabase.get_conversation(conversation_id)
            if conversation is None:
                conversation = {
                    'conversation_id': conversation_id,
                    'merchant_id': merchant_id,
                    'created_at': datetime.utcnow().isoformat() + 'Z',
                    'turns': [],
                    'state': 'active',
                    'last_action': action,
                    'turn_count': 0
                }
            convo = conversation
            convo['turns'].append({
                'turn_number': turn_number,
                'role': role,
                'message': message,
                'action': action,
                'timestamp': datetime.utcnow().isoformat() + 'Z'
            })
            convo['last_action'] = action
            convo['turn_count'] = len(convo['turns'])
            if action == 'end':
                convo['state'] = 'ended'
            supabase.save_conversation(conversation_id, merchant_id, convo)
            self._conversations[conversation_id] = convo

    def list_conversations(self) -> Dict[str, Dict[str, Any]]:
        with self._lock:
            conversations = supabase.list_conversations()
            self._conversations = conversations
            return dict(conversations)

    def clear(self):
        with self._lock:
            supabase.clear_conversations()
            self._conversations.clear()

conversation_store = ConversationStore()
