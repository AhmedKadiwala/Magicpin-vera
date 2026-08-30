from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class OfferCatalogItem(BaseModel):
    title: str
    value: str
    audience: Optional[str] = None

class CategoryVoice(BaseModel):
    tone: str
    vocab_allowed: List[str] = Field(default_factory=list)
    taboos: List[str] = Field(default_factory=list)

class PeerStats(BaseModel):
    avg_rating: float = 0.0
    avg_reviews: int = 0
    avg_ctr: float = 0.0
    scope: Optional[str] = None

class DigestItem(BaseModel):
    id: str
    kind: str
    title: str
    source: str
    trial_n: Optional[int] = None
    patient_segment: Optional[str] = None
    summary: str

class PatientContentItem(BaseModel):
    id: str
    title: str
    channel: str
    body: str

class SeasonalBeat(BaseModel):
    month_range: str
    note: str

class TrendSignal(BaseModel):
    query: str
    delta_yoy: float
    segment_age: Optional[str] = None

class CategoryContext(BaseModel):
    slug: str
    offer_catalog: List[OfferCatalogItem] = Field(default_factory=list)
    voice: CategoryVoice
    peer_stats: Optional[PeerStats] = None
    digest: List[DigestItem] = Field(default_factory=list)
    patient_content_library: List[PatientContentItem] = Field(default_factory=list)
    seasonal_beats: List[SeasonalBeat] = Field(default_factory=list)
    trend_signals: List[TrendSignal] = Field(default_factory=list)
