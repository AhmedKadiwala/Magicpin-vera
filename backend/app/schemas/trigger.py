from typing import Optional, Dict, Any
from pydantic import BaseModel

class TriggerContext(BaseModel):
    id: str
    scope: str
    kind: str
    source: str = 'external'
    merchant_id: str
    customer_id: Optional[str] = None
    payload: Dict[str, Any]
    urgency: int = 1
    suppression_key: str
    expires_at: Optional[str] = None
