from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..ai.base import AIProvider
from ..analysis.heuristics import analyze_messages
from ..coach.topics import CATEGORIES, list_topics
from ..db import get_db
from ..models import (
    CoachSession,
    InputMode,
    Message,
    MessageRole,
    Observation,
    SessionStatus,
    User,
    VocabularyEntry,
)
from ..schemas import (
    ExchangeOut,
    MessageIn,
    ObservationOut,
    ObservationPatch,
    SessionDetailOut,
    SessionStartIn,
    SessionSummaryOut,
    TextStatsOut,
    VocabOut,
)
from ..security import ai_rate_limit, get_current_user
from ..services import coaching
from ..services.privacy import delete_all_sessions
from .deps import consented_ai

router = APIRouter(prefix="/api", tags=["sessions"])


def owned_session(db: Session, user: User, session_id: int) -> CoachSession:
    session = db.get(CoachSession, session_id)
    if session is None or session.user_id != user.id:  # pas de fuite d'existence
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Séance introuvable.")
    return session


def to_summary(session: CoachSession) -> SessionSummaryOut:
    out = SessionSummaryOut.model_validate(session)
    out.message_count = len(session.messages)
    return out


def to_detail(db: Session, session: CoachSession) -> SessionDetailOut:
    out = SessionDetailOut.model_validate(session)
    out.message_count = len(session.messages)
    vocab = db.scalars(select(VocabularyEntry).where(VocabularyEntry.session_id == session.id)).all()
    out.vocabulary = [VocabOut.model_validate(v) for v in vocab]
    user_msgs = [m for m in session.messages if m.role == MessageRole.user]
    if user_msgs:
        _, stats = analyze_messages([(m.content, m.input_mode == InputMode.dictation) for m in user_msgs], session.topic_title)
        out.text_stats = TextStatsOut(**stats.__dict__)
    return out


@router.get("/topics")
def topics() -> dict:
    return {"topics": list_topics(), "categories": CATEGORIES}


@router.get("/sessions", response_model=list[SessionSummaryOut])
def list_sessions(
    q: str | None = Query(default=None, max_length=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SessionSummaryOut]:
    stmt = select(CoachSession).where(CoachSession.user_id == user.id)
    if q:
        stmt = stmt.where(func.lower(CoachSession.topic_title).contains(q.lower()))
    sessions = db.scalars(stmt.order_by(CoachSession.started_at.desc())).all()
    return [to_summary(s) for s in sessions]


@router.get("/sessions/active", response_model=SessionDetailOut | None)
def active_session(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    session = db.scalar(
        select(CoachSession)
        .where(CoachSession.user_id == user.id, CoachSession.status == SessionStatus.active)
        .order_by(CoachSession.started_at.desc())
    )
    return to_detail(db, session) if session else None


@router.post("/sessions", response_model=SessionDetailOut, status_code=201, dependencies=[Depends(ai_rate_limit)])
def start_session(
    body: SessionStartIn,
    user: User = Depends(get_current_user),
    ai: AIProvider = Depends(consented_ai),
    db: Session = Depends(get_db),
) -> SessionDetailOut:
    session = coaching.start_session(db, user, ai, body.topic_id, body.custom_topic)
    db.commit()
    return to_detail(db, session)


@router.get("/sessions/{session_id}", response_model=SessionDetailOut)
def get_session(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return to_detail(db, owned_session(db, user, session_id))


@router.post("/sessions/{session_id}/messages", response_model=ExchangeOut, dependencies=[Depends(ai_rate_limit)])
def post_message(
    session_id: int,
    body: MessageIn,
    user: User = Depends(get_current_user),
    ai: AIProvider = Depends(consented_ai),
    db: Session = Depends(get_db),
) -> ExchangeOut:
    session = owned_session(db, user, session_id)
    if session.status != SessionStatus.active:
        raise HTTPException(status.HTTP_409_CONFLICT, "Cette séance est terminée.")
    user_msg, coach_msg = coaching.send_message(db, session, user, ai, body.content, body.input_mode)
    db.commit()
    return ExchangeOut(user_message=user_msg, coach_message=coach_msg)


@router.post("/sessions/{session_id}/end", response_model=SessionDetailOut)
def end_session(
    session_id: int,
    user: User = Depends(get_current_user),
    ai: AIProvider = Depends(consented_ai),
    db: Session = Depends(get_db),
) -> SessionDetailOut:
    session = owned_session(db, user, session_id)
    if session.status != SessionStatus.active:
        raise HTTPException(status.HTTP_409_CONFLICT, "Cette séance est déjà terminée.")
    coaching.end_session(db, session, user, ai)
    db.commit()
    return to_detail(db, session)


@router.post("/sessions/{session_id}/reanalyze", response_model=SessionDetailOut, dependencies=[Depends(ai_rate_limit)])
def reanalyze(
    session_id: int,
    user: User = Depends(get_current_user),
    ai: AIProvider = Depends(consented_ai),
    db: Session = Depends(get_db),
) -> SessionDetailOut:
    from ..analysis.engine import analyze_session

    session = owned_session(db, user, session_id)
    if session.status != SessionStatus.ended:
        raise HTTPException(status.HTTP_409_CONFLICT, "Terminez la séance avant de l'analyser.")
    analyze_session(db, session, user, ai)
    db.commit()
    db.refresh(session)
    return to_detail(db, session)


@router.delete("/sessions/{session_id}", status_code=204)
def delete_session(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    session = owned_session(db, user, session_id)
    db.execute(VocabularyEntry.__table__.update().where(VocabularyEntry.session_id == session.id).values(session_id=None))
    db.delete(session)
    db.commit()


@router.delete("/sessions", status_code=200)
def delete_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    count = delete_all_sessions(db, user)
    db.commit()
    return {"deleted_sessions": count}


@router.get("/observations", response_model=list[ObservationOut])
def list_observations(
    with_reformulation: bool = False,
    bookmarked: bool | None = None,
    q: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=100, ge=1, le=500),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Observation).where(Observation.user_id == user.id)
    if with_reformulation:
        stmt = stmt.where(Observation.reformulation.is_not(None))
    if bookmarked is not None:
        stmt = stmt.where(Observation.bookmarked.is_(bookmarked))
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(func.lower(Observation.excerpt).like(like) | func.lower(Observation.reformulation).like(like))
    return db.scalars(stmt.order_by(Observation.created_at.desc()).limit(limit)).all()


@router.patch("/observations/{obs_id}", response_model=ObservationOut)
def patch_observation(obs_id: int, body: ObservationPatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    obs = db.get(Observation, obs_id)
    if obs is None or obs.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Observation introuvable.")
    obs.bookmarked = body.bookmarked
    db.commit()
    return obs


# Exposé pour les tests et l'export
__all__ = ["router", "owned_session", "Message"]
