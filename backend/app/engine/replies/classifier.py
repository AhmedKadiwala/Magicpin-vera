from typing import Tuple, Dict, Any
from backend.app.engine.replies.auto_reply import detect_auto_reply

def classify_reply_intent(message: str, turn_number: int, conversation_history: list = None) -> Tuple[str, str, float]:
    """
    Stage A Deterministic Intent Classification:
    Returns (intent_type, rationale, confidence)
    Intent types: 'stop', 'auto_reply', 'delay', 'commitment', 'inquiry'
    """
    msg_lower = message.lower().strip()

    # 1. Stop / Hostility -> STOP
    stop_words = ['stop', 'unsubscribe', 'dont message', 'spam', 'useless', 'remove me', 'leave me alone']
    if any(w in msg_lower for w in stop_words):
        return 'stop', 'Merchant requested to stop or expressed hostility', 1.0

    # 2. Auto-reply detection -> AUTO_REPLY
    is_auto, auto_reason = detect_auto_reply(message, conversation_history)
    if is_auto:
        return 'auto_reply', f'Auto-reply detected: {auto_reason}', 0.95

    # 3. Delay / Busy -> DELAY
    delay_words = ['later', 'busy right now', 'call back tomorrow', 'give me time', 'next week', 'not now', 'after 5pm', 'busy']
    if any(w in msg_lower for w in delay_words):
        return 'delay', 'Merchant requested delay or expressed business busy state', 0.9

    # 4. Commitment / Acceptance -> COMMITMENT
    commit_words = ['yes', 'sure', 'send', 'ok', 'lets do it', 'whats next', 'proceed', 'go ahead', 'confirm', 'interested', 'draft it']
    if any(w in msg_lower for w in commit_words):
        return 'commitment', 'Merchant expressed positive commitment or requested next step', 0.95

    # 5. Default General Inquiry
    return 'inquiry', 'General merchant response or inquiry', 0.7
