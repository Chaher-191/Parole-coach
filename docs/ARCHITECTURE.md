# Architecture

## Vue d'ensemble

```
Navigateur (React)                       Serveur (FastAPI)                         Externe
┌──────────────────────┐   /api + JWT   ┌──────────────────────────────────┐
│ Pages / composants   │ ─────────────► │ api/      routes, validation     │
│ speech/ dictée (texte)│               │ services/ logique métier         │
│ api/ client HTTP     │ ◄───────────── │ analysis/ heuristiques + IA      │──► Fournisseur d'IA
└──────────────────────┘                │ coach/    personnalité, prompts  │    (clé côté serveur)
                                        │ ai/       abstraction fournisseur│
                                        │ models.py SQLAlchemy ──────────► │──► PostgreSQL
                                        └──────────────────────────────────┘
```

Le navigateur ne connaît jamais la clé d'API : il n'envoie que le jeton de session de
l'utilisateur au backend, qui seul appelle le fournisseur.

## Séparation des responsabilités

| Couche | Emplacement | Rôle |
|---|---|---|
| Interface | `frontend/src/pages`, `components` | Écrans, états de chargement/erreur/vide, accessibilité |
| Saisie vocale | `frontend/src/speech` | Interface `SpeechInput`, implémentation Web Speech |
| Routes | `backend/app/api` | Authentification, validation, propriété des ressources |
| Logique métier | `backend/app/services` | Séances, exercices, vocabulaire, progression, confidentialité |
| Services d'IA | `backend/app/ai` | `AIProvider` (chat + sortie structurée), fabrique |
| Moteur pédagogique | `backend/app/analysis` | Détecteurs locaux, analyse IA, garde-fous |
| Comportement du coach | `backend/app/coach` | Profil, prompts par langue, sujets |
| Persistance | `backend/app/models.py`, `alembic/` | Modèles et migrations |
| Configuration | `backend/app/config.py`, `.env` | Variables d'environnement |

## Modèle de données

- `users` : profil, niveau, objectif, style de correction, consentement IA, durée de conservation, drapeau démo
- `coach_sessions` : sujet et catégorie, statut, temps actif, synthèse, points forts, axes, exercices recommandés, statut d'analyse
- `messages` : rôle, contenu, mode de saisie (clavier/dictée), source (utilisateur, IA, démo)
- `observations` : extrait original, type, explication, reformulation, vocabulaire associé, exercice, source, priorité, favori, date
- `vocabulary_entries` : terme, alternative, définition, exemple, séance d'origine, état, révisions, prochaine révision
- `exercises` : type, consigne, justification, réponse, retour, source du retour, auto-évaluation
- `skill_assessments` : critère, score 1–5, justification, **contexte** (catégorie de sujet ou type d'exercice), source

## Fournisseur d'IA

`AIProvider` expose deux méthodes : `chat(system, turns)` et `structured(system, prompt, schema)`.
La fabrique (`ai/factory.py`) choisit :

1. `AnthropicProvider` si `AI_PROVIDER=anthropic` et une clé sont configurés ;
2. sinon `DemoScriptProvider` (réponses pré-écrites, marquées) pour les comptes de démo ;
3. sinon `UnavailableProvider`, qui renvoie une erreur 503 explicite.

Pour ajouter un fournisseur : implémenter les deux méthodes et l'enregistrer dans
`build_real_provider`. Les tests remplacent le fournisseur par injection de dépendance.

`AnthropicProvider` utilise le SDK officiel : `claude-opus-5-5` par défaut, niveau d'effort
réglable séparément pour la conversation et l'analyse, repli côté serveur en cas de refus
(`fallbacks: "default"`, désactivable par `AI_REFUSAL_FALLBACK=false`), sortie structurée
validée par Pydantic pour l'analyse et l'évaluation des exercices.

## Conversation

L'historique complet est renvoyé au modèle à chaque tour (contexte maintenu). Un message
technique d'ouverture, non stocké et non affiché, demande au coach d'ouvrir la séance. Si
l'appel échoue, la transaction est annulée : le message de l'utilisateur n'est pas enregistré
sans réponse, et l'interface le remet dans le champ pour réessayer.

La méthode de correction hybride est portée par le prompt système : fluidité pendant
l'échange, précisions ponctuelles selon le style choisi (discret, équilibré, exigeant), bilan
détaillé en fin de séance.

## Moteur d'analyse

À la fin d'une séance :

1. **Détecteurs locaux** (`analysis/heuristics.py`), toujours exécutés et déterministes :
   mots pleins répétés dans plusieurs messages (hors mots du sujet), mots de remplissage très
   fréquents, expressions vagues, phrases de plus de 40 mots (seulement pour les messages tapés :
   la ponctuation d'une dictée n'est pas fiable). Ils citent l'extrait, sans proposer de
   reformulation.
2. **Analyse IA** structurée : synthèse, points forts, trois axes, observations avec
   reformulation et vocabulaire, scores par critère (ou `null` si non évaluable), exercice court.
3. **Garde-fous** : toute observation dont l'extrait ne figure pas dans les messages de
   l'utilisateur est rejetée (et le nombre de rejets est signalé) ; scores bornés à 1–5 ;
   au plus trois axes ; doublons heuristiques/IA fusionnés.
4. **Persistance** : observations, mots ajoutés au carnet (« À découvrir »), estimations.

## Progression

Chaque estimation porte un contexte. Les comparaisons ne se font qu'à contexte égal (même
catégorie de sujet, ou même type d'exercice) et seulement à partir de 4 points (moyenne de la
première moitié comparée à la seconde). Les auto-évaluations sont enregistrées mais jamais
comptées comme des estimations du coach. Le temps d'entraînement est un **temps actif**
estimé : somme des intervalles entre messages, chaque intervalle étant plafonné à 5 minutes.

## Voix : ce qui existe et ce qui est préparé

- **Aujourd'hui** : dictée via l'API Web Speech du navigateur. Le texte transcrit s'affiche
  dans le champ et l'utilisateur le relit avant l'envoi. Les messages dictés sont marqués : le
  coach et l'analyse savent que la ponctuation peut être approximative. Aucune mesure de
  prononciation, de débit ou d'hésitation n'est faite ni revendiquée.
- **Préparé** : l'interface `SpeechInput` (frontend) isole le moteur de reconnaissance, et
  `InputMode` (backend) distingue les modes de saisie. Une conversation vocale bidirectionnelle
  pourra ajouter une implémentation `SpeechInput` connectée à un point d'entrée WebSocket et une
  synthèse vocale de la réponse, sans changer le modèle de séance.

## Sécurité et confidentialité

- **Secrets** : uniquement par variables d'environnement ; `.env` ignoré par git ; en
  production, démarrage refusé si `SECRET_KEY` fait moins de 32 caractères.
- **Authentification** : mots de passe hachés avec scrypt (sel aléatoire), jetons JWT HS256
  avec expiration ; e-mails normalisés en minuscules.
- **Isolation** : chaque requête filtre sur l'utilisateur authentifié ; une ressource d'un autre
  utilisateur renvoie 404 (pas de fuite d'existence). Testé.
- **Validation** : Pydantic sur toutes les entrées (longueurs maximales, énumérations, bornes).
- **Protection** : limitation de débit sur l'authentification et les appels IA, CORS restreint,
  en-têtes de sécurité, CSP stricte côté nginx, permissions navigateur limitées au micro.
- **Consentement** : aucun envoi au fournisseur d'IA avant l'accord explicite de
  l'utilisateur, qui voit la liste des données transmises et peut retirer son accord.
- **Audio** : jamais reçu ni stocké par l'application. Avertissement affiché : selon le
  navigateur, la reconnaissance vocale peut être traitée par l'éditeur du navigateur.
- **Conservation** : durée configurable par utilisateur (purge au démarrage du serveur) ;
  comptes de démo supprimés après `DEMO_ACCOUNT_TTL_HOURS`.
- **Droits** : export JSON complet (sans le hachage du mot de passe), suppression d'une séance,
  de tout l'historique ou du compte.
- **Choix assumé** : le jeton est conservé dans `localStorage` (simplicité, pas de CSRF). En
  contrepartie, la CSP limite le risque XSS. Un cookie `HttpOnly` + protection CSRF est une
  évolution possible.
