"""Logique métier des séances : démarrage, échange, clôture."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ..ai.base import AIProvider, ChatTurn
from ..analysis.engine import analyze_session
from ..coach.persona import build_chat_system_prompt, kickoff_message, open_kickoff_message, open_topic_brief
from ..coach.topics import OPEN_TOPIC_TITLE, get_topic, suggest_topics
from ..models import (
    CoachSession,
    ContentSource,
    InputMode,
    Message,
    MessageRole,
    SessionStatus,
    User,
)

# Au-delà de cette pause entre deux messages, le temps n'est plus compté comme actif.
ACTIVE_GAP_CAP_SECONDS = 5 * 60


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def compute_active_seconds(session: CoachSession, until: datetime | None = None) -> int:
    stamps = [_aware(session.started_at)] + [_aware(m.created_at) for m in session.messages]
    if until is not None:
        stamps.append(_aware(until))
    stamps.sort()
    return int(sum(min((b - a).total_seconds(), ACTIVE_GAP_CAP_SECONDS) for a, b in zip(stamps, stamps[1:])))


def is_open_session(session: CoachSession) -> bool:
    """Séance sans sujet choisi à l'avance : le coach demande le sujet à l'utilisateur."""
    return session.topic_id is None and session.topic_title == OPEN_TOPIC_TITLE


def system_prompt_for(session: CoachSession, user: User) -> str:
    topic = get_topic(session.topic_id)
    brief = topic.brief if topic else (open_topic_brief(user.language) if is_open_session(session) else None)
    return build_chat_system_prompt(
        language=user.language,
        display_name=user.display_name,
        level=user.level,
        goal=user.main_goal,
        correction_style=user.correction_style,
        topic_title=session.topic_title,
        topic_brief=brief,
    )


def conversation_turns(session: CoachSession, user: User) -> list[ChatTurn]:
    """Historique envoyé au modèle. Le message d'ouverture technique n'est pas stocké."""
    if is_open_session(session):
        suggestions = [t.title for t in suggest_topics(seed=session.id)]
        kickoff = open_kickoff_message(user.language, suggestions)
    else:
        kickoff = kickoff_message(user.language, session.topic_title)
    turns = [ChatTurn("user", kickoff)]
    for m in session.messages:
        role = "user" if m.role == MessageRole.user else "assistant"
        if turns and turns[-1].role == role:
            turns[-1] = ChatTurn(role, turns[-1].content + "\n\n" + m.content)
        else:
            turns.append(ChatTurn(role, m.content))
    return turns


def _source(reply) -> ContentSource:
    return ContentSource.demo if reply.scripted else ContentSource.ai


def start_session(
    db: Session, user: User, ai: AIProvider, topic_id: str | None, custom_topic: str | None
) -> CoachSession:
    topic = get_topic(topic_id)
    session = CoachSession(
        user_id=user.id,
        topic_id=topic.id if topic else None,
        topic_title=topic.title if topic else ((custom_topic or "").strip()[:200] or OPEN_TOPIC_TITLE),
        topic_category=topic.category if topic else "libre",
        is_demo=user.is_demo,
    )
    db.add(session)
    db.flush()
    # L'appel peut lever AIUnavailableError / AIProviderError : la transaction est alors annulée.
    reply = ai.chat(system_prompt_for(session, user), conversation_turns(session, user))
    db.add(Message(session_id=session.id, role=MessageRole.assistant, content=reply.text, source=_source(reply)))
    db.flush()
    db.refresh(session)
    return session


def send_message(
    db: Session, session: CoachSession, user: User, ai: AIProvider, content: str, input_mode: InputMode
) -> tuple[Message, Message]:
    user_msg = Message(session_id=session.id, role=MessageRole.user, content=content, input_mode=input_mode, source=ContentSource.user)
    db.add(user_msg)
    db.flush()
    db.refresh(session)
    reply = ai.chat(system_prompt_for(session, user), conversation_turns(session, user))
    coach_msg = Message(session_id=session.id, role=MessageRole.assistant, content=reply.text, source=_source(reply))
    db.add(coach_msg)
    db.flush()
    return user_msg, coach_msg


def end_session(db: Session, session: CoachSession, user: User, ai: AIProvider) -> CoachSession:
    now = datetime.now(timezone.utc)
    session.status = SessionStatus.ended
    session.ended_at = now
    session.active_seconds = compute_active_seconds(session, until=now)
    db.flush()
    analyze_session(db, session, user, ai)
    db.flush()
    db.refresh(session)
    return session
