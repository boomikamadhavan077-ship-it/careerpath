from datetime import datetime
from typing import Dict, List, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class SpeakingChallengeDayResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    day_number: int
    title: str
    topic_prompt: str
    target_vocabulary: List[str]
    alternative_words: Dict[str, List[str]]
    grammar_focus: str
    sample_structure: str


class SpeakingFeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    attempt_id: uuid.UUID
    transcript: str
    wpm: float
    filler_word_count: int
    filler_words_detail: Dict[str, int]
    long_pauses_count: int
    repeated_words: List[str]
    sentence_completeness_score: int
    grammar_issues: List[Dict[str, str]]
    sentence_improvements: List[str]
    clarity_note: str
    recommendations: List[str]
    suggested_task: str
    limitations_disclaimer: str


class SpeakingAttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    day_number: int
    attempt_number: int
    media_type: str
    duration_seconds: int
    processing_status: str
    retention_days: int
    created_at: datetime
    feedback: Optional[SpeakingFeedbackResponse] = None
    comparison_with_previous: Optional[Dict[str, float]] = None


class GDTopicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    category: str
    difficulty: str
    title: str
    explanation: str
    for_points: List[str]
    against_points: List[str]
    supporting_points: List[str]
    counterarguments: List[str]
    opening_examples: List[str]
    conclusion_examples: List[str]


class GDAttemptCreateRequest(BaseModel):
    topic_id: uuid.UUID
    stance: Literal["For", "Against", "Balanced"]
    duration_seconds: int = Field(ge=10, le=1800)
    self_eval_checklist: Dict[str, bool] = Field(default_factory=dict)
    notes: str = Field(default="", max_length=4000)


class GDAttemptResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    topic_id: uuid.UUID
    stance: str
    duration_seconds: int
    self_eval_checklist: Dict[str, bool]
    notes: str
    created_at: datetime
