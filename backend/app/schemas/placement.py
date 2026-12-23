from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


# --- Resume Schemas ---
class ResumeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    file_name: str
    file_type: str
    file_size_bytes: int
    extracted_text: str
    created_at: datetime


class ResumeAnalyseRequest(BaseModel):
    resume_id: uuid.UUID
    job_title: str = Field(min_length=2, max_length=120)
    company: Optional[str] = Field(default=None, max_length=120)
    job_description_text: str = Field(min_length=30, max_length=20000)


class ResumeDraftUpdateRequest(BaseModel):
    improved_draft_text: str = Field(min_length=20, max_length=40000)


class ResumeAnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    resume_id: uuid.UUID
    jd_id: uuid.UUID
    estimated_score: int
    matching_skills: List[str]
    missing_skills: List[str]
    missing_keywords: List[str]
    section_feedback: Dict[str, Any]
    formatting_issues: List[str]
    recommendations: List[str]
    improved_draft_text: str
    methodology_note: str
    created_at: datetime
    updated_at: datetime


# --- LinkedIn Schemas ---
class LinkedInProfileInput(BaseModel):
    headline: str = Field(default="", max_length=300)
    about_text: str = Field(default="", max_length=4000)
    skills: List[str] = Field(default_factory=list, max_length=50)
    projects: List[str] = Field(default_factory=list, max_length=20)
    experiences: List[str] = Field(default_factory=list, max_length=20)


class LinkedInProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    headline: str
    about_text: str
    skills: List[str]
    projects: List[str]
    experiences: List[str]
    completeness_score: int
    checklist: List[Dict[str, Any]]
    recommended_skills: List[str] = Field(default_factory=list)
    updated_at: datetime


LinkedInContentType = Literal[
    "headline", "about", "project", "experience", "post_project", "post_achievement"
]


class LinkedInGenerateRequest(BaseModel):
    content_type: LinkedInContentType
    context_input: str = Field(default="", max_length=4000)
    target_role: Optional[str] = Field(default=None, max_length=80)
    scheduled_date: Optional[date] = None


class LinkedInContentUpdateRequest(BaseModel):
    edited_text: Optional[str] = Field(default=None, min_length=5, max_length=6000)
    scheduled_date: Optional[date] = None
    status: Optional[Literal["draft", "scheduled", "published"]] = None


class LinkedInContentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    content_type: str
    title: str
    generated_text: str
    edited_text: str
    scheduled_date: Optional[date] = None
    status: str
    created_at: datetime
    updated_at: datetime


# --- Interview Schemas ---
class InterviewQuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    category: str
    role: str
    company_tag: Optional[str] = None
    difficulty: str
    question_text: str
    model_answer: str
    explanation: str
    is_indicative: bool


class MockInterviewCreateRequest(BaseModel):
    role: str = Field(min_length=2, max_length=80)
    category: str = Field(min_length=2, max_length=40)
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = "Intermediate"


class MockInterviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    role: str
    category: str
    difficulty: str
    status: str
    overall_score: Optional[int] = None
    created_at: datetime


class InterviewAnswerSubmitRequest(BaseModel):
    question_id: Optional[uuid.UUID] = None
    custom_project_title: Optional[str] = Field(default=None, max_length=150)
    question_prompt: str = Field(min_length=5, max_length=1000)
    user_answer: str = Field(min_length=15, max_length=8000)


class InterviewAttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    mock_interview_id: Optional[uuid.UUID] = None
    question_id: Optional[uuid.UUID] = None
    custom_project_title: Optional[str] = None
    question_prompt: str
    user_answer: str
    star_breakdown: Dict[str, Any]
    feedback: Dict[str, Any]
    score: int
    created_at: datetime


# --- Progress & Goals Schemas ---
class DailyGoalCreateRequest(BaseModel):
    goal_date: Optional[date] = None
    target_minutes: int = Field(ge=10, le=600)
    goal_title: str = Field(min_length=2, max_length=150)


class DailyGoalUpdateRequest(BaseModel):
    completed_minutes: Optional[int] = Field(default=None, ge=0, le=1200)
    is_completed: Optional[bool] = None


class DailyGoalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    goal_date: date
    target_minutes: int
    completed_minutes: int
    goal_title: str
    is_completed: bool


class ActivityHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    module: str
    action: str
    score: Optional[int] = None
    duration_seconds: int
    created_at: datetime
