import time
from backend.app.schemas.api import HealthzResponse, MetadataResponse
from backend.app.stores.context_store import context_store
from backend.app.core.config import settings

start_timestamp = time.time()

class HealthService:
    def get_healthz(self) -> HealthzResponse:
        uptime = int(time.time() - start_timestamp)
        counts = context_store.count_contexts()
        return HealthzResponse(
            status='ok',
            uptime_seconds=uptime,
            contexts_loaded=counts
        )

    def get_metadata(self) -> MetadataResponse:
        return MetadataResponse(
            team_name=settings.TEAM_NAME,
            team_members=settings.TEAM_MEMBERS,
            model=settings.MODEL_NAME,
            approach='LangGraph orchestrated multi-turn Merchant Engine with Evidence Graph & Fact Pack validation',
            contact_email='team-vera@example.com',
            version=settings.VERSION,
            submitted_at='2026-08-25T12:00:00Z'
        )

health_service = HealthService()
