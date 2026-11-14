"""Couche d'abstraction des fournisseurs d'IA.

Le reste de l'application ne dépend que de :class:`AIProvider`. Pour ajouter un
fournisseur, implémenter ``chat`` et ``structured`` puis l'enregistrer dans
``app/ai/factory.py``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


@dataclass
class ChatTurn:
    role: Literal["user", "assistant"]
    content: str


@dataclass
class AIReply:
    text: str
    provider: str
    model: str | None = None
    scripted: bool = False  # True = réponse pré-écrite du mode démo (pas d'IA)


class AIUnavailableError(RuntimeError):
    """Aucun fournisseur d'IA n'est configuré (pas de clé, fournisseur désactivé)."""


class AIProviderError(RuntimeError):
    """Le fournisseur a échoué (réseau, quota, refus...). Message destiné à l'utilisateur."""


class AIProvider(Protocol):
    name: str

    def chat(self, system: str, turns: list[ChatTurn], *, max_tokens: int = 2000) -> AIReply:
        """Réponse conversationnelle à partir de l'historique complet."""
        ...

    def structured(self, system: str, prompt: str, schema: type[T]) -> T:
        """Réponse validée contre un schéma Pydantic (analyse, évaluation)."""
        ...
