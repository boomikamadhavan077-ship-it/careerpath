import uuid
from typing import Dict, List

from sqlalchemy import Float, ForeignKey, Integer, JSON, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin

JsonType = JSONB().with_variant(JSON(), "sqlite")


class SpeakingChallenge(Base, TimestampMixin):
    __tablename__ = "speaking_challenges"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    day_number: Mapped[int] = mapped_column(Integer, nullable=False, unique=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    topic_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    target_vocabulary: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    alternative_words: Mapped[Dict[str, List[str]]] = mapped_column(JsonType, nullable=False, default=dict)
    grammar_focus: Mapped[str] = mapped_column(Text, nullable=False)
    sample_structure: Mapped[str] = mapped_column(Text, nullable=False)


class SpeakingAttempt(Base, TimestampMixin):
    __tablename__ = "speaking_attempts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    media_type: Mapped[str] = mapped_column(String(16), nullable=False)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processing_status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    retention_days: Mapped[int] = mapped_column(Integer, nullable=False, default=90)


class SpeakingFeedback(Base, TimestampMixin):
    __tablename__ = "speaking_feedback"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    attempt_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("speaking_attempts.id", ondelete="CASCADE"), unique=True)
    transcript: Mapped[str] = mapped_column(Text, nullable=False, default="")
    wpm: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    filler_word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    filler_words_detail: Mapped[Dict[str, int]] = mapped_column(JsonType, nullable=False, default=dict)
    long_pauses_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    repeated_words: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    sentence_completeness_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    grammar_issues: Mapped[List[Dict[str, str]]] = mapped_column(JsonType, nullable=False, default=list)
    sentence_improvements: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    clarity_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    recommendations: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    suggested_task: Mapped[str] = mapped_column(Text, nullable=False, default="")
    limitations_disclaimer: Mapped[str] = mapped_column(Text, nullable=False, default="")


class GDTopic(Base, TimestampMixin):
    __tablename__ = "gd_topics"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(24), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    for_points: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    against_points: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    supporting_points: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    counterarguments: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    opening_examples: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)
    conclusion_examples: Mapped[List[str]] = mapped_column(JsonType, nullable=False, default=list)


class GDAttempt(Base, TimestampMixin):
    __tablename__ = "gd_attempts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    topic_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("gd_topics.id", ondelete="CASCADE"))
    stance: Mapped[str] = mapped_column(String(24), nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    self_eval_checklist: Mapped[Dict[str, bool]] = mapped_column(JsonType, nullable=False, default=dict)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
