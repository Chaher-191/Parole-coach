"""Contrats d'entrée/sortie de l'API, validés par Pydantic."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .models import (
    AnalysisStatus,
    ContentSource,
    CorrectionStyle,
    ExerciseStatus,
    ExerciseType,
    InputMode,
    Level,
    MessageRole,
    ObservationType,
    SessionStatus,
    VocabStatus,
)

MAX_MESSAGE_CHARS = 4000


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def _strip(v: str | None) -> str | None:
    return v.strip() if isinstance(v, str) else v


# --- Authentification -------------------------------------------------------

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)

    @field_validator("display_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Le nom est vide.")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(ORM):
    id: int
    email: str
    display_name: str
    main_goal: str | None
    level: Level
    language: str
    correction_style: CorrectionStyle
    ai_consent: bool
    retention_days: int | None
    is_demo: bool
    created_at: datetime


class UserUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    main_goal: str | None = Field(default=None, max_length=500)
    level: Level | None = None
    correction_style: CorrectionStyle | None = None
    ai_consent: bool | None = None
    retention_days: int | None = Field(default=None, ge=1, le=3650)
    clear_retention: bool = False


# --- Séances ----------------------------------------------------------------

class SessionStartIn(BaseModel):
    topic_id: str | None = Field(default=None, max_length=64)
    custom_topic: str | None = Field(default=None, max_length=200)


class MessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    input_mode: InputMode = InputMode.keyboard

    @field_validator("content")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Le message est vide.")
        return v


class MessageOut(ORM):
    id: int
    role: MessageRole
    content: str
    input_mode: InputMode
    source: ContentSource
    created_at: datetime


class ObservationOut(ORM):
    id: int
    session_id: int | None
    excerpt: str
    type: ObservationType
    explanation: str
    reformulation: str | None
    vocabulary: list
    exercise: str | None
    source: ContentSource
    is_priority: bool
    bookmarked: bool
    created_at: datetime


class SessionSummaryOut(ORM):
    id: int
    topic_title: str
    topic_category: str
    status: SessionStatus
    started_at: datetime
    ended_at: datetime | None
    active_seconds: int
    analysis_status: AnalysisStatus
    is_demo: bool
    message_count: int = 0


class TextStatsOut(BaseModel):
    user_messages: int
    total_words: int
    avg_words_per_message: float
    lexical_variety: float | None
    dictated_messages: int
    notes: list[str]


class SessionDetailOut(SessionSummaryOut):
    summary: str | None
    strengths: list
    improvements: list
    recommended_exercises: list
    follow_up_exercise: str | None
    analysis_note: str | None
    messages: list[MessageOut]
    observations: list[ObservationOut]
    vocabulary: list[VocabOut] = []
    text_stats: TextStatsOut | None = None


class ExchangeOut(BaseModel):
    user_message: MessageOut
    coach_message: MessageOut


class ObservationPatch(BaseModel):
    bookmarked: bool


# --- Vocabulaire ------------------------------------------------------------

class VocabIn(BaseModel):
    term: str = Field(min_length=1, max_length=200)
    alternative: str | None = Field(default=None, max_length=300)
    definition: str | None = Field(default=None, max_length=1000)
    example: str | None = Field(default=None, max_length=1000)
    status: VocabStatus = VocabStatus.to_discover
    session_id: int | None = None


class VocabPatch(BaseModel):
    term: str | None = Field(default=None, min_length=1, max_length=200)
    alternative: str | None = Field(default=None, max_length=300)
    definition: str | None = Field(default=None, max_length=1000)
    example: str | None = Field(default=None, max_length=1000)
    status: VocabStatus | None = None


class VocabOut(ORM):
    id: int
    session_id: int | None
    session_title: str | None = None
    term: str
    alternative: str | None
    definition: str | None
    example: str | None
    status: VocabStatus
    review_count: int
    last_reviewed_at: datetime | None
    next_review_at: datetime | None
    is_demo: bool
    created_at: datetime
    updated_at: datetime


class ReviewIn(BaseModel):
    result: Literal["a_revoir", "correct", "facile"]


# --- Exercices --------------------------------------------------------------

class ExerciseOut(ORM):
    id: int
    type: ExerciseType
    title: str
    prompt: str
    rationale: str | None
    status: ExerciseStatus
    answer: str | None
    feedback: dict | None
    feedback_source: ContentSource | None
    self_rating: int | None
    is_demo: bool
    created_at: datetime
    completed_at: datetime | None


class ExerciseAnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)
    self_rating: int | None = Field(default=None, ge=1, le=5)
    mode: Literal["ai", "self"] = "ai"


SessionDetailOut.model_rebuild()
