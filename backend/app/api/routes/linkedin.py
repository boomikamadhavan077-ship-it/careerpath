from typing import List
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db_session
from app.core.config import Settings, get_settings
from app.core.rate_limit import limiter
from app.core.security import AuthenticatedUser
from app.models.placement import LinkedInContent, LinkedInProfile
from app.models.profile import Profile
from app.schemas.placement import (
    LinkedInContentResponse,
    LinkedInContentUpdateRequest,
    LinkedInGenerateRequest,
    LinkedInProfileInput,
    LinkedInProfileResponse,
)
from app.services import linkedin_service

router = APIRouter(prefix="/linkedin", tags=["LinkedIn Improvement"])


@router.post("/profile", response_model=LinkedInProfileResponse)
@limiter.limit("30/minute")
def save_profile_audit(
    request: Request,
    payload: LinkedInProfileInput,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> LinkedInProfileResponse:
    record, recommended = linkedin_service.save_linkedin_profile(db, current_user.user_id, payload)
    res = LinkedInProfileResponse.model_validate(record)
    res.recommended_skills = recommended
    return res


@router.get("/profile", response_model=LinkedInProfileResponse)
@limiter.limit("60/minute")
def get_profile_audit(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> LinkedInProfileResponse:
    record = db.query(LinkedInProfile).filter(LinkedInProfile.user_id == current_user.user_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No LinkedIn profile pasted yet. Submit your profile info first.",
        )
    user_profile = db.query(Profile).filter(Profile.id == current_user.user_id).first()
    target_role = (
        user_profile.preferences.target_job_role
        if user_profile and user_profile.preferences
        else "Software Developer"
    )
    existing_lower = {s.lower() for s in record.skills}
    recommended = [
        s
        for s in linkedin_service.ROLE_SKILL_SUGGESTIONS.get(
            target_role, linkedin_service.ROLE_SKILL_SUGGESTIONS["Software Developer"]
        )
        if s.lower() not in existing_lower
    ]
    res = LinkedInProfileResponse.model_validate(record)
    res.recommended_skills = recommended
    return res


@router.post("/generate", response_model=LinkedInContentResponse)
@limiter.limit("20/minute")
def generate_content(
    request: Request,
    payload: LinkedInGenerateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> LinkedInContentResponse:
    item = linkedin_service.generate_linkedin_content(
        db=db, settings=settings, user_id=current_user.user_id, payload=payload
    )
    return LinkedInContentResponse.model_validate(item)


@router.get("/content", response_model=List[LinkedInContentResponse])
@limiter.limit("60/minute")
def list_content(
    request: Request,
    limit: int = Query(default=25, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> List[LinkedInContentResponse]:
    rows = (
        db.query(LinkedInContent)
        .filter(LinkedInContent.user_id == current_user.user_id)
        .order_by(LinkedInContent.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [LinkedInContentResponse.model_validate(r) for r in rows]


@router.patch("/content/{content_id}", response_model=LinkedInContentResponse)
@limiter.limit("30/minute")
def update_content(
    request: Request,
    content_id: uuid.UUID,
    payload: LinkedInContentUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> LinkedInContentResponse:
    item = linkedin_service.update_linkedin_content(
        db=db, user_id=current_user.user_id, content_id=content_id, payload=payload
    )
    return LinkedInContentResponse.model_validate(item)


@router.delete("/content/{content_id}")
@limiter.limit("20/minute")
def delete_content(
    request: Request,
    content_id: uuid.UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> dict:
    item = (
        db.query(LinkedInContent)
        .filter(LinkedInContent.id == content_id, LinkedInContent.user_id == current_user.user_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="LinkedIn draft not found.")
    db.delete(item)
    db.commit()
    return {"message": "LinkedIn draft deleted"}
