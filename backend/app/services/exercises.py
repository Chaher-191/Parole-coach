"""Génération et évaluation des exercices personnalisés.

La génération est déterministe (aucune IA requise) : elle s'appuie sur les
observations réellement enregistrées, le vocabulaire à pratiquer et le critère
le plus faible. L'évaluation d'une réponse utilise l'IA si elle est disponible ;
sinon l'utilisateur peut s'auto-évaluer, et l'interface l'indique.
"""

from __future__ import annotations

import random
from datetime import datetime, timezone

from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..ai.base import AIProvider
from ..analysis.engine import CRITERIA
from ..coach.persona import exercise_eval_system_prompt
from ..models import (
    ContentSource,
    Exercise,
    ExerciseStatus,
    ExerciseType,
    Observation,
    ObservationType,
    SkillAssessment,
    User,
    VocabStatus,
    VocabularyEntry,
)

EXERCISE_LABELS = {
    ExerciseType.rephrase: "Reformuler une phrase",
    ExerciseType.explain: "Expliquer un concept simplement",
    ExerciseType.defend: "Défendre une opinion",
    ExerciseType.objection: "Répondre à une objection",
    ExerciseType.develop: "Développer un argument",
    ExerciseType.reuse_word: "Réutiliser un mot appris",
    ExerciseType.simulation: "Simulation de conversation",
}

# Critère principalement travaillé par chaque type d'exercice.
EXERCISE_CRITERION = {
    ExerciseType.rephrase: "precision_vocabulaire",
    ExerciseType.explain: "clarte",
    ExerciseType.defend: "qualite_arguments",
    ExerciseType.objection: "qualite_arguments",
    ExerciseType.develop: "structure",
    ExerciseType.reuse_word: "precision_vocabulaire",
    ExerciseType.simulation: "approfondissement",
}

CONCEPTS = [
    "l'inflation", "la photosynthèse", "un algorithme", "la démocratie représentative",
    "l'effet de serre", "un intérêt composé", "la mémoire à court terme", "un placebo",
]
OPINIONS = [
    "Les écrans devraient être limités pour les enfants.",
    "Le travail en équipe est plus efficace que le travail individuel.",
    "Il vaut mieux voyager lentement que loin.",
    "Apprendre une langue étrangère devrait être obligatoire toute la scolarité.",
    "Les villes devraient être interdites aux voitures individuelles.",
]
OBJECTIONS = [
    ("Il faut toujours dire ce que l'on pense.", "Mais dire toute la vérité peut blesser inutilement."),
    ("La lecture est indispensable pour bien s'exprimer.", "Pourtant, beaucoup de bons orateurs lisent peu."),
    ("La technologie nous fait gagner du temps.", "En réalité, elle crée surtout de nouvelles sollicitations."),
]
ARGUMENTS = [
    "Faire du sport améliore la concentration.",
    "Savoir écouter est aussi important que savoir parler.",
    "Les erreurs sont nécessaires pour apprendre.",
]
SIMULATIONS = [
    ("Pause café", "Un nouveau collègue arrive dans votre équipe. Engagez la conversation et posez-lui deux questions qui permettent d'aller au-delà des banalités."),
    ("Réunion", "Votre responsable propose une idée avec laquelle vous n'êtes pas d'accord. Exprimez votre désaccord avec tact et proposez une alternative."),
    ("Soirée", "Quelqu'un vous dit qu'il travaille dans un domaine que vous ne connaissez pas. Montrez votre intérêt et relancez l'échange."),
]


def _weakest_criterion(db: Session, user: User) -> str | None:
    rows = db.execute(
        select(SkillAssessment.criterion, func.avg(SkillAssessment.score))
        .where(SkillAssessment.user_id == user.id)
        .group_by(SkillAssessment.criterion)
    ).all()
    return min(rows, key=lambda r: r[1])[0] if rows else None


def generate_exercises(db: Session, user: User, count: int = 4) -> list[Exercise]:
    rng = random.Random()
    created: list[Exercise] = []
    already = set(
        db.scalars(
            select(Exercise.observation_id).where(Exercise.user_id == user.id, Exercise.observation_id.is_not(None))
        )
    )
    already_vocab = set(
        db.scalars(
            select(Exercise.vocabulary_id).where(
                Exercise.user_id == user.id,
                Exercise.vocabulary_id.is_not(None),
                Exercise.status == ExerciseStatus.pending,
            )
        )
    )

    # 1. Reformuler des extraits réellement relevés pendant les séances.
    observations = db.scalars(
        select(Observation)
        .where(
            Observation.user_id == user.id,
            Observation.type.not_in([ObservationType.good_expression, ObservationType.improvement]),
        )
        .order_by(Observation.is_priority.desc(), Observation.created_at.desc())
        .limit(10)
    ).all()
    for obs in observations:
        if len(created) >= 2:
            break
        if obs.id in already:
            continue
        ex_type = ExerciseType.develop if obs.type == ObservationType.weak_argument else ExerciseType.rephrase
        instruction = (
            "Développez cette idée en trois temps : votre position, une justification, un exemple concret."
            if ex_type == ExerciseType.develop
            else "Reformulez cette phrase de façon plus claire et plus précise, en gardant votre idée."
        )
        created.append(Exercise(
            user_id=user.id, type=ex_type, title=EXERCISE_LABELS[ex_type],
            prompt=f"« {obs.excerpt} »\n\n{instruction}",
            rationale=f"Issu d'une observation de séance : {obs.explanation}",
            observation_id=obs.id, is_demo=user.is_demo,
        ))

    # 2. Réutiliser du vocabulaire à pratiquer.
    vocab = db.scalars(
        select(VocabularyEntry)
        .where(
            VocabularyEntry.user_id == user.id,
            VocabularyEntry.status.in_([VocabStatus.to_discover, VocabStatus.to_practice, VocabStatus.acquiring]),
        )
        .order_by(VocabularyEntry.last_reviewed_at.is_(None).desc(), VocabularyEntry.created_at.desc())
        .limit(5)
    ).all()
    for entry in vocab:
        if entry.id in already_vocab:
            continue
        word = entry.alternative or entry.term
        created.append(Exercise(
            user_id=user.id, type=ExerciseType.reuse_word, title=EXERCISE_LABELS[ExerciseType.reuse_word],
            prompt=f"Employez « {word} » dans deux phrases que vous pourriez dire dans une vraie conversation, sur un sujet de votre choix.",
            rationale="Le vocabulaire actif se construit en réemployant les mots dans vos propres phrases.",
            vocabulary_id=entry.id, is_demo=user.is_demo,
        ))
        break

    # 3. Cibler le critère le plus faible (ou varier si aucune donnée).
    weakest = _weakest_criterion(db, user)
    by_criterion = {
        "clarte": [ExerciseType.explain],
        "precision_vocabulaire": [ExerciseType.explain],
        "structure": [ExerciseType.develop],
        "qualite_arguments": [ExerciseType.defend, ExerciseType.objection],
        "approfondissement": [ExerciseType.simulation],
    }
    pool = by_criterion.get(weakest, [ExerciseType.defend, ExerciseType.objection, ExerciseType.explain, ExerciseType.simulation])
    while len(created) < count:
        ex_type = rng.choice(pool)
        created.append(_template_exercise(user, ex_type, rng, weakest))
        pool = [t for t in ExerciseType if t not in (ExerciseType.rephrase, ExerciseType.reuse_word)]

    for ex in created:
        db.add(ex)
    db.flush()
    return created


def _template_exercise(user: User, ex_type: ExerciseType, rng: random.Random, weakest: str | None) -> Exercise:
    rationale = (
        f"Cible le critère « {CRITERIA[weakest]} », le moins élevé dans vos estimations récentes."
        if weakest and EXERCISE_CRITERION[ex_type] == weakest
        else "Exercice de variété pour travailler une autre compétence."
    )
    if ex_type == ExerciseType.explain:
        prompt = f"Expliquez {rng.choice(CONCEPTS)} à quelqu'un qui n'en a jamais entendu parler, en cinq phrases maximum et avec une comparaison."
    elif ex_type == ExerciseType.defend:
        prompt = f"Défendez ou contestez cette affirmation : « {rng.choice(OPINIONS)} » Donnez votre position, deux arguments et un exemple."
    elif ex_type == ExerciseType.objection:
        claim, objection = rng.choice(OBJECTIONS)
        prompt = f"Vous avez affirmé : « {claim} » On vous répond : « {objection} » Répondez à cette objection sans l'ignorer : reconnaissez ce qu'elle a de juste, puis précisez votre position."
    elif ex_type == ExerciseType.develop:
        prompt = f"Développez l'argument suivant : « {rng.choice(ARGUMENTS)} » Structure attendue : idée, justification, exemple, conclusion."
    else:
        title, situation = rng.choice(SIMULATIONS)
        prompt = f"{title} — {situation}"
    return Exercise(
        user_id=user.id, type=ex_type, title=EXERCISE_LABELS[ex_type], prompt=prompt,
        rationale=rationale, is_demo=user.is_demo,
    )


class ExerciseFeedback(BaseModel):
    feedback: str
    strength: str | None = Field(default=None, description="Point fort réel, ou null")
    suggestion: str
    improved_version: str | None = None
    score: int = Field(description="Estimation 1 à 5 de la réussite de l'exercice")


def evaluate_answer(db: Session, exercise: Exercise, user: User, ai: AIProvider, answer: str) -> Exercise:
    """Peut lever AIUnavailableError / AIProviderError : l'appelant décide quoi afficher."""
    prompt = (
        f"Type d'exercice : {EXERCISE_LABELS[exercise.type]}\n"
        f"Consigne : {exercise.prompt}\n\n"
        f"Réponse de l'utilisateur :\n<reponse>\n{answer}\n</reponse>"
    )
    result = ai.structured(exercise_eval_system_prompt(user.language), prompt, ExerciseFeedback)
    score = max(1, min(5, result.score))
    exercise.answer = answer
    exercise.feedback = result.model_dump() | {"score": score}
    exercise.feedback_source = ContentSource.ai
    _complete(exercise)
    db.add(SkillAssessment(
        user_id=user.id, exercise_id=exercise.id, criterion=EXERCISE_CRITERION[exercise.type],
        score=float(score), rationale=result.feedback, context_kind="exercise",
        context_key=exercise.type.value, source=ContentSource.ai,
    ))
    db.flush()
    return exercise


def self_assess(db: Session, exercise: Exercise, answer: str, rating: int) -> Exercise:
    """Auto-évaluation : enregistrée, mais jamais comptée comme une estimation du coach."""
    exercise.answer = answer
    exercise.self_rating = rating
    exercise.feedback_source = ContentSource.user
    _complete(exercise)
    db.flush()
    return exercise


def _complete(exercise: Exercise) -> None:
    exercise.status = ExerciseStatus.done
    exercise.completed_at = datetime.now(timezone.utc)
