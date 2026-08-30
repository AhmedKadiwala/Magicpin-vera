from typing import Dict, List, Optional
from pydantic import BaseModel, Field

class BehavioralFeatures(BaseModel):
    responsiveness_score: float = 0.5
    avg_response_time_seconds: float = 3600.0
    preferred_channel: str = 'whatsapp'
    active_hours: List[int] = Field(default_factory=lambda: list(range(9, 21)))

class HealthSummary(BaseModel):
    overall_health: float = 0.7
    key_opportunity: str = 'general_nudge'
    risk_factor: Optional[str] = None

class MerchantBrain(BaseModel):
    merchant_id: str
    category_slug: str
    behavioral_features: BehavioralFeatures = Field(default_factory=BehavioralFeatures)
    topic_affinities: Dict[str, float] = Field(default_factory=dict)
    lever_affinities: Dict[str, float] = Field(default_factory=dict)
    health_summary: HealthSummary = Field(default_factory=HealthSummary)
    last_updated_at: str = ''
