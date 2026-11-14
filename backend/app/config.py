"""Configuration centralisée, lue depuis les variables d'environnement.

Aucun secret n'est codé en dur : la clé d'API du fournisseur d'IA et la clé de
signature des jetons proviennent exclusivement de l'environnement.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache

_INSECURE_DEV_SECRET = "dev-only-insecure-secret-change-me"


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_list(name: str, default: str) -> list[str]:
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", "sqlite:///./parole_coach.db")
    )
    secret_key: str = field(default_factory=lambda: os.getenv("SECRET_KEY", _INSECURE_DEV_SECRET))
    token_ttl_minutes: int = field(
        default_factory=lambda: int(os.getenv("TOKEN_TTL_MINUTES", str(60 * 24 * 7)))
    )
    cors_origins: list[str] = field(
        default_factory=lambda: _env_list("CORS_ORIGINS", "http://localhost:5173")
    )

    # IA
    ai_provider: str = field(default_factory=lambda: os.getenv("AI_PROVIDER", "anthropic"))
    anthropic_api_key: str | None = field(
        default_factory=lambda: os.getenv("ANTHROPIC_API_KEY") or None
    )
    ai_model: str = field(default_factory=lambda: os.getenv("AI_MODEL", "claude-opus-5-5"))
    ai_effort_chat: str = field(default_factory=lambda: os.getenv("AI_EFFORT_CHAT", "medium"))
    ai_effort_analysis: str = field(
        default_factory=lambda: os.getenv("AI_EFFORT_ANALYSIS", "high")
    )
    ai_refusal_fallback: bool = field(
        default_factory=lambda: _env_bool("AI_REFUSAL_FALLBACK", True)
    )

    # Démonstration et confidentialité
    demo_enabled: bool = field(default_factory=lambda: _env_bool("DEMO_ENABLED", True))
    demo_account_ttl_hours: int = field(
        default_factory=lambda: int(os.getenv("DEMO_ACCOUNT_TTL_HOURS", "24"))
    )
    default_retention_days: int | None = field(
        default_factory=lambda: (
            int(os.getenv("DEFAULT_RETENTION_DAYS")) if os.getenv("DEFAULT_RETENTION_DAYS") else None
        )
    )

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    def validate(self) -> None:
        if self.is_production and (
            self.secret_key == _INSECURE_DEV_SECRET or len(self.secret_key) < 32
        ):
            raise RuntimeError(
                "SECRET_KEY doit être défini (32 caractères minimum) en production."
            )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate()
    return settings
