"""Confidentialité : export des données, conservation, suppression."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models import (
    CoachSession,
    Exercise,
    Observation,
    SkillAssessment,
    User,
    VocabularyEntry,
)


def _row(obj) -> dict:
    out = {}
    for col in obj.__table__.columns:
        value = getattr(obj, col.key)
        if isinstance(value, datetime):
            value = value.isoformat()
        elif hasattr(value, "value"):
            value = value.value
        out[col.key] = value
    return out


def export_user_data(db: Session, user: User) -> dict:
    profile = _row(user)
    profile.pop("password_hash", None)
    sessions = db.scalars(select(CoachSession).where(CoachSession.user_id == user.id)).all()
    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "format_version": 1,
        "profile": profile,
        "sessions": [_row(s) | {"messages": [_row(m) for m in s.messages]} for s in sessions],
        "observations": [_row(o) for o in db.scalars(select(Observation).where(Observation.user_id == user.id))],
        "vocabulary": [_row(v) for v in db.scalars(select(VocabularyEntry).where(VocabularyEntry.user_id == user.id))],
        "exercises": [_row(e) for e in db.scalars(select(Exercise).where(Exercise.user_id == user.id))],
        "assessments": [_row(a) for a in db.scalars(select(SkillAssessment).where(SkillAssessment.user_id == user.id))],
    }


def delete_all_sessions(db: Session, user: User) -> int:
    """Supprime séances, messages, observations et estimations associées.
    Le carnet de vocabulaire est conservé (ses liens vers les séances sont détachés)."""
    ids = list(db.scalars(select(CoachSession.id).where(CoachSession.user_id == user.id)))
    if ids:
        db.execute(delete(SkillAssessment).where(SkillAssessment.session_id.in_(ids)))
        db.execute(delete(Observation).where(Observation.session_id.in_(ids)))
        db.execute(VocabularyEntry.__table__.update().where(VocabularyEntry.session_id.in_(ids)).values(session_id=None))
        for s in db.scalars(select(CoachSession).where(CoachSession.id.in_(ids))):
            db.delete(s)
    return len(ids)


def purge_expired(db: Session) -> int:
    """Applique la durée de conservation choisie par chaque utilisateur et supprime
    les comptes de démonstration expirés."""
    from ..config import get_settings

    settings = get_settings()
    now = datetime.now(timezone.utc)
    removed = 0
    for user in db.scalars(select(User).where(User.retention_days.is_not(None))):
        cutoff = now - timedelta(days=user.retention_days)
        old = db.scalars(
            select(CoachSession).where(CoachSession.user_id == user.id, CoachSession.started_at < cutoff)
        ).all()
        for s in old:
            db.execute(delete(SkillAssessment).where(SkillAssessment.session_id == s.id))
            db.delete(s)
            removed += 1
    demo_cutoff = now - timedelta(hours=settings.demo_account_ttl_hours)
    for demo in db.scalars(select(User).where(User.is_demo.is_(True), User.created_at < demo_cutoff)):
        delete_account(db, demo)
    db.commit()
    return removed


def delete_account(db: Session, user: User) -> None:
    for model in (SkillAssessment, Exercise, Observation, VocabularyEntry):
        db.execute(delete(model).where(model.user_id == user.id))
    for s in db.scalars(select(CoachSession).where(CoachSession.user_id == user.id)):
        db.delete(s)
    db.delete(user)
