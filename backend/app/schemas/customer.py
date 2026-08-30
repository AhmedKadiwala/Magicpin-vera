from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class CustomerIdentity(BaseModel):
    name: str
    phone_redacted: Optional[str] = None
    language_pref: Optional[str] = 'en'

class Relationship(BaseModel):
    first_visit: str
    last_visit: str
    visits_total: int
    services_received: List[str] = Field(default_factory=list)

class CustomerPreferences(BaseModel):
    preferred_slots: Optional[str] = None
    channel: Optional[str] = 'whatsapp'

class CustomerConsent(BaseModel):
    opted_in_at: Optional[str] = None
    scope: List[str] = Field(default_factory=list)

class CustomerContext(BaseModel):
    customer_id: str
    merchant_id: str
    identity: CustomerIdentity
    relationship: Relationship
    state: str = 'active'
    preferences: Optional[CustomerPreferences] = None
    consent: Optional[CustomerConsent] = None
