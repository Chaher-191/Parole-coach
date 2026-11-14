"""Banque de sujets de conversation. La catégorie sert à comparer des séances similaires."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Topic:
    id: str
    title: str
    category: str
    brief: str


CATEGORIES = {
    "societe": "Société",
    "travail": "Travail",
    "social": "Vie sociale",
    "idees": "Idées et opinions",
    "explication": "Expliquer",
    "libre": "Sujet libre",
}

TOPICS: list[Topic] = [
    Topic("apprendre-toute-sa-vie", "Faut-il apprendre toute sa vie ?", "idees",
          "Défendre une position, la justifier et répondre aux objections."),
    Topic("teletravail", "Le télétravail : progrès ou isolement ?", "travail",
          "Peser les avantages et les inconvénients, puis prendre position."),
    Topic("reseaux-sociaux", "Les réseaux sociaux rapprochent-ils les gens ?", "societe",
          "Argumenter avec des exemples concrets."),
    Topic("ia-quotidien", "L'intelligence artificielle dans notre quotidien", "societe",
          "Exprimer une opinion nuancée sur un sujet technique."),
    Topic("presenter-projet", "Présenter un projet qui vous tient à cœur", "travail",
          "Structurer une présentation claire : contexte, objectif, étapes, impact."),
    Topic("entretien", "Se présenter lors d'un entretien", "travail",
          "Parler de son parcours avec précision et assurance."),
    Topic("soiree", "Engager la conversation avec un inconnu", "social",
          "S'entraîner à poser des questions et à relancer un échange."),
    Topic("desaccord", "Exprimer un désaccord avec tact", "social",
          "Défendre son point de vue sans braquer son interlocuteur."),
    Topic("expliquer-concept", "Expliquer simplement un concept que vous maîtrisez", "explication",
          "Rendre une idée complexe accessible, avec une analogie ou un exemple."),
    Topic("livre-film", "Un livre ou un film qui vous a marqué", "idees",
          "Raconter, décrire et justifier une appréciation."),
]

_BY_ID = {t.id: t for t in TOPICS}


def get_topic(topic_id: str | None) -> Topic | None:
    return _BY_ID.get(topic_id) if topic_id else None


def list_topics() -> list[dict]:
    return [asdict(t) | {"category_label": CATEGORIES[t.category]} for t in TOPICS]
