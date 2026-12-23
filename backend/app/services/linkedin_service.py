from typing import List
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.placement import LinkedInContent, LinkedInProfile
from app.models.profile import Profile
from app.schemas.placement import (
    LinkedInContentUpdateRequest,
    LinkedInGenerateRequest,
    LinkedInProfileInput,
)
from app.services.activity_service import record_activity
from app.services.llm_provider import generate_optional_llm_suggestion

ROLE_SKILL_SUGGESTIONS = {
    "Data Analyst": ["SQL", "Python", "Pandas", "Power BI", "Tableau", "Excel", "Data Cleaning", "Statistics"],
    "Business Intelligence Analyst": ["SQL", "Power BI", "Tableau", "DAX", "KPI Design", "Data Modeling", "Excel"],
    "Software Developer": ["Data Structures", "Algorithms", "Git", "OOP", "SQL", "Unit Testing", "REST APIs"],
    "Backend Developer": ["Python", "FastAPI", "PostgreSQL", "REST APIs", "Docker", "Authentication", "System Design"],
    "Full Stack Developer": ["TypeScript", "React", "React Native", "Node.js", "PostgreSQL", "REST APIs", "Git"],
}


def save_linkedin_profile(
    db: Session,
    user_id: uuid.UUID,
    payload: LinkedInProfileInput,
) -> tuple[LinkedInProfile, List[str]]:
    checklist = [
        {"item": "Clear role-focused headline (>20 chars)", "done": len(payload.headline.strip()) >= 20},
        {"item": "Compelling About summary (>100 chars)", "done": len(payload.about_text.strip()) >= 100},
        {"item": "At least 5 relevant technical skills listed", "done": len(payload.skills) >= 5},
        {"item": "At least 2 projects with impact described", "done": len(payload.projects) >= 2},
        {"item": "Experience / internship or leadership entries", "done": len(payload.experiences) >= 1},
    ]
    done_count = sum(1 for c in checklist if c["done"])
    score = int(round((done_count / len(checklist)) * 100))

    record = db.query(LinkedInProfile).filter(LinkedInProfile.user_id == user_id).first()
    if not record:
        record = LinkedInProfile(user_id=user_id)
        db.add(record)

    record.headline = payload.headline.strip()
    record.about_text = payload.about_text.strip()
    record.skills = [s.strip() for s in payload.skills if s.strip()]
    record.projects = [p.strip() for p in payload.projects if p.strip()]
    record.experiences = [e.strip() for e in payload.experiences if e.strip()]
    record.completeness_score = score
    record.checklist = checklist

    db.commit()
    db.refresh(record)

    user_profile = db.query(Profile).filter(Profile.id == user_id).first()
    target_role = (
        user_profile.preferences.target_job_role
        if user_profile and user_profile.preferences
        else "Software Developer"
    )
    existing_lower = {s.lower() for s in record.skills}
    recommended = [
        s for s in ROLE_SKILL_SUGGESTIONS.get(target_role, ROLE_SKILL_SUGGESTIONS["Software Developer"])
        if s.lower() not in existing_lower
    ]

    record_activity(
        db,
        user_id=user_id,
        module="linkedin",
        action="Updated LinkedIn profile audit",
        reference_id=record.id,
        score=score,
        duration_seconds=180,
    )
    return record, recommended


def generate_linkedin_content(
    db: Session,
    settings: Settings,
    user_id: uuid.UUID,
    payload: LinkedInGenerateRequest,
) -> LinkedInContent:
    user_profile = db.query(Profile).filter(Profile.id == user_id).first()
    li_profile = db.query(LinkedInProfile).filter(LinkedInProfile.user_id == user_id).first()

    role = payload.target_role or (
        user_profile.preferences.target_job_role
        if user_profile and user_profile.preferences
        else "Software Developer"
    )
    lang = (
        user_profile.preferences.preferred_language
        if user_profile and user_profile.preferences
        else "Python"
    )
    name = user_profile.full_name if user_profile and user_profile.full_name else "Aspiring Engineer"
    context = payload.context_input.strip()

    templates = {
        "headline": (
            "Headline Draft",
            f"Aspiring {role} | {lang}, SQL & Problem Solving | Building Practical Real-World Projects",
        ),
        "about": (
            "About Section Draft",
            f"I am {name}, focused on building reliable software and data solutions as an aspiring {role}. "
            f"My core toolkit includes {lang}, structured problem solving, and end-to-end project execution. "
            f"{('Highlights: ' + context) if context else 'Currently preparing for campus and off-campus placements through daily coding and system practice.'}",
        ),
        "project": (
            "Project Description Draft",
            f"Project Summary ({role}): Designed and implemented {context or 'an end-to-end application'} using {lang}. "
            "Focused on clean modular architecture, input validation, and measurable user outcomes. "
            "(Edit metrics and repository link before publishing.)",
        ),
        "experience": (
            "Experience Bullet Draft",
            f"• Developed and tested modular components for {context or 'key project workflows'} using {lang}.\n"
            "• Collaborated on debugging, documentation, and code quality improvements.",
        ),
        "post_project": (
            "Project Showcase Post",
            f"Excited to share my latest project: {context or 'a practical placement-prep build'}!\n\n"
            f"What I learned while building with {lang}:\n"
            "1. Structuring clean, maintainable modules\n"
            "2. Handling edge cases and real validation\n\n"
            f"#TechLearning #{role.replace(' ', '')} #Projects",
        ),
        "post_achievement": (
            "Achievement Post",
            f"Milestone update: {context or 'Completed a focused placement preparation sprint!'}\n\n"
            "Consistency in small daily goals compounds faster than cramming. Grateful to keep building and learning.\n\n"
            "#CareerGrowth #PlacementPrep #Consistency",
        ),
    }

    title, rule_based_text = templates[payload.content_type]
    has_consent = bool(user_profile and user_profile.ai_processing_consent)
    llm_text = generate_optional_llm_suggestion(
        settings=settings,
        has_consent=has_consent,
        system_prompt="Write concise, authentic LinkedIn content for a student without exaggerating or inventing credentials.",
        user_prompt=f"Type: {payload.content_type}\nRole: {role}\nContext: {context or 'Student portfolio'}",
    )
    final_generated = llm_text or rule_based_text

    item = LinkedInContent(
        user_id=user_id,
        linkedin_profile_id=li_profile.id if li_profile else None,
        content_type=payload.content_type,
        title=title,
        generated_text=final_generated,
        edited_text=final_generated,
        scheduled_date=payload.scheduled_date,
        status="scheduled" if payload.scheduled_date else "draft",
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    record_activity(
        db,
        user_id=user_id,
        module="linkedin",
        action=f"Generated LinkedIn {payload.content_type}",
        reference_id=item.id,
        duration_seconds=120,
    )
    return item


def update_linkedin_content(
    db: Session,
    user_id: uuid.UUID,
    content_id: uuid.UUID,
    payload: LinkedInContentUpdateRequest,
) -> LinkedInContent:
    item = (
        db.query(LinkedInContent)
        .filter(LinkedInContent.id == content_id, LinkedInContent.user_id == user_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="LinkedIn draft not found.")

    if payload.edited_text is not None:
        item.edited_text = payload.edited_text.strip()
    if payload.scheduled_date is not None:
        item.scheduled_date = payload.scheduled_date
    if payload.status is not None:
        item.status = payload.status

    db.commit()
    db.refresh(item)
    return item
