"""Fournisseur Anthropic (Claude). La clé n'existe que côté serveur."""

from __future__ import annotations

import logging

import anthropic

from .base import AIProviderError, AIReply, ChatTurn, T

log = logging.getLogger(__name__)

_FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AnthropicProvider:
    name = "anthropic"

    def __init__(
        self,
        api_key: str,
        model: str,
        effort_chat: str = "medium",
        effort_analysis: str = "high",
        refusal_fallback: bool = True,
    ) -> None:
        self._client = anthropic.Anthropic(api_key=api_key, max_retries=2, timeout=120.0)
        self.model = model
        self.effort_chat = effort_chat
        self.effort_analysis = effort_analysis
        self.refusal_fallback = refusal_fallback

    def chat(self, system: str, turns: list[ChatTurn], *, max_tokens: int = 2000) -> AIReply:
        messages = [{"role": t.role, "content": t.content} for t in turns]
        kwargs: dict = {}
        if self.refusal_fallback:
            # Repli côté serveur si le modèle décline une requête (catégories de sécurité).
            kwargs = {"betas": [_FALLBACK_BETA], "fallbacks": "default"}
        try:
            response = self._client.beta.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=messages,
                output_config={"effort": self.effort_chat},
                **kwargs,
            )
        except anthropic.APIError as exc:  # noqa: BLE001 - converti en message utilisateur
            raise AIProviderError(_describe(exc)) from exc

        if response.stop_reason == "refusal":
            raise AIProviderError(
                "Le fournisseur d'IA a refusé de répondre à ce message. Essayez de reformuler."
            )
        text = "".join(b.text for b in response.content if b.type == "text").strip()
        if not text:
            raise AIProviderError("Le fournisseur d'IA a renvoyé une réponse vide.")
        return AIReply(text=text, provider=self.name, model=response.model)

    def structured(self, system: str, prompt: str, schema: type[T]) -> T:
        try:
            response = self._client.messages.parse(
                model=self.model,
                max_tokens=16000,
                system=system,
                messages=[{"role": "user", "content": prompt}],
                output_format=schema,
                output_config={"effort": self.effort_analysis},
            )
        except anthropic.APIError as exc:  # noqa: BLE001
            raise AIProviderError(_describe(exc)) from exc
        if response.stop_reason == "refusal":
            raise AIProviderError("Le fournisseur d'IA a refusé de produire l'analyse.")
        if response.stop_reason == "max_tokens" or response.parsed_output is None:
            raise AIProviderError("L'analyse générée est incomplète.")
        return response.parsed_output


def _describe(exc: anthropic.APIError) -> str:
    if isinstance(exc, anthropic.AuthenticationError):
        return "La clé d'API configurée est invalide."
    if isinstance(exc, anthropic.PermissionDeniedError):
        return "La clé d'API n'a pas accès à ce modèle."
    if isinstance(exc, anthropic.RateLimitError):
        return "Limite d'utilisation du fournisseur atteinte. Réessayez dans un instant."
    if isinstance(exc, anthropic.APIConnectionError):
        return "Impossible de joindre le fournisseur d'IA (réseau)."
    if isinstance(exc, anthropic.APIStatusError):
        log.warning("Erreur fournisseur IA %s: %s", exc.status_code, exc.message)
        if exc.status_code >= 500:
            return "Le fournisseur d'IA rencontre une erreur temporaire."
        return "La requête au fournisseur d'IA a été rejetée."
    return "Erreur inattendue du fournisseur d'IA."
