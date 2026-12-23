from fastapi import APIRouter, Request

from app.core.config import get_settings
from app.core.rate_limit import limiter

router = APIRouter(tags=["Health"])


@router.get("/health")
@limiter.limit("120/minute")
def health_check(request: Request) -> dict:
    """Public service health endpoint."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": "careerpath-api",
        "version": settings.app_version,
    }
