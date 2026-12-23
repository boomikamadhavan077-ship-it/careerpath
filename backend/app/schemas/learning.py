from datetime import datetime
from typing import Dict, List, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class AptitudeCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    slug: str
    name: str
    description: str


class AptitudeTopicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    category_id: uuid.UUID
    slug: str
    title: str
    concept_explanation: str
    important_formulas: List[str]
    solved_examples: List[Dict[str, str]]
    cheat_sheet_summary: str
    tutorial_links: List[Dict[str, str]]


class AptitudeQuestionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    topic_id: uuid.UUID
    company_tag: Optional[str] = None
    difficulty: str
    question_text: str
    options: List[str]
    is_indicative: bool


class AptitudeAnswerItem(BaseModel):
    question_id: uuid.UUID
    selected_option_index: int = Field(ge=0, le=10)


class AptitudeTestSubmitRequest(BaseModel):
    topic_id: Optional[uuid.UUID] = None
    company_tag: Optional[str] = None
    time_taken_seconds: int = Field(ge=1, le=7200)
    answers: List[AptitudeAnswerItem] = Field(min_length=1, max_length=100)


class AptitudeResultItem(BaseModel):
    question_id: uuid.UUID
    selected_option_index: int
    correct_option_index: int
    is_correct: bool
    step_by_step_solution: str


class AptitudeTestSubmitResponse(BaseModel):
    attempt_id: uuid.UUID
    score: int
    total_questions: int
    percentage: float
    results: List[AptitudeResultItem]


class TestAttemptSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    topic_id: Optional[uuid.UUID] = None
    company_tag: Optional[str] = None
    score: int
    total_questions: int
    time_taken_seconds: int
    created_at: datetime


class ProgrammingLanguageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    slug: str
    name: str
    description: str


class LearningModuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    language_id: uuid.UUID
    title: str
    role_tags: List[str]
    concept_explanation: str
    syntax_summary: str
    source_code: str
    line_by_line_explanation: List[str]
    expected_output: str
    exercises: List[str]
    common_mistakes: List[str]
    interview_questions: List[str]
    order_index: int
    is_completed: bool = False


class DSATopicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    slug: str
    title: str
    category: str
    concept_explanation: str
    pseudocode: str
    code_examples: Dict[str, str]
    time_complexity: str
    space_complexity: str
    practice_questions: List[str]
    order_index: int
    status: str = "not_started"
    notes: str = ""


class DSAProgressUpdateRequest(BaseModel):
    status: Literal["not_started", "in_progress", "completed"]
    notes: str = Field(default="", max_length=2000)


class CodingProblemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    slug: str
    title: str
    difficulty: str
    role_tags: List[str]
    problem_statement: str
    input_format: str
    output_format: str
    constraints: str
    starter_code: Dict[str, str]
    example_test_cases: List[Dict[str, str]]
    explanation: str


class CodingSubmissionCreateRequest(BaseModel):
    problem_id: uuid.UUID
    language: Literal["python", "cpp", "c", "java", "javascript"]
    source_code: str = Field(min_length=5, max_length=20000)


class CodingSubmissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    problem_id: uuid.UUID
    language: str
    execution_status: str
    passed_count: int
    total_count: int
    stdout: str
    stderr: str
    execution_time_ms: Optional[int] = None
    created_at: datetime
