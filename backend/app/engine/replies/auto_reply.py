import re
from typing import List, Dict, Any, Tuple

CANNED_SIGNATUES = [
    'thank you for contacting us',
    'our team will respond shortly',
    'auto-generated',
    'automatic reply',
    'out of office',
    'we are currently unavailable',
    'thanks for reaching out',
    'this is an automated message',
    'please do not reply to this message'
]

def detect_auto_reply(current_message: str, conversation_turns: List[Dict[str, Any]] = None) -> Tuple[bool, str]:
    """
    3-Signal Auto-Reply Detector:
    Signal 1: Exact text repetition across turns
    Signal 2: Canned auto-responder phrase signatures
    Signal 3: Turn count threshold for repeated canned responses
    """
    msg_clean = current_message.lower().strip()
    
    # Signal 2: Check canned signatures
    for sig in CANNED_SIGNATUES:
        if sig in msg_clean:
            return True, f'canned_signature_matched: "{sig}"'

    # Signal 1 & 3: Check turn history
    if conversation_turns:
        previous_merchant_msgs = [t['message'].lower().strip() for t in conversation_turns if t.get('role') == 'merchant']
        if msg_clean in previous_merchant_msgs:
            return True, 'exact_message_repetition_detected'
            
        canned_count = sum(1 for m in previous_merchant_msgs if any(sig in m for sig in CANNED_SIGNATUES))
        if canned_count >= 1:
            return True, 'repeated_automated_loops'

    return False, ''
