from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.rate_limit import limiter
from app.core.security import AuthenticatedUser
from app.schemas.profile import (
    ConsentResponse,
    ConsentUpdateRequest,
    OnboardingRequest,
    ProfileResponse,
    ProfileUpdateRequest,
)
from app.services import profile_service

router = APIRouter(prefix="/profile", tags=["Profile"])


@router.get("", response_model=ProfileResponse)
@limiter.limit("60/minute")
def get_profile(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ProfileResponse:
    profile = profile_service.get_or_404_profile(db, current_user)
    return profile_service.serialize_profile(profile)


@router.post("/onboarding", response_model=ProfileResponse)
@limiter.limit("20/minute")
def complete_onboarding(
    request: Request,
    payload: OnboardingRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ProfileResponse:
    profile = profile_service.upsert_onboarding(db, current_user, payload)
    return profile_service.serialize_profile(profile)


@router.patch("", response_model=ProfileResponse)
@limiter.limit("30/minute")
def update_profile(
    request: Request,
    payload: ProfileUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ProfileResponse:
    profile = profile_service.update_profile_and_preferences(db, current_user, payload)
    return profile_service.serialize_profile(profile)


@router.patch("/consent", response_model=ConsentResponse)
@limiter.limit("20/minute")
def update_consent(
    request: Request,
    payload: ConsentUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> ConsentResponse:
    profile = profile_service.update_ai_consent(db, current_user, payload)
    return ConsentResponse(
        ai_processing_consent=profile.ai_processing_consent,
        consent_updated_at=profile.consent_updated_at,
    )
