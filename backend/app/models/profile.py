import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


JsonType = JSONB().with_variant(JSON(), "sqlite")


class Profile(Base, TimestampMixin):
    """User profile table synced 1:1 with Supabase auth.users."""

    __tablename__ = "profiles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    full_name: Mapped[str] = mapped_column(Text, nullable=False, default="")
    email: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    education_level: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    degree: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    department: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    college_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    graduation_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ai_processing_consent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    consent_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    preferences: Mapped[Optional["UserPreference"]] = relationship(
        "UserPreference",
        back_populates="profile",
        uselist=False,
        cascade="all, delete-orphan",
    )


class UserPreference(Base, TimestampMixin):
    """User placement preparation preferences and personalisation settings."""

    __tablename__ = "user_preferences"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    target_job_role: Mapped[str] = mapped_column(Text, nullable=False, default="Software Developer")
    preferred_language: Mapped[str] = mapped_column(Text, nullable=False, default="Python")
    skill_level: Mapped[str] = mapped_column(String(32), nullable=False, default="Beginner")
    daily_prep_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    target_companies: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    theme_preference: Mapped[str] = mapped_column(String(16), nullable=False, default="system")

    profile: Mapped[Profile] = relationship("Profile", back_populates="preferences")
