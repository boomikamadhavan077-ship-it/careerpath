from datetime import date
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import Boolean, Date, ForeignKey, Integer, JSON, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin

JsonType = JSONB().with_variant(JSON(), "sqlite")


class Resume(Base, TimestampMixin):
    __tablename__ = "resumes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    file_name: Mapped[str] = mapped_column(Text, nullable=False)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    file_type: Mapped[str] = mapped_column(String(16), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False, default="")


class JobDescription(Base, TimestampMixin):
    __tablename__ = "job_descriptions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    company: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)


class ResumeAnalysis(Base, TimestampMixin):
    __tablename__ = "resume_analyses"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    resume_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("resumes.id", ondelete="CASCADE"))
    jd_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("job_descriptions.id", ondelete="CASCADE"))
    estimated_score: Mapped[int] = mapped_column(Integer, nullable=False)
    matching_skills: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    missing_skills: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    missing_keywords: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    section_feedback: Mapped[Dict[str, Any]] = mapped_column(JsonType, nullable=False, default=dict)
    formatting_issues: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    recommendations: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    improved_draft_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    methodology_note: Mapped[str] = mapped_column(Text, nullable=False, default="")


class LinkedInProfile(Base, TimestampMixin):
    __tablename__ = "linkedin_profiles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), unique=True)
    headline: Mapped[str] = mapped_column(Text, nullable=False, default="")
    about_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    skills: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    projects: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    experiences: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    completeness_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    checklist: Mapped[List[Dict[str, Any]]] = mapped_column(JsonType, nullable=False, default=list)


class LinkedInContent(Base, TimestampMixin):
    __tablename__ = "linkedin_content"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    linkedin_profile_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("linkedin_profiles.id", ondelete="SET NULL"), nullable=True)
    content_type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False, default="")
    generated_text: Mapped[str] = mapped_column(Text, nullable=False)
    edited_text: Mapped[str] = mapped_column(Text, nullable=False)
    scheduled_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")


class InterviewQuestion(Base, TimestampMixin):
    __tablename__ = "interview_questions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    company_tag: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    model_answer: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    is_indicative: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class MockInterview(Base, TimestampMixin):
    __tablename__ = "mock_interviews"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="in_progress")
    overall_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)


class InterviewAttempt(Base, TimestampMixin):
    __tablename__ = "interview_attempts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    mock_interview_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("mock_interviews.id", ondelete="CASCADE"), nullable=True)
    question_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), ForeignKey("interview_questions.id", ondelete="SET NULL"), nullable=True)
    custom_project_title: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    question_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    user_answer: Mapped[str] = mapped_column(Text, nullable=False)
    star_breakdown: Mapped[Dict[str, Any]] = mapped_column(JsonType, nullable=False, default=dict)
    feedback: Mapped[Dict[str, Any]] = mapped_column(JsonType, nullable=False, default=dict)
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class DailyGoal(Base, TimestampMixin):
    __tablename__ = "daily_goals"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    goal_date: Mapped[date] = mapped_column(Date, nullable=False)
    target_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    completed_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    goal_title: Mapped[str] = mapped_column(Text, nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class ActivityHistory(Base, TimestampMixin):
    __tablename__ = "activity_history"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    module: Mapped[str] = mapped_column(String(32), nullable=False)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    reference_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)
    score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column("metadata", JsonType, nullable=False, default=dict)
