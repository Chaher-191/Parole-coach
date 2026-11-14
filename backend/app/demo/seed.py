"""Données de démonstration FICTIVES.

Chaque visiteur du mode démo reçoit un compte isolé (``is_demo=True``), supprimé
automatiquement après ``DEMO_ACCOUNT_TTL_HOURS``. Tout le contenu créé ici porte
la source ``demo`` et l'interface l'affiche comme tel.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from ..models import (
    AnalysisStatus,
    CoachSession,
    ContentSource,
    Exercise,
    ExerciseStatus,
    ExerciseType,
    Level,
    Message,
    MessageRole,
    Observation,
    ObservationType,
    SessionStatus,
    SkillAssessment,
    User,
    VocabStatus,
    VocabularyEntry,
)
from ..security import hash_password

DEMO = ContentSource.demo

SESSIONS = [
    {
        "days_ago": 12,
        "topic_id": "apprendre-toute-sa-vie",
        "title": "Faut-il apprendre toute sa vie ?",
        "category": "idees",
        "minutes": 14,
        "messages": [
            ("assistant", "On entend souvent qu'il faut apprendre toute sa vie. Est-ce une conviction pour vous, ou plutôt une injonction un peu à la mode ?"),
            ("user", "Pour moi c'est important parce que le monde change vite. Si tu n'apprends pas, tu vas ralentir. Il y a plein de trucs qui changent tout le temps."),
            ("assistant", "Vous dites « ralentir » : ralentir par rapport à quoi, ou à qui ? J'aimerais comprendre ce que vous avez en tête."),
            ("user", "Par rapport aux autres et à la société. Genre au travail, les outils changent, et si tu suis pas tu es un peu dépassé."),
            ("assistant", "C'est un exemple parlant. Mais on pourrait vous objecter qu'on peut très bien vivre heureux sans courir après chaque nouveauté. Qu'en pensez-vous ?"),
            ("user", "C'est vrai, mais apprendre c'est pas forcément courir. Ça peut être lire, discuter, comprendre des choses nouvelles à son rythme."),
        ],
        "summary": "Séance fictive de démonstration. Vous avez défendu une position claire et répondu à l'objection en nuançant le sens du mot « apprendre ». Certaines idées restaient formulées de façon générale.",
        "strengths": ["Réponse nuancée à l'objection (« apprendre, ce n'est pas forcément courir »).", "Exemple concret tiré du monde du travail."],
        "improvements": ["Préciser les verbes généraux comme « ralentir ».", "Remplacer « plein de trucs » par des exemples nommés.", "Relier explicitement l'exemple à la thèse."],
        "follow_up": "Redites votre première phrase en utilisant « prendre du retard sur ».",
        "observations": [
            {
                "excerpt": "Si tu n'apprends pas, tu vas ralentir.",
                "type": ObservationType.vocabulary,
                "explanation": "Le verbe « ralentir » est compréhensible, mais « prendre du retard sur les évolutions » exprime plus précisément l'idée dans ce contexte.",
                "reformulation": "Si nous cessons d'apprendre, nous risquons de prendre du retard sur les évolutions de notre société.",
                "vocab": [{"term": "ralentir", "alternative": "prendre du retard sur", "definition": "Avancer moins vite que quelque chose ou quelqu'un et se retrouver derrière.", "example": "Sans formation continue, une entreprise peut prendre du retard sur ses concurrents."}],
                "exercise": "Utilisez « prendre du retard sur » dans une phrase à propos de votre métier.",
                "priority": True,
            },
            {
                "excerpt": "Il y a plein de trucs qui changent tout le temps.",
                "type": ObservationType.vague,
                "explanation": "« Plein de trucs » ne dit pas ce qui change. Nommer deux exemples rend l'argument vérifiable et plus convaincant.",
                "reformulation": "Les outils de travail et les façons de communiquer évoluent sans cesse.",
                "vocab": [{"term": "changer tout le temps", "alternative": "évoluer sans cesse", "definition": "Se transformer de manière continue.", "example": "Les usages numériques évoluent sans cesse."}],
                "exercise": "Citez deux choses précises qui ont changé dans votre quotidien depuis cinq ans.",
                "priority": True,
            },
            {
                "excerpt": "apprendre c'est pas forcément courir",
                "type": ObservationType.good_expression,
                "explanation": "Cette image répond directement à l'objection et redéfinit le débat : c'est une belle formule à conserver.",
                "reformulation": None,
                "vocab": [],
                "exercise": None,
                "priority": False,
            },
        ],
        "scores": {"clarte": 3, "precision_vocabulaire": 2, "structure": 3, "qualite_arguments": 3, "approfondissement": 3},
    },
    {
        "days_ago": 6,
        "topic_id": "teletravail",
        "title": "Le télétravail : progrès ou isolement ?",
        "category": "travail",
        "minutes": 11,
        "messages": [
            ("assistant", "Le télétravail divise beaucoup. De votre côté, l'avez-vous vécu comme une libération ou plutôt comme une contrainte ?"),
            ("user", "Un peu les deux. Je gagne du temps de trajet, ce qui me permet de mieux organiser mes journées, mais les échanges informels avec les collègues me manquent."),
            ("assistant", "Vous distinguez bien deux effets. Lequel pèse le plus lourd pour vous, et pourquoi ?"),
            ("user", "Je dirais que le gain de temps compte plus, parce qu'il améliore ma concentration. En revanche, il faut compenser l'isolement, par exemple avec une journée par semaine au bureau."),
        ],
        "summary": "Séance fictive de démonstration. Votre raisonnement suit une structure claire : constat, hiérarchisation, solution. Le vocabulaire est plus précis que lors de la séance précédente de même type.",
        "strengths": ["Structure argumentative complète : position, justification, solution.", "Emploi de connecteurs logiques (« en revanche », « parce que »)."],
        "improvements": ["Illustrer l'amélioration de la concentration par un exemple.", "Anticiper une objection à la solution proposée.", "Varier les verbes d'opinion (« je dirais »)."],
        "follow_up": "Formulez une objection à votre propre solution, puis répondez-y.",
        "observations": [
            {
                "excerpt": "Je dirais que le gain de temps compte plus, parce qu'il améliore ma concentration.",
                "type": ObservationType.weak_argument,
                "explanation": "L'argument est pertinent, mais l'effet sur la concentration est affirmé sans exemple. Un cas concret le rendrait plus solide.",
                "reformulation": "Le gain de temps l'emporte, car il améliore ma concentration : je consacre désormais mes matinées aux tâches qui exigent le plus d'attention.",
                "vocab": [{"term": "compter plus", "alternative": "l'emporter", "definition": "Être plus important, avoir plus de poids qu'autre chose.", "example": "Pour moi, la qualité de vie l'emporte sur le salaire."}],
                "exercise": "Utilisez « l'emporter sur » pour comparer deux avantages d'une situation.",
                "priority": True,
            },
            {
                "excerpt": "En revanche, il faut compenser l'isolement",
                "type": ObservationType.improvement,
                "explanation": "Vous introduisez la nuance par un connecteur logique, ce qui rend la structure de votre raisonnement explicite.",
                "reformulation": None,
                "vocab": [],
                "exercise": None,
                "priority": False,
            },
        ],
        "scores": {"clarte": 4, "precision_vocabulaire": 3, "structure": 4, "qualite_arguments": 3, "approfondissement": 3},
    },
    {
        "days_ago": 2,
        "topic_id": "soiree",
        "title": "Engager la conversation avec un inconnu",
        "category": "social",
        "minutes": 8,
        "messages": [
            ("assistant", "Imaginons : vous êtes à un anniversaire et vous ne connaissez presque personne. Comment engageriez-vous la conversation avec la personne à côté de vous ?"),
            ("user", "Je lui demanderais comment elle connaît la personne qui fête son anniversaire. C'est simple et ça permet de trouver un point commun."),
            ("assistant", "Bonne entrée en matière. Elle vous répond : « On travaillait ensemble avant. » Que dites-vous ensuite ?"),
            ("user", "Je demanderais dans quel domaine, et ce qu'elle a aimé dans ce travail."),
        ],
        "summary": "Séance fictive de démonstration. Vous proposez des questions ouvertes et pertinentes. Les réponses restent courtes : développer davantage aiderait l'échange à s'installer.",
        "strengths": ["Question d'ouverture naturelle qui crée un point commun."],
        "improvements": ["Partager un élément personnel après chaque question pour équilibrer l'échange.", "Développer davantage vos réponses."],
        "follow_up": "Rejouez la scène en ajoutant une anecdote personnelle après votre question.",
        "observations": [
            {
                "excerpt": "Je demanderais dans quel domaine, et ce qu'elle a aimé dans ce travail.",
                "type": ObservationType.structure,
                "explanation": "Les questions sont bonnes, mais enchaîner deux questions sans rien partager peut donner une impression d'interrogatoire.",
                "reformulation": "Ah, vous étiez collègues ! Dans quel domaine ? Moi, j'ai découvert mon métier un peu par hasard, alors je suis toujours curieux de savoir comment les gens ont choisi le leur.",
                "vocab": [],
                "exercise": "Formulez une question de relance suivie d'une phrase sur vous.",
                "priority": True,
            },
        ],
        "scores": {"clarte": 4, "approfondissement": 2},
    },
]

EXTRA_VOCAB = [
    ("dire", "souligner", "Mettre en évidence un point important.", "Je voudrais souligner l'importance de l'écoute.", VocabStatus.acquiring),
    ("important", "déterminant", "Qui a une influence décisive sur le résultat.", "La confiance est un facteur déterminant dans une équipe.", VocabStatus.mastered),
]


def create_demo_user(db: Session) -> User:
    now = datetime.now(timezone.utc)
    user = User(
        email=f"demo-{secrets.token_hex(6)}@demo.local",
        password_hash=hash_password(secrets.token_urlsafe(24)),
        display_name="Visiteur",
        main_goal="Exprimer mes idées plus clairement en réunion et en débat.",
        level=Level.intermediate,
        is_demo=True,
        ai_consent=False,
    )
    db.add(user)
    db.flush()

    for spec in SESSIONS:
        started = now - timedelta(days=spec["days_ago"], hours=2)
        session = CoachSession(
            user_id=user.id, topic_id=spec["topic_id"], topic_title=spec["title"],
            topic_category=spec["category"], status=SessionStatus.ended, started_at=started,
            ended_at=started + timedelta(minutes=spec["minutes"]), active_seconds=spec["minutes"] * 60,
            analysis_status=AnalysisStatus.complete, summary=spec["summary"],
            strengths=spec["strengths"], improvements=spec["improvements"],
            follow_up_exercise=spec["follow_up"], is_demo=True,
            analysis_note="Données de démonstration fictives : cette analyse a été rédigée à la main, pas générée par une IA.",
            recommended_exercises=[{"type": "reformuler", "instruction": spec["follow_up"]}],
        )
        db.add(session)
        db.flush()
        for i, (role, content) in enumerate(spec["messages"]):
            db.add(Message(
                session_id=session.id, role=MessageRole(role), content=content,
                source=DEMO if role == "assistant" else ContentSource.user,
                created_at=started + timedelta(minutes=i * 2),
            ))
        for o in spec["observations"]:
            obs = Observation(
                user_id=user.id, session_id=session.id, excerpt=o["excerpt"], type=o["type"],
                explanation=o["explanation"], reformulation=o["reformulation"], vocabulary=o["vocab"],
                exercise=o["exercise"], source=DEMO, is_priority=o["priority"],
                bookmarked=o["reformulation"] is not None, created_at=session.ended_at,
            )
            db.add(obs)
            for v in o["vocab"]:
                db.add(VocabularyEntry(
                    user_id=user.id, session_id=session.id, term=v["term"], alternative=v["alternative"],
                    definition=v["definition"], example=v["example"], status=VocabStatus.to_practice,
                    is_demo=True, created_at=session.ended_at,
                ))
        for criterion, score in spec["scores"].items():
            db.add(SkillAssessment(
                user_id=user.id, session_id=session.id, criterion=criterion, score=float(score),
                rationale="Estimation fictive (démonstration).", context_kind="session",
                context_key=spec["category"], source=DEMO, created_at=session.ended_at,
            ))

    for term, alt, definition, example, status in EXTRA_VOCAB:
        db.add(VocabularyEntry(
            user_id=user.id, term=term, alternative=alt, definition=definition, example=example,
            status=status, is_demo=True, review_count=3, last_reviewed_at=now - timedelta(days=1),
        ))

    db.add(Exercise(
        user_id=user.id, type=ExerciseType.objection, title="Répondre à une objection",
        prompt="Vous avez affirmé : « La lecture est indispensable pour bien s'exprimer. » On vous répond : « Pourtant, beaucoup de bons orateurs lisent peu. » Répondez à cette objection sans l'ignorer.",
        rationale="Exercice de démonstration.", status=ExerciseStatus.done, is_demo=True,
        answer="C'est vrai que certains orateurs lisent peu, mais ils écoutent beaucoup : la lecture n'est pas le seul moyen d'enrichir son expression, c'est l'un des plus accessibles.",
        feedback={
            "feedback": "Retour fictif (démonstration) : vous reconnaissez la part de vérité de l'objection puis reformulez votre thèse de façon plus nuancée.",
            "strength": "La concession (« c'est vrai que… mais… ») est bien amenée.",
            "suggestion": "Ajoutez un exemple d'orateur pour appuyer votre propos.",
            "improved_version": None,
            "score": 4,
        },
        feedback_source=DEMO, completed_at=now - timedelta(days=1), created_at=now - timedelta(days=1),
    ))
    db.flush()
    return user
