"""Tableau de bord, progression, compte et état du service."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..ai.factory import provider_status
from ..analysis.engine import CRITERIA
from ..config import Settings, get_settings
from ..db import get_db
from ..models import (
    CoachSession,
    Exercise,
    ExerciseStatus,
    Observation,
    SessionStatus,
    User,
    VocabStatus,
    VocabularyEntry,
)
from ..schemas import ObservationOut, VocabOut
from ..security import get_current_user
from ..services.privacy import delete_account, export_user_data
from ..services.progress import build_progress, weekly_activity

router = APIRouter(prefix="/api", tags=["insights"])


@router.get("/status")
def service_status(settings: Settings = Depends(get_settings)) -> dict:
    ai = provider_status(settings)
    return {
        "ai": {"configured": ai.configured, "provider": ai.provider, "model": ai.model},
        "demo_enabled": settings.demo_enabled,
        "privacy": {
            "sent_to_ai_provider": [
                "Le texte de vos messages et des réponses du coach pendant une séance",
                "Votre prénom ou pseudonyme, votre niveau et votre objectif (pour adapter le coach)",
                "Vos réponses aux exercices lorsque vous demandez une évaluation IA",
            ],
            "never_sent": [
                "Votre adresse e-mail et votre mot de passe",
                "Aucun enregistrement audio : l'application ne stocke pas l'audio",
            ],
            "dictation_note": (
                "La dictée utilise la reconnaissance vocale de votre navigateur. Selon le "
                "navigateur (par exemple Chrome), l'audio peut être traité par les serveurs de "
                "l'éditeur du navigateur. L'application ne reçoit que le texte transcrit."
            ),
            "provider": ai.provider,
        },
    }


@router.get("/dashboard")
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    ended = select(CoachSession).where(CoachSession.user_id == user.id, CoachSession.status == SessionStatus.ended)
    session_count = db.scalar(select(func.count()).select_from(ended.subquery())) or 0
    total_seconds = db.scalar(
        select(func.coalesce(func.sum(CoachSession.active_seconds), 0)).where(
            CoachSession.user_id == user.id, CoachSession.status == SessionStatus.ended
        )
    )
    active = db.scalar(
        select(CoachSession.id).where(CoachSession.user_id == user.id, CoachSession.status == SessionStatus.active)
    )
    vocab_counts = dict(
        db.execute(
            select(VocabularyEntry.status, func.count()).where(VocabularyEntry.user_id == user.id).group_by(VocabularyEntry.status)
        ).all()
    )
    now = datetime.now(timezone.utc)
    to_review = db.scalars(
        select(VocabularyEntry)
        .where(VocabularyEntry.user_id == user.id, VocabularyEntry.status != VocabStatus.mastered)
        .order_by(VocabularyEntry.next_review_at.is_not(None), VocabularyEntry.next_review_at)
        .limit(5)
    ).all()
    latest_obs = db.scalars(
        select(Observation).where(Observation.user_id == user.id).order_by(Observation.created_at.desc(), Observation.is_priority.desc()).limit(4)
    ).all()
    pending_ex = db.scalar(
        select(func.count(Exercise.id)).where(Exercise.user_id == user.id, Exercise.status == ExerciseStatus.pending)
    )
    progress = build_progress(db, user)
    return {
        "display_name": user.display_name,
        "main_goal": user.main_goal,
        "is_demo": user.is_demo,
        "session_count": session_count,
        "total_minutes": round((total_seconds or 0) / 60, 1),
        "active_session_id": active,
        "skills": progress["criteria"],
        "vocabulary": {s.value: vocab_counts.get(s, 0) for s in VocabStatus},
        "to_review": [VocabOut.model_validate(v).model_dump(mode="json") for v in to_review],
        "due_count": sum(1 for v in to_review if v.next_review_at is None or (v.next_review_at.replace(tzinfo=v.next_review_at.tzinfo or timezone.utc) <= now)),
        "latest_observations": [ObservationOut.model_validate(o).model_dump(mode="json") for o in latest_obs],
        "pending_exercises": pending_ex,
        "activity": weekly_activity(db, user),
        "criteria_labels": CRITERIA,
    }


@router.get("/progress")
def progress(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    return build_progress(db, user)


@router.get("/account/export")
def export_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> JSONResponse:
    return JSONResponse(
        export_user_data(db, user),
        headers={"Content-Disposition": 'attachment; filename="mes-donnees-coach.json"'},
    )


@router.delete("/account", status_code=204)
def remove_account(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    delete_account(db, user)
    db.commit()
