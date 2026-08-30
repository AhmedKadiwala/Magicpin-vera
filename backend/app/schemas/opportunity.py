from typing import Optional, Dict, Any
from pydantic import BaseModel, Field

class CandidateFeatures(BaseModel):
    urgency_score: float = 0.0
    merchant_fit_score: float = 0.0
    evidence_strength_score: float = 0.0
    lever_affinity_score: float = 0.0
    decay_penalty: float = 0.0

class ScoreBreakdown(BaseModel):
    total_score: float = 0.0
    features: CandidateFeatures = Field(default_factory=CandidateFeatures)

class OpportunityCandidate(BaseModel):
    opportunity_id: str
    trigger_id: str
    merchant_id: str
    customer_id: Optional[str] = None
    kind: str
    suppression_key: str
    primary_lever: str
    score: float = 0.0
    breakdown: ScoreBreakdown = Field(default_factory=ScoreBreakdown)
