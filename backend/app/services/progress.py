"""Suivi des progrès à partir des estimations réellement enregistrées.

Les comparaisons ne se font qu'à l'intérieur d'un même contexte (même catégorie
de sujet de séance, ou même type d'exercice) et seulement avec assez de points.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..analysis.engine import CRITERIA
from ..coach.topics import CATEGORIES
from ..models import CoachSession, SessionStatus, SkillAssessment, User
from .exercises import EXERCISE_LABELS
from ..models import ExerciseType

MIN_POINTS_FOR_TREND = 4

NEXT_GOALS = {
    "clarte": "Avant de répondre, formulez votre idée principale en une phrase, puis développez.",
    "precision_vocabulaire": "Repérez un mot vague par séance et remplacez-le par un terme précis.",
    "structure": "Suivez le schéma idée → justification → exemple → conclusion sur vos réponses longues.",
    "qualite_arguments": "Pour chaque opinion, donnez au moins une raison et un exemple concret.",
    "approfondissement": "Posez une question de relance à votre interlocuteur au moins deux fois par séance.",
}


def context_label(kind: str, key: str) -> str:
    if kind == "session":
        return f"Séances · {CATEGORIES.get(key, key)}"
    try:
        return f"Exercices · {EXERCISE_LABELS[ExerciseType(key)]}"
    except ValueError:
        return key


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def build_progress(db: Session, user: User) -> dict:
    points = db.scalars(
        select(SkillAssessment)
        .where(SkillAssessment.user_id == user.id)
        .order_by(SkillAssessment.created_at)
    ).all()

    series: dict[str, list[dict]] = defaultdict(list)
    groups: dict[tuple[str, str, str], list[SkillAssessment]] = defaultdict(list)
    for p in points:
        series[p.criterion].append({
            "date": _aware(p.created_at).isoformat(),
            "score": p.score,
            "context": context_label(p.context_kind, p.context_key),
            "context_kind": p.context_kind,
            "context_key": p.context_key,
            "session_id": p.session_id,
            "exercise_id": p.exercise_id,
            "rationale": p.rationale,
        })
        groups[(p.criterion, p.context_kind, p.context_key)].append(p)

    comparisons = []
    for (criterion, kind, key), pts in groups.items():
        entry = {
            "criterion": criterion,
            "criterion_label": CRITERIA[criterion],
            "context": context_label(kind, key),
            "count": len(pts),
            "earlier_avg": None,
            "recent_avg": None,
            "delta": None,
        }
        if len(pts) >= MIN_POINTS_FOR_TREND:
            half = len(pts) // 2
            earlier = sum(p.score for p in pts[:half]) / half
            recent = sum(p.score for p in pts[half:]) / (len(pts) - half)
            entry.update(earlier_avg=round(earlier, 2), recent_avg=round(recent, 2), delta=round(recent - earlier, 2))
        comparisons.append(entry)

    criteria = []
    for key, label in CRITERIA.items():
        pts = series.get(key, [])
        recent = pts[-3:]
        criteria.append({
            "key": key,
            "label": label,
            "count": len(pts),
            "recent_avg": round(sum(p["score"] for p in recent) / len(recent), 2) if recent else None,
        })
    assessed = [c for c in criteria if c["recent_avg"] is not None]
    to_work = sorted(assessed, key=lambda c: c["recent_avg"])[:2]

    return {
        "disclaimer": (
            "Ces scores sont des estimations pédagogiques produites automatiquement à partir de "
            "vos messages écrits ou dictés. Ce ne sont pas des mesures scientifiques ; seules les "
            "activités d'un même contexte sont comparées."
        ),
        "criteria": criteria,
        "series": series,
        "comparisons": sorted(comparisons, key=lambda c: (c["criterion"], c["context"])),
        "min_points_for_trend": MIN_POINTS_FOR_TREND,
        "to_work": [{**c, "next_goal": NEXT_GOALS[c["key"]]} for c in to_work],
        "activity": weekly_activity(db, user),
    }


def weekly_activity(db: Session, user: User, weeks: int = 8) -> list[dict]:
    now = datetime.now(timezone.utc)
    start_of_week = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    buckets = [start_of_week - timedelta(weeks=i) for i in reversed(range(weeks))]
    data = {b: {"sessions": 0, "minutes": 0.0} for b in buckets}
    sessions = db.scalars(
        select(CoachSession).where(
            CoachSession.user_id == user.id,
            CoachSession.status == SessionStatus.ended,
            CoachSession.started_at >= buckets[0],
        )
    ).all()
    for s in sessions:
        started = _aware(s.started_at)
        bucket = (started - timedelta(days=started.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
        if bucket in data:
            data[bucket]["sessions"] += 1
            data[bucket]["minutes"] += s.active_seconds / 60
    return [
        {"week_start": b.date().isoformat(), "sessions": v["sessions"], "minutes": round(v["minutes"], 1)}
        for b, v in data.items()
    ]
