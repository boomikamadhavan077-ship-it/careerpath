from datetime import datetime, timezone
from typing import List, Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.security import AuthenticatedUser
from app.models.profile import Profile, UserPreference
from app.schemas.profile import (
    ConsentUpdateRequest,
    OnboardingRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    RecommendedPathItem,
)

ROLE_RECOMMENDATIONS = {
    "Data Analyst": [
        RecommendedPathItem(
            title="SQL & Data Querying Foundations",
            module="Programming",
            reason="Core requirement for Data Analyst technical rounds.",
            priority="High",
        ),
        RecommendedPathItem(
            title="Data Interpretation & Quantitative Aptitude",
            module="Aptitude",
            reason="Charts, tables, and numerical speed are heavily tested.",
            priority="High",
        ),
    ],
    "Business Intelligence Analyst": [
        RecommendedPathItem(
            title="SQL Aggregations & Business Metrics",
            module="Programming",
            reason="Essential for BI reporting and case interviews.",
            priority="High",
        ),
        RecommendedPathItem(
            title="Case-Based Data Interpretation",
            module="Aptitude",
            reason="Builds analytical fluency for BI assessments.",
            priority="High",
        ),
    ],
    "Backend Developer": [
        RecommendedPathItem(
            title="Data Structures & Algorithms Core",
            module="DSA",
            reason="Technical rounds evaluate problem-solving and complexity.",
            priority="High",
        ),
        RecommendedPathItem(
            title="Backend Project & API Interview Prep",
            module="Interview",
            reason="Prepare clear architecture explanations for your projects.",
            priority="High",
        ),
    ],
    "Full Stack Developer": [
        RecommendedPathItem(
            title="DSA & Coding Foundations",
            module="DSA",
            reason="Essential for screening and technical coding rounds.",
            priority="High",
        ),
        RecommendedPathItem(
            title="Resume & Project Impact Audit",
            module="Resume",
            reason="Ensure full-stack projects highlight measurable outcomes.",
            priority="High",
        ),
    ],
}


def build_recommended_paths(preferences: Optional[UserPreference]) -> List[RecommendedPathItem]:
    """Generate transparent, preference-based learning recommendations."""
    if not preferences:
        return [
            RecommendedPathItem(
                title="Complete Onboarding Profile",
                module="Profile",
                reason="Set your target role and skill level to personalise recommendations.",
                priority="High",
            )
        ]

    items = list(
        ROLE_RECOMMENDATIONS.get(
            preferences.target_job_role,
            [
                RecommendedPathItem(
                    title=f"{preferences.preferred_language} Core & Problem Solving",
                    module="Programming",
                    reason=f"Aligned with your preferred language ({preferences.preferred_language}).",
                    priority="High",
                ),
                RecommendedPathItem(
                    title="DSA Visual Foundations",
                    module="DSA",
                    reason="Builds algorithmic clarity for technical interviews.",
                    priority="High",
                ),
            ],
        )
    )

    items.append(
        RecommendedPathItem(
            title="ATS-Friendly Resume Check",
            module="Resume",
            reason=f"Tailor your resume keywords for {preferences.target_job_role} roles.",
            priority="Medium",
        )
    )
    items.append(
        RecommendedPathItem(
            title="30-Day Communication Kickoff",
            module="Communication",
            reason=f"Fits within your {preferences.daily_prep_minutes} min/day prep plan.",
            priority="Medium",
        )
    )
    return items


def serialize_profile(profile: Profile) -> ProfileResponse:
    response = ProfileResponse.model_validate(profile)
    response.recommended_paths = build_recommended_paths(profile.preferences)
    return response


def get_profile_with_preferences(db: Session, user_id: uuid.UUID) -> Optional[Profile]:
    return (
        db.query(Profile)
        .options(joinedload(Profile.preferences))
        .filter(Profile.id == user_id)
        .first()
    )


def get_or_404_profile(db: Session, user: AuthenticatedUser) -> Profile:
    profile = get_profile_with_preferences(db, user.user_id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found. Complete onboarding to initialize your profile.",
        )
    return profile


def upsert_onboarding(
    db: Session,
    user: AuthenticatedUser,
    payload: OnboardingRequest,
) -> Profile:
    now = datetime.now(timezone.utc)
    profile = get_profile_with_preferences(db, user.user_id)
    resolved_email = str(payload.email or user.email).strip()
    if not resolved_email:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Email address is required to complete onboarding.",
        )

    if not profile:
        profile = Profile(
            id=user.user_id,
            email=resolved_email,
        )
        db.add(profile)

    profile.full_name = payload.full_name.strip()
    profile.email = resolved_email
    profile.education_level = payload.education_level.strip()
    profile.degree = payload.degree.strip()
    profile.department = payload.department.strip()
    profile.college_name = payload.college_name.strip() if payload.college_name else None
    profile.graduation_year = payload.graduation_year
    profile.onboarding_completed = True
    profile.ai_processing_consent = payload.ai_processing_consent
    profile.consent_updated_at = now

    if not profile.preferences:
        profile.preferences = UserPreference(user_id=user.user_id)

    profile.preferences.target_job_role = payload.target_job_role.strip()
    profile.preferences.preferred_language = payload.preferred_language.strip()
    profile.preferences.skill_level = payload.skill_level
    profile.preferences.daily_prep_minutes = payload.daily_prep_minutes
    profile.preferences.target_companies = payload.target_companies
    profile.preferences.theme_preference = payload.theme_preference

    db.commit()
    db.refresh(profile)
    return get_or_404_profile(db, user)


def update_profile_and_preferences(
    db: Session,
    user: AuthenticatedUser,
    payload: ProfileUpdateRequest,
) -> Profile:
    profile = get_or_404_profile(db, user)

    profile_fields = (
        "full_name",
        "education_level",
        "degree",
        "department",
        "college_name",
        "graduation_year",
    )
    pref_fields = (
        "target_job_role",
        "preferred_language",
        "skill_level",
        "daily_prep_minutes",
        "target_companies",
        "theme_preference",
    )

    update_data = payload.model_dump(exclude_unset=True)
    for field in profile_fields:
        if field in update_data:
            value = update_data[field]
            setattr(profile, field, value.strip() if isinstance(value, str) else value)

    pref_updates = {k: update_data[k] for k in pref_fields if k in update_data}
    if pref_updates:
        if not profile.preferences:
            profile.preferences = UserPreference(user_id=user.user_id)
        for field, value in pref_updates.items():
            setattr(profile.preferences, field, value.strip() if isinstance(value, str) else value)

    db.commit()
    db.refresh(profile)
    return get_or_404_profile(db, user)


def update_ai_consent(
    db: Session,
    user: AuthenticatedUser,
    payload: ConsentUpdateRequest,
) -> Profile:
    profile = get_or_404_profile(db, user)
    profile.ai_processing_consent = payload.ai_processing_consent
    profile.consent_updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(profile)
    return profile
