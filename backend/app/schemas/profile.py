from datetime import datetime
from typing import List, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


SkillLevel = Literal["Beginner", "Intermediate", "Advanced"]
ThemePreference = Literal["light", "dark", "system"]


class UserPreferencesBase(BaseModel):
    target_job_role: str = Field(min_length=2, max_length=80)
    preferred_language: str = Field(min_length=1, max_length=40)
    skill_level: SkillLevel
    daily_prep_minutes: int = Field(ge=10, le=600)
    target_companies: List[str] = Field(default_factory=list, max_length=20)
    theme_preference: ThemePreference = "system"

    @field_validator("target_companies")
    @classmethod
    def clean_companies(cls, companies: List[str]) -> List[str]:
        cleaned = [item.strip() for item in companies if item and item.strip()]
        return cleaned[:20]


class OnboardingRequest(UserPreferencesBase):
    full_name: str = Field(min_length=2, max_length=120)
    email: Optional[EmailStr] = None
    education_level: str = Field(min_length=2, max_length=80)
    degree: str = Field(min_length=2, max_length=80)
    department: str = Field(min_length=2, max_length=100)
    college_name: Optional[str] = Field(default=None, max_length=150)
    graduation_year: int = Field(ge=1990, le=2040)
    ai_processing_consent: bool = False


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    education_level: Optional[str] = Field(default=None, min_length=2, max_length=80)
    degree: Optional[str] = Field(default=None, min_length=2, max_length=80)
    department: Optional[str] = Field(default=None, min_length=2, max_length=100)
    college_name: Optional[str] = Field(default=None, max_length=150)
    graduation_year: Optional[int] = Field(default=None, ge=1990, le=2040)
    target_job_role: Optional[str] = Field(default=None, min_length=2, max_length=80)
    preferred_language: Optional[str] = Field(default=None, min_length=1, max_length=40)
    skill_level: Optional[SkillLevel] = None
    daily_prep_minutes: Optional[int] = Field(default=None, ge=10, le=600)
    target_companies: Optional[List[str]] = Field(default=None, max_length=20)
    theme_preference: Optional[ThemePreference] = None

    @field_validator("target_companies")
    @classmethod
    def clean_companies(cls, companies: Optional[List[str]]) -> Optional[List[str]]:
        if companies is None:
            return None
        return [item.strip() for item in companies if item and item.strip()][:20]


class ConsentUpdateRequest(BaseModel):
    ai_processing_consent: bool


class ConsentResponse(BaseModel):
    ai_processing_consent: bool
    consent_updated_at: Optional[datetime] = None


class UserPreferencesResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    target_job_role: str
    preferred_language: str
    skill_level: str
    daily_prep_minutes: int
    target_companies: List[str]
    theme_preference: str
    created_at: datetime
    updated_at: datetime


class RecommendedPathItem(BaseModel):
    title: str
    module: str
    reason: str
    priority: Literal["High", "Medium"]


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str
    education_level: Optional[str] = None
    degree: Optional[str] = None
    department: Optional[str] = None
    college_name: Optional[str] = None
    graduation_year: Optional[int] = None
    onboarding_completed: bool
    ai_processing_consent: bool
    consent_updated_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    preferences: Optional[UserPreferencesResponse] = None
    recommended_paths: List[RecommendedPathItem] = Field(default_factory=list)
