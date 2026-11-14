# Fonctionnalités, vérifications et limites

## Fonctionnalités opérationnelles (implémentées et vérifiées)

Vérifiées par les tests automatisés (`pytest`, `vitest`) et par le parcours de bout en bout
dans Chromium (`e2e/smoke.cjs`), exécuté contre le serveur de développement et contre la pile
Docker Compose (PostgreSQL + API + nginx).

| Fonctionnalité | Vérification |
|---|---|
| Inscription, connexion, déconnexion, validation des champs | pytest, E2E |
| Mode démonstration isolé, données fictives signalées | pytest, E2E |
| Tableau de bord : objectif, séances, temps actif, compétences, vocabulaire à réviser, dernières observations, graphique d'activité (données réelles, état vide sinon) | E2E |
| Choix d'un sujet (10 sujets) ou sujet libre, démarrage de séance | pytest, E2E |
| Conversation : historique, envoi, indicateur d'état, contexte complet transmis | pytest, E2E |
| Fin de séance avec analyse (heuristiques + IA), bilan : synthèse, points forts, 3 axes, exercice court | pytest (fournisseur simulé), E2E (heuristiques) |
| Rejet des observations IA dont l'extrait n'est pas dans les messages | pytest |
| Reformulations comparées (original → reformulation → explication), favoris, page dédiée | pytest, E2E |
| Carnet de vocabulaire : ajout, modification, suppression, recherche, filtre par état, 4 états | pytest, E2E |
| Révision des mots (À revoir / Je l'avais / Facile) avec date indicative de prochaine révision | pytest, E2E |
| Exercices générés à partir des observations, du vocabulaire et du critère le plus faible | pytest, E2E |
| Évaluation IA d'un exercice, ou auto-évaluation (non comptée dans la progression) | pytest |
| Historique : liste, recherche, détail, transcription, suppression d'une séance ou de tout | pytest, E2E |
| Progression : critères explicites, courbes par critère, filtre par contexte, comparaison à contexte égal | pytest, E2E |
| Paramètres : profil, objectif, niveau, style de correction, thème clair/sombre/système | API testée (pytest) ; écran compilé mais non parcouru par l'E2E (thème sombre vérifié via le réglage système) |
| Confidentialité : consentement IA, conservation, export JSON, suppression du compte | pytest |
| Dictée vocale (navigateurs compatibles), transcription relue avant envoi | vitest (logique), *voir limites* |
| Message explicite sans clé d'API | pytest, E2E |
| Interface responsive (aucun défilement horizontal à 390 px), thème sombre | E2E |
| Migrations Alembic (montée, vérification, descente) sur PostgreSQL 16 | exécuté |

## Ce qui n'a pas pu être vérifié dans cet environnement

- **Appels réels au fournisseur d'IA** : aucune clé d'API n'était disponible. Le code du
  fournisseur Anthropic a été exécuté contre un serveur local simulé : les requêtes sont bien
  formées côté SDK (modèle, effort, repli en cas de refus, schéma JSON de l'analyse) et les
  réponses sont correctement lues. En revanche, la qualité réelle des réponses du coach et des
  analyses, et l'acceptation du schéma par l'API réelle, restent à vérifier avec une clé.
- **Dictée vocale réelle** : le navigateur automatisé n'a pas de micro. La logique de
  transcription est testée avec un moteur simulé ; le comportement avec un vrai micro reste à
  vérifier manuellement (Chrome, Edge et Safari prennent en charge l'API ; Firefox non).
- **Construction Docker** : les images ont été construites et la pile lancée avec succès, mais
  ce bac à sable impose un certificat de proxy ; la construction a donc été faite avec une copie
  temporaire des Dockerfile qui faisait confiance à ce certificat. Les Dockerfile livrés sont
  les versions standard, sans cette adaptation.

## Limites connues

- Les estimations par critère sont produites par un modèle de langage à partir du texte : ce
  sont des repères pédagogiques, pas des mesures. Elles peuvent varier d'une séance à l'autre.
- L'application ne mesure ni la prononciation, ni l'articulation, ni le débit, ni les
  hésitations réelles : elle ne dispose que du texte.
- Les détecteurs locaux sont volontairement simples (pas de lemmatisation : « change » et
  « changent » sont des mots distincts).
- Limitation de débit en mémoire : adaptée à une seule instance du backend.
- La purge de conservation s'exécute au démarrage du serveur, pas en tâche planifiée.
- Les réponses du coach ne sont pas diffusées en continu (affichage à la fin de la génération).
- Interface et coach en français uniquement (architecture prête pour d'autres langues).

## Intégrations futures préparées

| Évolution | Point d'ancrage existant |
|---|---|
| Conversation vocale temps réel | `frontend/src/speech/dictation.ts` (`SpeechInput`), `InputMode` côté backend |
| Révisions espacées et notifications | `next_review_at`, `review_count`, `services/vocabulary.py` |
| Modes conversation professionnelle, débat, entretien | catégories de sujets, prompt par séance dans `coach/persona.py` |
| Plusieurs langues | `coach/locales/<langue>.py`, champ `users.language` |
| Personnalisation avancée du coach | `CoachProfile` dans `coach/persona.py` |
| Autres fournisseurs / agent GPT personnalisé à comparer | `AIProvider` et `ai/factory.py` |
| Export PDF des bilans | `services/privacy.py` (export structuré déjà disponible) |
| Synchronisation Notion | export JSON comme format pivot ; à implémenter dans un service dédié |
| Application mobile PWA | `manifest.webmanifest` présent ; service worker à ajouter |
| Réponses en flux continu | `AIProvider.chat` à compléter d'une variante en streaming |
