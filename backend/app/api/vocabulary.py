from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import CoachSession, User, VocabStatus, VocabularyEntry
from ..schemas import ReviewIn, VocabIn, VocabOut, VocabPatch
from ..security import get_current_user
from ..services.vocabulary import apply_review

router = APIRouter(prefix="/api/vocabulary", tags=["vocabulary"])


def _owned(db: Session, user: User, entry_id: int) -> VocabularyEntry:
    entry = db.get(VocabularyEntry, entry_id)
    if entry is None or entry.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Entrée introuvable.")
    return entry


def _out(db: Session, entries: list[VocabularyEntry]) -> list[VocabOut]:
    ids = {e.session_id for e in entries if e.session_id}
    titles = dict(db.execute(select(CoachSession.id, CoachSession.topic_title).where(CoachSession.id.in_(ids))).all()) if ids else {}
    result = []
    for e in entries:
        o = VocabOut.model_validate(e)
        o.session_title = titles.get(e.session_id)
        result.append(o)
    return result


@router.get("", response_model=list[VocabOut])
def list_entries(
    q: str | None = Query(default=None, max_length=100),
    status_filter: VocabStatus | None = Query(default=None, alias="status"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(VocabularyEntry).where(VocabularyEntry.user_id == user.id)
    if q:
        like = f"%{q.lower()}%"
        stmt = stmt.where(or_(
            func.lower(VocabularyEntry.term).like(like),
            func.lower(VocabularyEntry.alternative).like(like),
            func.lower(VocabularyEntry.definition).like(like),
        ))
    if status_filter:
        stmt = stmt.where(VocabularyEntry.status == status_filter)
    return _out(db, list(db.scalars(stmt.order_by(VocabularyEntry.created_at.desc()))))


@router.get("/review-queue", response_model=list[VocabOut])
def review_queue(limit: int = Query(default=10, ge=1, le=50), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = (
        select(VocabularyEntry)
        .where(VocabularyEntry.user_id == user.id, VocabularyEntry.status != VocabStatus.mastered)
        .order_by(VocabularyEntry.next_review_at.is_not(None), VocabularyEntry.next_review_at, VocabularyEntry.created_at)
        .limit(limit)
    )
    return _out(db, list(db.scalars(stmt)))


@router.post("", response_model=VocabOut, status_code=201)
def create_entry(body: VocabIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.session_id is not None:
        s = db.get(CoachSession, body.session_id)
        if s is None or s.user_id != user.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Séance introuvable.")
    entry = VocabularyEntry(user_id=user.id, is_demo=user.is_demo, **body.model_dump())
    db.add(entry)
    db.commit()
    return _out(db, [entry])[0]


@router.patch("/{entry_id}", response_model=VocabOut)
def update_entry(entry_id: int, body: VocabPatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    entry = _owned(db, user, entry_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        if key in ("term", "status") and value is None:
            continue
        setattr(entry, key, value)
    db.commit()
    return _out(db, [entry])[0]


@router.post("/{entry_id}/review", response_model=VocabOut)
def review_entry(entry_id: int, body: ReviewIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    entry = apply_review(_owned(db, user, entry_id), body.result)
    db.commit()
    return _out(db, [entry])[0]


@router.delete("/{entry_id}", status_code=204)
def delete_entry(entry_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    db.delete(_owned(db, user, entry_id))
    db.commit()
