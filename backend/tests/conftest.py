from __future__ import annotations

import os
import tempfile

_db_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
# TEST_DATABASE_URL permet d'exécuter la suite contre PostgreSQL (base dédiée, vidée à chaque test).
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", f"sqlite:///{_db_file.name}")
os.environ["DISABLE_RATE_LIMIT"] = "1"
os.environ.pop("ANTHROPIC_API_KEY", None)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.ai.base import AIReply, AIProviderError, ChatTurn  # noqa: E402
from app.ai.factory import get_ai_provider  # noqa: E402
from app.analysis.engine import AIAnalysis  # noqa: E402
from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.exercises import ExerciseFeedback  # noqa: E402


class FakeProvider:
    """Fournisseur de test : réponses déterministes, inspectables."""

    name = "fake"

    def __init__(self) -> None:
        self.calls: list[list[ChatTurn]] = []
        self.analysis: dict | None = None
        self.fail = False

    def chat(self, system, turns, *, max_tokens=2000):
        if self.fail:
            raise AIProviderError("panne simulée")
        self.calls.append(turns)
        return AIReply(text=f"Réponse du coach n°{len(self.calls)}", provider=self.name)

    def structured(self, system, prompt, schema):
        if schema is AIAnalysis:
            return AIAnalysis.model_validate(self.analysis or DEFAULT_ANALYSIS)
        if schema is ExerciseFeedback:
            return ExerciseFeedback(feedback="Bonne structure.", strength="Exemple concret.", suggestion="Ajoutez une conclusion.", score=4)
        raise AssertionError(schema)


DEFAULT_ANALYSIS = {
    "summary": "Position claire, quelques formulations vagues.",
    "strengths": ["Exemple concret"],
    "improvements": ["Préciser « ralentir »", "Nommer les choses", "Conclure", "Quatrième axe ignoré"],
    "observations": [
        {
            "excerpt": "Si tu n'apprends pas, tu vas ralentir.",
            "type": "vocabulaire",
            "explanation": "« prendre du retard sur les évolutions » est plus précis.",
            "reformulation": "Si nous cessons d'apprendre, nous risquons de prendre du retard sur les évolutions de notre société.",
            "vocabulary": [{"term": "ralentir", "alternative": "prendre du retard sur", "definition": "Se retrouver derrière.", "example": "On peut prendre du retard sur ses concurrents."}],
            "exercise": "Employez « prendre du retard sur ».",
            "priority": True,
        },
        {
            "excerpt": "Une phrase que l'utilisateur n'a jamais écrite.",
            "type": "formulation_vague",
            "explanation": "Hallucination à rejeter.",
            "reformulation": None,
            "vocabulary": [],
            "exercise": None,
            "priority": False,
        },
    ],
    "scores": [
        {"criterion": "clarte", "score": 3, "rationale": "Compréhensible."},
        {"criterion": "qualite_arguments", "score": None, "rationale": "Pas assez de matière."},
        {"criterion": "structure", "score": 9, "rationale": "Hors bornes, doit être ramené à 5."},
    ],
    "follow_up_exercise": "Redites votre phrase avec « prendre du retard sur ».",
    "recommended_exercises": [{"type": "reformuler", "instruction": "Reformulez votre première phrase."}],
}


@pytest.fixture()
def fake_ai():
    provider = FakeProvider()
    app.dependency_overrides[get_ai_provider] = lambda: provider
    yield provider
    app.dependency_overrides.pop(get_ai_provider, None)


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def register(client: TestClient, email: str = "alice@example.com", consent: bool = True) -> dict:
    r = client.post("/api/auth/register", json={"email": email, "password": "motdepasse-solide", "display_name": "Alice"})
    assert r.status_code == 201, r.text
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    if consent:
        assert client.patch("/api/me", json={"ai_consent": True}, headers=headers).status_code == 200
    return headers
