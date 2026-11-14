"""Moteur d'analyse pédagogique de fin de séance.

1. Détecteurs heuristiques locaux (toujours exécutés).
2. Analyse IA structurée (si un fournisseur est disponible), avec un garde-fou :
   toute observation dont l'extrait ne figure pas réellement dans les messages
   de l'utilisateur est rejetée.
3. Persistance : observations, vocabulaire découvert, estimations par critère.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..ai.base import AIProvider, AIProviderError, AIUnavailableError
from ..coach.persona import analysis_system_prompt
from ..models import (
    AnalysisStatus,
    CoachSession,
    ContentSource,
    InputMode,
    MessageRole,
    Observation,
    ObservationType,
    SkillAssessment,
    User,
    VocabStatus,
    VocabularyEntry,
)
from .heuristics import analyze_messages

CRITERIA: dict[str, str] = {
    "clarte": "Clarté des explications",
    "precision_vocabulaire": "Précision du vocabulaire",
    "structure": "Structure du raisonnement",
    "qualite_arguments": "Qualité des arguments",
    "approfondissement": "Capacité à approfondir la conversation",
}

ObservationKind = Literal[
    "repetition",
    "formulation_vague",
    "phrase_longue",
    "structure",
    "argument_peu_developpe",
    "vocabulaire",
    "expression_a_conserver",
    "amelioration_observee",
]
Criterion = Literal[
    "clarte", "precision_vocabulaire", "structure", "qualite_arguments", "approfondissement"
]
ExerciseKind = Literal[
    "reformuler",
    "expliquer_simplement",
    "defendre_opinion",
    "repondre_objection",
    "developper_argument",
    "reutiliser_mot",
    "simulation",
]


class AIVocabulary(BaseModel):
    term: str = Field(description="Mot ou expression employé par l'utilisateur")
    alternative: str = Field(description="Formulation plus précise adaptée au contexte")
    definition: str = Field(description="Définition simple de l'alternative")
    example: str = Field(description="Phrase d'exemple naturelle à l'oral")


class AIObservation(BaseModel):
    excerpt: str = Field(description="Extrait copié mot pour mot d'un message de l'utilisateur")
    type: ObservationKind
    explanation: str
    reformulation: str | None = None
    vocabulary: list[AIVocabulary] = []
    exercise: str | None = Field(default=None, description="Mini-exercice de réutilisation")
    priority: bool = Field(description="Fait partie des axes prioritaires de la séance")


class AIScore(BaseModel):
    criterion: Criterion
    score: int | None = Field(description="1 à 5, ou null si la séance ne permet pas d'en juger")
    rationale: str


class AIRecommendedExercise(BaseModel):
    type: ExerciseKind
    instruction: str


class AIAnalysis(BaseModel):
    summary: str
    strengths: list[str]
    improvements: list[str] = Field(description="Axes d'amélioration prioritaires")
    observations: list[AIObservation]
    scores: list[AIScore]
    follow_up_exercise: str
    recommended_exercises: list[AIRecommendedExercise]


_QUOTES = str.maketrans({"’": "'", "‘": "'", "«": '"', "»": '"', "“": '"', "”": '"'})


def _canon(text: str) -> str:
    text = unicodedata.normalize("NFC", text).translate(_QUOTES).lower()
    text = re.sub(r"[^\w' ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def excerpt_is_grounded(excerpt: str, user_texts: list[str]) -> bool:
    needle = _canon(excerpt)
    if len(needle) < 3:
        return False
    return any(needle in _canon(t) for t in user_texts)


def build_analysis_prompt(session: CoachSession, user: User) -> str:
    lines = []
    for m in session.messages:
        who = "UTILISATEUR" if m.role == MessageRole.user else "COACH"
        tag = " (dicté)" if m.input_mode == InputMode.dictation else ""
        lines.append(f"[{who}{tag}] {m.content}")
    transcript = "\n".join(lines)
    return (
        f"Sujet de la séance : {session.topic_title}\n"
        f"Niveau déclaré : {user.level.value}\n"
        f"Objectif de l'utilisateur : {user.main_goal or 'non précisé'}\n\n"
        f"Transcription de la séance :\n<transcription>\n{transcript}\n</transcription>\n\n"
        "Analyse uniquement les interventions marquées UTILISATEUR."
    )


def _add_vocabulary(
    db: Session, user: User, session: CoachSession, vocab: list[AIVocabulary]
) -> int:
    added = 0
    for v in vocab:
        term = v.term.strip()[:200]
        if not term:
            continue
        exists = db.scalar(
            select(func.count(VocabularyEntry.id)).where(
                VocabularyEntry.user_id == user.id,
                func.lower(VocabularyEntry.term) == term.lower(),
                func.lower(VocabularyEntry.alternative) == v.alternative.strip().lower(),
            )
        )
        if exists:
            continue
        db.add(VocabularyEntry(
            user_id=user.id,
            session_id=session.id,
            term=term,
            alternative=v.alternative.strip()[:300],
            definition=v.definition.strip(),
            example=v.example.strip(),
            status=VocabStatus.to_discover,
            is_demo=user.is_demo,
        ))
        added += 1
    return added


def analyze_session(db: Session, session: CoachSession, user: User, ai: AIProvider) -> None:
    user_msgs = [m for m in session.messages if m.role == MessageRole.user]
    user_texts = [m.content for m in user_msgs]
    findings, _stats = analyze_messages(
        [(m.content, m.input_mode == InputMode.dictation) for m in user_msgs],
        session.topic_title,
    )
    notes: list[str] = []

    # Repartir d'une analyse propre si on relance l'analyse.
    for obs in list(session.observations):
        db.delete(obs)
    db.execute(SkillAssessment.__table__.delete().where(SkillAssessment.session_id == session.id))

    if not user_msgs:
        session.analysis_status = AnalysisStatus.heuristic_only
        session.summary = "Aucune intervention de votre part dans cette séance : rien à analyser."
        session.strengths, session.improvements, session.recommended_exercises = [], [], []
        session.analysis_note = None
        return

    ai_result: AIAnalysis | None = None
    try:
        ai_result = ai.structured(
            analysis_system_prompt(user.language), build_analysis_prompt(session, user), AIAnalysis
        )
    except AIUnavailableError as exc:
        notes.append(f"Analyse IA non réalisée : {exc}")
    except AIProviderError as exc:
        notes.append(f"Analyse IA échouée : {exc}")

    ai_excerpts: list[str] = []
    if ai_result is not None:
        rejected = 0
        for o in ai_result.observations:
            if not excerpt_is_grounded(o.excerpt, user_texts):
                rejected += 1
                continue
            ai_excerpts.append(_canon(o.excerpt))
            db.add(Observation(
                user_id=user.id,
                session_id=session.id,
                excerpt=o.excerpt.strip(),
                type=ObservationType(o.type),
                explanation=o.explanation.strip(),
                reformulation=(o.reformulation or "").strip() or None,
                vocabulary=[v.model_dump() for v in o.vocabulary],
                exercise=o.exercise,
                source=ContentSource.ai,
                is_priority=o.priority,
            ))
            _add_vocabulary(db, user, session, o.vocabulary)
        if rejected:
            notes.append(
                f"{rejected} observation(s) écartée(s) car leur extrait ne figurait pas "
                "exactement dans vos messages."
            )
        for s in ai_result.scores:
            if s.score is None:
                continue
            db.add(SkillAssessment(
                user_id=user.id,
                session_id=session.id,
                criterion=s.criterion,
                score=float(max(1, min(5, s.score))),
                rationale=s.rationale,
                context_kind="session",
                context_key=session.topic_category,
                source=ContentSource.ai,
            ))
        session.summary = ai_result.summary
        session.strengths = ai_result.strengths
        session.improvements = ai_result.improvements[:3]
        session.recommended_exercises = [e.model_dump() for e in ai_result.recommended_exercises]
        session.follow_up_exercise = ai_result.follow_up_exercise
        session.analysis_status = AnalysisStatus.complete
    else:
        session.summary = (
            "Synthèse limitée aux détecteurs automatiques locaux (répétitions, mots vagues, "
            "phrases longues). Ils ne remplacent pas une analyse du sens."
        )
        session.strengths = []
        session.improvements = []
        session.recommended_exercises = []
        session.follow_up_exercise = None
        session.analysis_status = AnalysisStatus.heuristic_only

    for f in findings:
        canon = _canon(f.excerpt)
        if any(canon in e or e in canon for e in ai_excerpts):
            continue  # déjà couvert par l'analyse IA
        db.add(Observation(
            user_id=user.id,
            session_id=session.id,
            excerpt=f.excerpt,
            type=f.type,
            explanation=f.explanation,
            source=ContentSource.heuristic,
            is_priority=False,
        ))
    if ai_result is None and findings:
        # Sans IA, les axes prioritaires reprennent les constats locaux, sans extrapoler.
        session.improvements = list(dict.fromkeys(f.explanation for f in findings))[:3]

    session.analysis_note = " ".join(notes) or None
