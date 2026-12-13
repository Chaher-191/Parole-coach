"""Fournisseur « démonstration » : réponses PRÉ-ÉCRITES, sans aucune IA.

Utilisé uniquement pour les comptes de démonstration lorsqu'aucune clé n'est
configurée. Chaque réponse est marquée ``scripted=True`` et l'interface l'affiche
explicitement comme telle. Il ne produit jamais d'analyse : l'analyse de fin de
séance retombe alors sur les détecteurs heuristiques locaux.
"""

from __future__ import annotations

from .base import AIReply, AIUnavailableError, ChatTurn, T

_SCRIPT = [
    "Bienvenue dans cette séance de démonstration. Pour commencer : quelle idée "
    "aimeriez-vous défendre aujourd'hui, et pourquoi vous tient-elle à cœur ?",
    "Merci. Pouvez-vous illustrer cette idée par un exemple concret, tiré de votre "
    "expérience ou de l'actualité ?",
    "Voici une objection possible : certains diraient que cela dépend surtout du "
    "contexte. Que leur répondriez-vous ?",
    "Intéressant. Si vous deviez résumer votre position en une seule phrase, "
    "laquelle choisiriez-vous ?",
    "Nous approchons d'une bonne pause. Vous pouvez terminer la séance pour voir "
    "l'analyse (en mode démo, seuls les détecteurs locaux sont utilisés).",
]


def _open_opening(kickoff: str) -> str:
    """Ouverture pré-écrite d'une séance sans sujet : reprend les sujets proposés."""
    suggestions = [line[2:].strip() for line in kickoff.splitlines() if line.startswith("- ")]
    listed = " ; ".join(f"« {s} »" for s in suggestions)
    return (
        "Bonjour et bienvenue dans cette séance de démonstration ! Avez-vous un sujet en tête "
        f"aujourd'hui ? Sinon, vous pouvez choisir parmi ceux-ci : {listed}."
    )


class DemoScriptProvider:
    name = "demo-script"

    def chat(self, system: str, turns: list[ChatTurn], *, max_tokens: int = 2000) -> AIReply:
        assistant_turns = sum(1 for t in turns if t.role == "assistant")
        if assistant_turns == 0 and turns and "sans sujet imposé" in turns[0].content:
            return AIReply(text=_open_opening(turns[0].content), provider=self.name, scripted=True)
        text = _SCRIPT[min(assistant_turns, len(_SCRIPT) - 1)]
        return AIReply(text=text, provider=self.name, scripted=True)

    def structured(self, system: str, prompt: str, schema: type[T]) -> T:
        raise AIUnavailableError("Analyse IA indisponible en mode démonstration sans clé d'API.")
