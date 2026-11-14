"""Sélection du fournisseur d'IA selon la configuration et l'utilisateur."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends

from ..config import Settings, get_settings
from ..models import User
from ..security import get_current_user
from .base import AIProvider, AIReply, AIUnavailableError, ChatTurn, T
from .demo_provider import DemoScriptProvider

NO_KEY_MESSAGE = (
    "Aucune clé d'API n'est configurée sur le serveur : le coach IA est indisponible. "
    "Ajoutez ANTHROPIC_API_KEY dans le fichier .env du backend, ou essayez le mode démonstration."
)


class UnavailableProvider:
    name = "none"

    def __init__(self, reason: str = NO_KEY_MESSAGE) -> None:
        self.reason = reason

    def chat(self, system: str, turns: list[ChatTurn], *, max_tokens: int = 2000) -> AIReply:
        raise AIUnavailableError(self.reason)

    def structured(self, system: str, prompt: str, schema: type[T]) -> T:
        raise AIUnavailableError(self.reason)


_cached: dict[str, AIProvider] = {}


def build_real_provider(settings: Settings) -> AIProvider | None:
    if settings.ai_provider == "anthropic" and settings.anthropic_api_key:
        if "anthropic" not in _cached:
            from .anthropic_provider import AnthropicProvider

            _cached["anthropic"] = AnthropicProvider(
                api_key=settings.anthropic_api_key,
                model=settings.ai_model,
                effort_chat=settings.ai_effort_chat,
                effort_analysis=settings.ai_effort_analysis,
                refusal_fallback=settings.ai_refusal_fallback,
            )
        return _cached["anthropic"]
    return None


@dataclass
class ProviderStatus:
    configured: bool
    provider: str
    model: str | None


def provider_status(settings: Settings) -> ProviderStatus:
    real = build_real_provider(settings)
    return ProviderStatus(
        configured=real is not None,
        provider=settings.ai_provider if real else "none",
        model=settings.ai_model if real else None,
    )


def get_ai_provider(
    user: User = Depends(get_current_user), settings: Settings = Depends(get_settings)
) -> AIProvider:
    """Dépendance FastAPI : remplaçable dans les tests via ``dependency_overrides``."""
    real = build_real_provider(settings)
    if real is not None:
        return real
    if user.is_demo:
        return DemoScriptProvider()
    return UnavailableProvider()
