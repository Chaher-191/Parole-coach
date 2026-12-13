"""Parcours principaux : démarrer une séance, envoyer un message, terminer,
consulter l'analyse, enregistrer du vocabulaire, retrouver une séance."""

from __future__ import annotations

from .conftest import register


def test_full_session_flow(client, fake_ai):
    h = register(client)

    # Démarrer une séance : le coach ouvre la conversation.
    r = client.post("/api/sessions", json={"topic_id": "apprendre-toute-sa-vie"}, headers=h)
    assert r.status_code == 201, r.text
    session = r.json()
    assert session["status"] == "active"
    assert [m["role"] for m in session["messages"]] == ["assistant"]
    sid = session["id"]

    # Envoyer des messages : le contexte complet est transmis au fournisseur.
    for text in ["Si tu n'apprends pas, tu vas ralentir.", "Il y a plein de trucs qui changent."]:
        r = client.post(f"/api/sessions/{sid}/messages", json={"content": text, "input_mode": "dictee"}, headers=h)
        assert r.status_code == 200, r.text
        assert r.json()["coach_message"]["source"] == "ai"
    last_turns = fake_ai.calls[-1]
    assert last_turns[0].role == "user"  # message d'ouverture technique
    assert [t.role for t in last_turns[1:]] == ["assistant", "user", "assistant", "user"]
    assert last_turns[-1].content == "Il y a plein de trucs qui changent."

    # Terminer : analyse enregistrée.
    r = client.post(f"/api/sessions/{sid}/end", headers=h)
    assert r.status_code == 200, r.text
    detail = r.json()
    assert detail["status"] == "ended"
    assert detail["analysis_status"] == "complete"
    assert len(detail["improvements"]) == 3  # trois axes prioritaires maximum

    excerpts = [o["excerpt"] for o in detail["observations"]]
    assert "Si tu n'apprends pas, tu vas ralentir." in excerpts
    assert all("jamais écrite" not in e for e in excerpts), "extrait inventé non rejeté"
    assert "écartée" in (detail["analysis_note"] or "")
    # Les détecteurs locaux complètent l'analyse (mot vague « plein de »)
    assert any(o["source"] == "heuristic" and o["type"] == "formulation_vague" for o in detail["observations"])
    # Vocabulaire découvert ajouté au carnet
    assert [v["alternative"] for v in detail["vocabulary"]] == ["prendre du retard sur"]
    assert detail["text_stats"]["dictated_messages"] == 2

    # Plus de message possible après la fin.
    r = client.post(f"/api/sessions/{sid}/messages", json={"content": "encore"}, headers=h)
    assert r.status_code == 409

    # Retrouver la séance dans l'historique.
    r = client.get("/api/sessions?q=apprendre", headers=h)
    assert [s["id"] for s in r.json()] == [sid]
    assert client.get(f"/api/sessions/{sid}", headers=h).json()["summary"].startswith("Position claire")

    # Progression : scores bornés, null ignoré.
    prog = client.get("/api/progress", headers=h).json()
    scores = {c: [p["score"] for p in pts] for c, pts in prog["series"].items()}
    assert scores == {"clarte": [3.0], "structure": [5.0]}

    # Reformulations retrouvables.
    refs = client.get("/api/observations?with_reformulation=true", headers=h).json()
    assert refs and refs[0]["reformulation"].startswith("Si nous cessons")


def test_vocabulary_crud_and_review(client):
    h = register(client, consent=False)
    r = client.post("/api/vocabulary", json={"term": "dire", "alternative": "souligner", "definition": "Mettre en évidence.", "example": "Je souligne ce point."}, headers=h)
    assert r.status_code == 201
    entry = r.json()
    assert entry["status"] == "a_decouvrir"

    r = client.post(f"/api/vocabulary/{entry['id']}/review", json={"result": "correct"}, headers=h)
    assert r.json()["status"] == "a_pratiquer" and r.json()["review_count"] == 1
    r = client.post(f"/api/vocabulary/{entry['id']}/review", json={"result": "facile"}, headers=h)
    assert r.json()["status"] == "maitrise"
    r = client.post(f"/api/vocabulary/{entry['id']}/review", json={"result": "a_revoir"}, headers=h)
    assert r.json()["status"] == "en_cours"

    r = client.patch(f"/api/vocabulary/{entry['id']}", json={"example": "Nouvel exemple."}, headers=h)
    assert r.json()["example"] == "Nouvel exemple."
    assert len(client.get("/api/vocabulary?q=soulign", headers=h).json()) == 1
    assert client.get("/api/vocabulary?q=absent", headers=h).json() == []
    assert client.delete(f"/api/vocabulary/{entry['id']}", headers=h).status_code == 204
    assert client.get("/api/vocabulary", headers=h).json() == []


def test_data_isolation_between_users(client, fake_ai):
    alice = register(client, "alice@example.com")
    bob = register(client, "bob@example.com")
    sid = client.post("/api/sessions", json={"custom_topic": "Mon sujet"}, headers=alice).json()["id"]
    vid = client.post("/api/vocabulary", json={"term": "x"}, headers=alice).json()["id"]

    assert client.get(f"/api/sessions/{sid}", headers=bob).status_code == 404
    assert client.post(f"/api/sessions/{sid}/messages", json={"content": "intrus"}, headers=bob).status_code == 404
    assert client.delete(f"/api/vocabulary/{vid}", headers=bob).status_code == 404
    assert client.get("/api/sessions", headers=bob).json() == []
    assert client.get("/api/sessions").status_code == 401


def test_no_api_key_gives_explicit_error(client):
    h = register(client)
    r = client.post("/api/sessions", json={"topic_id": "teletravail"}, headers=h)
    assert r.status_code == 503
    assert r.json()["detail"]["code"] == "ai_unavailable"
    assert "clé" in r.json()["detail"]["message"]
    assert client.get("/api/sessions", headers=h).json() == []  # rien de créé
    assert client.get("/api/status").json()["ai"]["configured"] is False


def test_consent_required_before_sending_data(client, fake_ai):
    h = register(client, consent=False)
    r = client.post("/api/sessions", json={"topic_id": "teletravail"}, headers=h)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "consent_required"
    assert fake_ai.calls == []


def test_provider_failure_keeps_state_consistent(client, fake_ai):
    h = register(client)
    sid = client.post("/api/sessions", json={"topic_id": "teletravail"}, headers=h).json()["id"]
    fake_ai.fail = True
    r = client.post(f"/api/sessions/{sid}/messages", json={"content": "Bonjour"}, headers=h)
    assert r.status_code == 502 and r.json()["detail"]["code"] == "ai_error"
    # Le message utilisateur n'est pas enregistré sans réponse : l'historique reste cohérent.
    assert len(client.get(f"/api/sessions/{sid}", headers=h).json()["messages"]) == 1


def test_demo_mode_is_separate_and_labelled(client):
    r = client.post("/api/auth/demo")
    assert r.status_code == 201
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    me = client.get("/api/me", headers=h).json()
    assert me["is_demo"] is True

    sessions = client.get("/api/sessions", headers=h).json()
    assert len(sessions) == 3 and all(s["is_demo"] for s in sessions)
    dash = client.get("/api/dashboard", headers=h).json()
    assert dash["is_demo"] and dash["session_count"] == 3

    # Sans clé : réponses pré-écrites, explicitement marquées « demo ».
    s = client.post("/api/sessions", json={"topic_id": "soiree"}, headers=h).json()
    assert s["messages"][0]["source"] == "demo"
    ex = client.post(f"/api/sessions/{s['id']}/messages", json={"content": "Je dirais bonjour avec un truc sympa."}, headers=h).json()
    assert ex["coach_message"]["source"] == "demo"
    end = client.post(f"/api/sessions/{s['id']}/end", headers=h).json()
    assert end["analysis_status"] == "heuristic_only"
    assert "non réalisée" in end["analysis_note"]

    # Les comptes réels ne voient pas les données de démonstration.
    real = register(client)
    assert client.get("/api/sessions", headers=real).json() == []


def test_exercises_generation_and_evaluation(client, fake_ai):
    h = register(client)
    sid = client.post("/api/sessions", json={"topic_id": "apprendre-toute-sa-vie"}, headers=h).json()["id"]
    client.post(f"/api/sessions/{sid}/messages", json={"content": "Si tu n'apprends pas, tu vas ralentir."}, headers=h)
    client.post(f"/api/sessions/{sid}/end", headers=h)

    exs = client.post("/api/exercises/generate?count=4", headers=h).json()
    assert len(exs) == 4
    types = [e["type"] for e in exs]
    assert "reformuler" in types and "reutiliser_mot" in types  # adaptés aux observations réelles
    rephrase = next(e for e in exs if e["type"] == "reformuler")
    assert "tu vas ralentir" in rephrase["prompt"]

    r = client.post(f"/api/exercises/{rephrase['id']}/answer", json={"answer": "Si nous cessons d'apprendre, nous prendrons du retard."}, headers=h)
    assert r.status_code == 200
    assert r.json()["status"] == "termine" and r.json()["feedback"]["score"] == 4

    other = next(e for e in exs if e["status"] == "a_faire" and e["id"] != rephrase["id"])
    r = client.post(f"/api/exercises/{other['id']}/self-assess", json={"answer": "Ma réponse", "self_rating": 3, "mode": "self"}, headers=h)
    assert r.json()["feedback_source"] == "user"
    # L'auto-évaluation n'est pas comptée comme une estimation du coach.
    series = client.get("/api/progress", headers=h).json()["series"]
    assert sum(len(v) for v in series.values()) == 3  # 2 de séance + 1 d'exercice évalué par IA


def test_export_and_delete_history(client, fake_ai):
    h = register(client)
    sid = client.post("/api/sessions", json={"topic_id": "teletravail"}, headers=h).json()["id"]
    client.post(f"/api/sessions/{sid}/messages", json={"content": "Si tu n'apprends pas, tu vas ralentir."}, headers=h)
    client.post(f"/api/sessions/{sid}/end", headers=h)

    export = client.get("/api/account/export", headers=h).json()
    assert "password_hash" not in export["profile"]
    assert export["sessions"][0]["messages"]

    assert client.delete("/api/sessions", headers=h).json() == {"deleted_sessions": 1}
    assert client.get("/api/sessions", headers=h).json() == []
    assert client.get("/api/observations", headers=h).json() == []
    assert client.get("/api/progress", headers=h).json()["series"] == {}
    # Le carnet de vocabulaire est conservé, détaché de la séance.
    vocab = client.get("/api/vocabulary", headers=h).json()
    assert vocab and vocab[0]["session_id"] is None

    assert client.delete("/api/account", headers=h).status_code == 204
    assert client.get("/api/me", headers=h).status_code == 401


def test_auth_validation(client):
    r = client.post("/api/auth/register", json={"email": "pas-un-email", "password": "court", "display_name": ""})
    assert r.status_code == 422
    register(client, "carol@example.com", consent=False)
    assert client.post("/api/auth/login", json={"email": "carol@example.com", "password": "mauvais"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "CAROL@example.com", "password": "motdepasse-solide"}).status_code == 200
    assert client.get("/api/me", headers={"Authorization": "Bearer faux.jeton"}).status_code == 401


def test_open_session_coach_asks_for_topic(client, fake_ai):
    """Sans sujet choisi, le coach demande le sujet et propose trois thèmes, toujours les mêmes."""
    h = register(client)
    r = client.post("/api/sessions", json={}, headers=h)
    assert r.status_code == 201, r.text
    session = r.json()
    assert session["topic_title"] == "Sujet choisi avec le coach"

    opening = fake_ai.calls[-1][0].content
    assert "sans sujet imposé" in opening
    suggestions = [line for line in opening.splitlines() if line.startswith("- ")]
    assert len(suggestions) == 3

    client.post(f"/api/sessions/{session['id']}/messages", json={"content": "Je n'ai pas d'idée."}, headers=h)
    assert fake_ai.calls[-1][0].content == opening  # mêmes propositions à chaque échange

    # Un sujet personnalisé garde l'ouverture classique.
    r = client.post("/api/sessions", json={"custom_topic": "Mon métier"}, headers=h)
    assert r.json()["topic_title"] == "Mon métier"
    assert "Sujet choisi : « Mon métier »" in fake_ai.calls[-1][0].content


def test_open_session_in_demo_mode_lists_topics(client):
    r = client.post("/api/auth/demo")
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    session = client.post("/api/sessions", json={}, headers=h).json()
    opening = session["messages"][0]["content"]
    assert "Avez-vous un sujet en tête" in opening
    assert opening.count("« ") == 3
