# Parole — coach de communication orale par IA

Application web responsive pour améliorer l'expression orale : clarté, précision du
vocabulaire, fluidité, argumentation et aisance sociale. Le coach est d'abord un
interlocuteur naturel ; il devient professeur à la fin de chaque séance (bilan, trois axes
prioritaires, reformulations expliquées, exercice court).

- **Frontend** : React 19, TypeScript, Vite, Tailwind CSS 4, Recharts
- **Backend** : Python 3.13, FastAPI, SQLAlchemy 2, Alembic
- **Base de données** : PostgreSQL (SQLite accepté pour le développement local et les tests)
- **IA** : Claude (Anthropic) derrière une couche d'abstraction remplaçable
- **Déploiement** : Docker Compose

Voir aussi : [architecture](docs/ARCHITECTURE.md) · [fonctionnalités, limites et feuille de route](docs/FONCTIONNALITES.md)

## Arborescence

```
parole-coach/
├── docker-compose.yml        # PostgreSQL + API + frontend (nginx), exposé sur 127.0.0.1:8080
├── .env.example              # toutes les variables, sans secret
├── backend/
│   ├── app/
│   │   ├── main.py           # création de l'app, CORS, en-têtes de sécurité, erreurs IA
│   │   ├── config.py         # configuration par variables d'environnement
│   │   ├── models.py         # modèles SQLAlchemy (isolation par user_id)
│   │   ├── schemas.py        # contrats d'API validés (Pydantic)
│   │   ├── security.py       # scrypt, JWT, limitation de débit
│   │   ├── api/              # routes : auth, sessions, vocabulary, exercises, insights
│   │   ├── ai/               # abstraction fournisseur : Anthropic, démo scriptée, indisponible
│   │   ├── coach/            # personnalité configurable, sujets, textes par langue (locales/fr.py)
│   │   ├── analysis/         # moteur d'analyse : détecteurs locaux + analyse IA vérifiée
│   │   ├── services/         # séances, exercices, vocabulaire, progression, confidentialité
│   │   └── demo/seed.py      # données de démonstration fictives
│   ├── alembic/versions/     # migrations
│   └── tests/                # pytest : parcours principaux, isolation, heuristiques
└── frontend/
    ├── src/
    │   ├── api/              # client HTTP et types
    │   ├── components/       # design system, layout, graphiques, saisie + dictée
    │   ├── pages/            # 7 écrans + détail de séance + connexion
    │   ├── speech/           # interface SpeechInput + dictée du navigateur
    │   └── test/             # vitest
    ├── e2e/smoke.cjs         # parcours de bout en bout (Playwright)
    └── nginx.conf            # service statique + proxy /api + CSP
```

## Lancement avec Docker (recommandé)

```bash
cp .env.example .env
```

Éditez `.env` : `SECRET_KEY` (longue valeur aléatoire), `POSTGRES_PASSWORD`, et
`ANTHROPIC_API_KEY` si vous voulez le coach IA réel. Puis :

```bash
docker compose up --build
```

L'application est sur http://localhost:8080 (liée à `127.0.0.1` uniquement). Les migrations
sont appliquées automatiquement au démarrage du backend.

## Lancement local (sans Docker)

Backend (SQLite par défaut ; définissez `DATABASE_URL` pour PostgreSQL) :

```bash
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
ANTHROPIC_API_KEY=... uvicorn app.main:app --reload --port 8000
```

Frontend (le serveur Vite redirige `/api` vers le port 8000) :

```bash
cd frontend
npm install
npm run dev
```

Ouvrez http://localhost:5173. La documentation interactive de l'API est sur
http://localhost:8000/api/docs (désactivée quand `APP_ENV=production`).

## Sans clé d'API

- Un compte réel affiche un message explicite (« Coach IA indisponible ») ; rien n'est simulé.
- Le bouton **« Essayer le mode démonstration »** crée un compte temporaire séparé, avec trois
  séances, analyses, mots et estimations **fictifs**, clairement signalés. Dans ce mode, le coach
  répond par des messages **pré-écrits** marqués « Réponse pré-écrite (démo, pas d'IA) », et
  l'analyse de fin de séance se limite aux détecteurs locaux, ce que le bilan indique.

## Tests

```bash
cd backend && python -m pytest -q
```

15 tests : parcours complet (démarrer, envoyer, terminer, analyser, retrouver), rejet des
extraits inventés par l'IA, carnet de vocabulaire, isolation entre utilisateurs, absence de
clé, consentement, panne du fournisseur, mode démo, exercices, export et suppression.
Pour les exécuter contre PostgreSQL :
`TEST_DATABASE_URL=postgresql+psycopg://user:mdp@localhost:5432/base_de_test python -m pytest`
(la base est vidée à chaque test : utilisez une base dédiée).

```bash
cd frontend && npm test && npm run typecheck
```

Parcours de bout en bout dans Chromium (application démarrée au préalable) :

```bash
cd frontend && node e2e/smoke.cjs
```

Variable `E2E_BASE` pour cibler une autre adresse, par exemple `http://localhost:8080` avec Docker.

## Configuration du coach

- Personnalité, méthode de correction, nombre d'axes prioritaires : `backend/app/coach/persona.py`
- Textes et prompts en français : `backend/app/coach/locales/fr.py` (ajouter une langue = ajouter un fichier)
- Sujets de conversation : `backend/app/coach/topics.py`
- Modèle et niveau d'effort : variables `AI_MODEL`, `AI_EFFORT_CHAT`, `AI_EFFORT_ANALYSIS`

## Sécurité et confidentialité (résumé)

La clé d'API reste côté serveur. Mots de passe hachés (scrypt), jetons JWT signés, validation
de toutes les entrées, isolation stricte par utilisateur, limitation de débit, consentement
explicite avant tout envoi au fournisseur d'IA, aucune conservation d'audio, durée de
conservation réglable, export JSON et suppression de l'historique ou du compte. Détails dans
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#sécurité-et-confidentialité).
