from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class MerchantIdentity(BaseModel):
    name: str
    city: str
    locality: str
    place_id: Optional[str] = None
    verified: bool = True
    languages: List[str] = Field(default_factory=lambda: ['en'])
    owner_first_name: Optional[str] = None

class Subscription(BaseModel):
    status: str = 'active'
    plan: str = 'Pro'
    days_remaining: int = 30

class PerformanceDelta(BaseModel):
    views_pct: float = 0.0
    calls_pct: float = 0.0

class MerchantPerformance(BaseModel):
    window_days: int = 30
    views: int = 0
    calls: int = 0
    directions: int = 0
    ctr: float = 0.0
    delta_7d: Optional[PerformanceDelta] = None

class MerchantOffer(BaseModel):
    id: str
    title: str
    status: str = 'active'

class MerchantConvoHistory(BaseModel):
    ts: str
    from_role: str = Field(alias='from', default='vera')
    body: str
    engagement: Optional[str] = None

class CustomerAggregate(BaseModel):
    total_unique_ytd: int = 0
    lapsed_180d_plus: int = 0
    retention_6mo_pct: float = 0.0

class MerchantContext(BaseModel):
    merchant_id: str
    category_slug: str
    identity: MerchantIdentity
    subscription: Optional[Subscription] = None
    performance: Optional[MerchantPerformance] = None
    offers: List[MerchantOffer] = Field(default_factory=list)
    conversation_history: List[MerchantConvoHistory] = Field(default_factory=list)
    customer_aggregate: Optional[CustomerAggregate] = None
    signals: List[str] = Field(default_factory=list)
