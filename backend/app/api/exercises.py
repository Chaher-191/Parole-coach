from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..ai.base import AIProvider
from ..db import get_db
from ..models import Exercise, ExerciseStatus, User
from ..schemas import ExerciseAnswerIn, ExerciseOut
from ..security import ai_rate_limit, get_current_user
from ..services import exercises as service
from .deps import consented_ai

router = APIRouter(prefix="/api/exercises", tags=["exercises"])


def _owned(db: Session, user: User, exercise_id: int) -> Exercise:
    ex = db.get(Exercise, exercise_id)
    if ex is None or ex.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Exercice introuvable.")
    return ex


@router.get("", response_model=list[ExerciseOut])
def list_exercises(
    status_filter: ExerciseStatus | None = Query(default=None, alias="status"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Exercise).where(Exercise.user_id == user.id)
    if status_filter:
        stmt = stmt.where(Exercise.status == status_filter)
    return db.scalars(stmt.order_by(Exercise.created_at.desc())).all()


@router.get("/types")
def exercise_types() -> dict:
    return {t.value: label for t, label in service.EXERCISE_LABELS.items()}


@router.post("/generate", response_model=list[ExerciseOut], status_code=201)
def generate(count: int = Query(default=4, ge=1, le=8), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    created = service.generate_exercises(db, user, count)
    db.commit()
    return created


@router.get("/{exercise_id}", response_model=ExerciseOut)
def get_exercise(exercise_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _owned(db, user, exercise_id)


@router.post("/{exercise_id}/self-assess", response_model=ExerciseOut)
def self_assess(exercise_id: int, body: ExerciseAnswerIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.self_rating is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Indiquez une auto-évaluation de 1 à 5.")
    ex = service.self_assess(db, _owned(db, user, exercise_id), body.answer, body.self_rating)
    db.commit()
    return ex


@router.post("/{exercise_id}/answer", response_model=ExerciseOut, dependencies=[Depends(ai_rate_limit)])
def answer(
    exercise_id: int,
    body: ExerciseAnswerIn,
    user: User = Depends(get_current_user),
    ai: AIProvider = Depends(consented_ai),
    db: Session = Depends(get_db),
):
    ex = _owned(db, user, exercise_id)
    service.evaluate_answer(db, ex, user, ai, body.answer)
    db.commit()
    return ex


@router.delete("/{exercise_id}", status_code=204)
def delete_exercise(exercise_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    db.delete(_owned(db, user, exercise_id))
    db.commit()
