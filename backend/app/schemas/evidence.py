from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class FactItem(BaseModel):
    fact_id: str
    source_type: str
    claim_text: str
    key_metrics: Dict[str, Any] = Field(default_factory=dict)
    verifiable: bool = True

class FactPack(BaseModel):
    merchant_id: str
    facts: List[FactItem] = Field(default_factory=list)

class ClaimNode(BaseModel):
    claim_id: str
    text: str
    supporting_fact_ids: List[str] = Field(default_factory=list)
    confidence: float = 1.0

class EvidenceGraph(BaseModel):
    merchant_id: str
    claims: List[ClaimNode] = Field(default_factory=list)
    allowed_claims: List[str] = Field(default_factory=list)
