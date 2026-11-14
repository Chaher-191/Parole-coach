"""Modèles de persistance (SQLAlchemy 2).

Toutes les tables métier portent un ``user_id`` : chaque requête de l'API filtre
sur l'utilisateur authentifié, ce qui garantit l'isolation des données.
Les suppressions en cascade permettent d'effacer proprement l'historique.
"""

from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _enum(cls: type[enum.Enum], name: str) -> Enum:
    # Stocke la valeur (et non le nom) : lisible en base et stable pour les migrations.
    return Enum(cls, name=name, values_callable=lambda e: [m.value for m in e], native_enum=False, length=32)


class Level(str, enum.Enum):
    beginner = "debutant"
    intermediate = "intermediaire"
    advanced = "avance"


class CorrectionStyle(str, enum.Enum):
    discreet = "discret"  # quasi aucune remarque pendant l'échange
    balanced = "equilibre"  # précisions ponctuelles aux pauses naturelles
    demanding = "exigeant"  # relances plus fréquentes sur la précision


class SessionStatus(str, enum.Enum):
    active = "active"
    ended = "ended"


class AnalysisStatus(str, enum.Enum):
    none = "none"
    complete = "complete"  # analyse IA + heuristiques
    heuristic_only = "heuristic_only"  # IA indisponible : seulement les détecteurs locaux
    failed = "failed"


class MessageRole(str, enum.Enum):
    user = "user"
    assistant = "assistant"


class InputMode(str, enum.Enum):
    keyboard = "clavier"
    dictation = "dictee"


class ContentSource(str, enum.Enum):
    ai = "ai"
    heuristic = "heuristic"
    demo = "demo"  # contenu fictif, pré-écrit
    user = "user"


class ObservationType(str, enum.Enum):
    repetition = "repetition"
    vague = "formulation_vague"
    long_sentence = "phrase_longue"
    structure = "structure"
    weak_argument = "argument_peu_developpe"
    vocabulary = "vocabulaire"
    good_expression = "expression_a_conserver"
    improvement = "amelioration_observee"


class VocabStatus(str, enum.Enum):
    to_discover = "a_decouvrir"
    to_practice = "a_pratiquer"
    acquiring = "en_cours"
    mastered = "maitrise"


class ExerciseType(str, enum.Enum):
    rephrase = "reformuler"
    explain = "expliquer_simplement"
    defend = "defendre_opinion"
    objection = "repondre_objection"
    develop = "developper_argument"
    reuse_word = "reutiliser_mot"
    simulation = "simulation"


class ExerciseStatus(str, enum.Enum):
    pending = "a_faire"
    done = "termine"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(80))
    main_goal: Mapped[str | None] = mapped_column(String(500), nullable=True)
    level: Mapped[Level] = mapped_column(_enum(Level, "level"), default=Level.intermediate)
    language: Mapped[str] = mapped_column(String(8), default="fr")
    correction_style: Mapped[CorrectionStyle] = mapped_column(
        _enum(CorrectionStyle, "correction_style"), default=CorrectionStyle.balanced
    )
    ai_consent: Mapped[bool] = mapped_column(Boolean, default=False)
    retention_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    sessions: Mapped[list[CoachSession]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )


class CoachSession(Base):
    __tablename__ = "coach_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    topic_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    topic_title: Mapped[str] = mapped_column(String(200))
    topic_category: Mapped[str] = mapped_column(String(32), default="libre")
    status: Mapped[SessionStatus] = mapped_column(
        _enum(SessionStatus, "session_status"), default=SessionStatus.active, index=True
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    active_seconds: Mapped[int] = mapped_column(Integer, default=0)

    analysis_status: Mapped[AnalysisStatus] = mapped_column(
        _enum(AnalysisStatus, "analysis_status"), default=AnalysisStatus.none
    )
    analysis_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    strengths: Mapped[list] = mapped_column(JSON, default=list)
    improvements: Mapped[list] = mapped_column(JSON, default=list)
    recommended_exercises: Mapped[list] = mapped_column(JSON, default=list)
    follow_up_exercise: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped[User] = relationship(back_populates="sessions")
    messages: Mapped[list[Message]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Message.id",
    )
    observations: Mapped[list[Observation]] = relationship(
        back_populates="session", cascade="all, delete-orphan", passive_deletes=True
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("coach_sessions.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[MessageRole] = mapped_column(_enum(MessageRole, "message_role"))
    content: Mapped[str] = mapped_column(Text)
    input_mode: Mapped[InputMode] = mapped_column(
        _enum(InputMode, "input_mode"), default=InputMode.keyboard
    )
    source: Mapped[ContentSource] = mapped_column(
        _enum(ContentSource, "content_source"), default=ContentSource.user
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    session: Mapped[CoachSession] = relationship(back_populates="messages")


class Observation(Base):
    __tablename__ = "observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[int | None] = mapped_column(
        ForeignKey("coach_sessions.id", ondelete="CASCADE"), index=True, nullable=True
    )
    excerpt: Mapped[str] = mapped_column(Text)
    type: Mapped[ObservationType] = mapped_column(_enum(ObservationType, "observation_type"))
    explanation: Mapped[str] = mapped_column(Text)
    reformulation: Mapped[str | None] = mapped_column(Text, nullable=True)
    vocabulary: Mapped[list] = mapped_column(JSON, default=list)
    exercise: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[ContentSource] = mapped_column(_enum(ContentSource, "obs_source"))
    is_priority: Mapped[bool] = mapped_column(Boolean, default=False)
    bookmarked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    session: Mapped[CoachSession | None] = relationship(back_populates="observations")


class VocabularyEntry(Base):
    __tablename__ = "vocabulary_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[int | None] = mapped_column(
        ForeignKey("coach_sessions.id", ondelete="SET NULL"), nullable=True
    )
    term: Mapped[str] = mapped_column(String(200))
    alternative: Mapped[str | None] = mapped_column(String(300), nullable=True)
    definition: Mapped[str | None] = mapped_column(Text, nullable=True)
    example: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[VocabStatus] = mapped_column(
        _enum(VocabStatus, "vocab_status"), default=VocabStatus.to_discover, index=True
    )
    review_count: Mapped[int] = mapped_column(Integer, default=0)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Préparation des révisions espacées : date indicative de prochaine révision.
    next_review_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    type: Mapped[ExerciseType] = mapped_column(_enum(ExerciseType, "exercise_type"))
    title: Mapped[str] = mapped_column(String(200))
    prompt: Mapped[str] = mapped_column(Text)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    observation_id: Mapped[int | None] = mapped_column(
        ForeignKey("observations.id", ondelete="SET NULL"), nullable=True
    )
    vocabulary_id: Mapped[int | None] = mapped_column(
        ForeignKey("vocabulary_entries.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[ExerciseStatus] = mapped_column(
        _enum(ExerciseStatus, "exercise_status"), default=ExerciseStatus.pending, index=True
    )
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    feedback: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    feedback_source: Mapped[ContentSource | None] = mapped_column(
        _enum(ContentSource, "feedback_source"), nullable=True
    )
    self_rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SkillAssessment(Base):
    """Estimation pédagogique d'un critère, dans un contexte donné.

    ``context_kind``/``context_key`` permettent de ne comparer que des activités
    similaires (même catégorie de sujet, ou même type d'exercice).
    """

    __tablename__ = "skill_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[int | None] = mapped_column(
        ForeignKey("coach_sessions.id", ondelete="CASCADE"), nullable=True
    )
    exercise_id: Mapped[int | None] = mapped_column(
        ForeignKey("exercises.id", ondelete="CASCADE"), nullable=True
    )
    criterion: Mapped[str] = mapped_column(String(48), index=True)
    score: Mapped[float] = mapped_column(Float)
    rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    context_kind: Mapped[str] = mapped_column(String(16))  # "session" | "exercise"
    context_key: Mapped[str] = mapped_column(String(48))
    source: Mapped[ContentSource] = mapped_column(_enum(ContentSource, "assessment_source"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
