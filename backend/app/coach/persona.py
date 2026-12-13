"""Comportement configurable du coach.

Ce module est le point unique de configuration de la personnalité et de la
méthode de correction. Les textes dépendant de la langue vivent dans
``app/coach/locales/<langue>.py`` : ajouter une langue = ajouter un fichier.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from importlib import import_module

from ..models import CorrectionStyle, Level


@dataclass(frozen=True)
class CoachProfile:
    """Paramètres de comportement, indépendants de la langue."""

    # Nombre maximal de questions par réponse : favorise l'échange, évite l'interrogatoire.
    max_questions_per_reply: int = 1
    # Longueur cible d'une réponse (en phrases) pendant la conversation.
    reply_sentences: tuple[int, int] = (2, 6)
    # Nombre d'axes d'amélioration présentés en fin de séance.
    priority_axes: int = 3
    # Fréquence des remarques sur la forme selon le style choisi par l'utilisateur.
    correction_frequency: dict[CorrectionStyle, str] = field(
        default_factory=lambda: {
            CorrectionStyle.discreet: "rare",
            CorrectionStyle.balanced: "occasional",
            CorrectionStyle.demanding: "frequent",
        }
    )


DEFAULT_PROFILE = CoachProfile()


def _locale(language: str):
    try:
        return import_module(f"app.coach.locales.{language}")
    except ModuleNotFoundError:
        return import_module("app.coach.locales.fr")


def build_chat_system_prompt(
    *,
    language: str,
    display_name: str,
    level: Level,
    goal: str | None,
    correction_style: CorrectionStyle,
    topic_title: str,
    topic_brief: str | None,
    profile: CoachProfile = DEFAULT_PROFILE,
) -> str:
    loc = _locale(language)
    return loc.CHAT_SYSTEM_TEMPLATE.format(
        name=display_name,
        level=loc.LEVEL_LABELS[level],
        goal=goal or loc.NO_GOAL,
        correction=loc.CORRECTION_GUIDANCE[profile.correction_frequency[correction_style]],
        topic=topic_title,
        topic_brief=topic_brief or loc.NO_BRIEF,
        min_s=profile.reply_sentences[0],
        max_s=profile.reply_sentences[1],
        max_q=profile.max_questions_per_reply,
    )


def kickoff_message(language: str, topic_title: str) -> str:
    """Message technique (non affiché) qui demande au coach d'ouvrir la séance."""
    return _locale(language).KICKOFF.format(topic=topic_title)


def open_kickoff_message(language: str, suggestions: list[str]) -> str:
    """Message technique d'ouverture quand l'utilisateur laisse le coach lui demander son sujet."""
    return _locale(language).KICKOFF_OPEN.format(suggestions="\n".join(f"- {s}" for s in suggestions))


def open_topic_brief(language: str) -> str:
    return _locale(language).OPEN_TOPIC_BRIEF


def analysis_system_prompt(language: str, profile: CoachProfile = DEFAULT_PROFILE) -> str:
    return _locale(language).ANALYSIS_SYSTEM.format(axes=profile.priority_axes)


def exercise_eval_system_prompt(language: str) -> str:
    return _locale(language).EXERCISE_EVAL_SYSTEM
