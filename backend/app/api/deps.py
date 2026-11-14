from __future__ import annotations

from fastapi import Depends, HTTPException, status

from ..ai.base import AIProvider
from ..ai.factory import get_ai_provider
from ..models import User
from ..security import get_current_user

# Fournisseurs qui n'envoient aucune donnée à un tiers.
_LOCAL_PROVIDERS = {"demo-script", "none"}


def consented_ai(
    user: User = Depends(get_current_user), ai: AIProvider = Depends(get_ai_provider)
) -> AIProvider:
    """Exige le consentement explicite avant tout envoi de données au fournisseur d'IA."""
    if ai.name not in _LOCAL_PROVIDERS and not user.ai_consent:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "consent_required",
                "message": "Avant d'utiliser le coach IA, confirmez avoir pris connaissance des "
                "données transmises au fournisseur d'IA (Paramètres › Confidentialité).",
            },
        )
    return ai
