"""« Montre-moi les photos de Dakar » : texte exact, langue, wolof, échec honnête."""

import json
import os

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")


@pytest.fixture
def photo_client(monkeypatch):
    import app as app_module
    import services.image_topics as image_topics

    image_topics._TOPIC_IMAGE_CACHE.clear()
    state = {"photos": True, "queries": []}

    def fake_commons(title, limit=4):
        state["queries"].append(title)
        if not state["photos"]:
            return []
        return [{"url": f"https://upload.wikimedia.org/{i}.jpg", "display_url": f"/og.png?{i}", "alt": title} for i in range(3)]

    monkeypatch.setattr(app_module, "fetch_article_images", lambda title, limit=4: [])
    monkeypatch.setattr(app_module, "fetch_commons_images", fake_commons)
    monkeypatch.setattr(app_module, "fetch_city_image", lambda title: None)
    client = app_module.app.test_client()
    token = client.get("/csrf", base_url="https://teranga-ai.fr").get_json()["token"]
    client.set_cookie("teranga_csrf", token, domain="teranga-ai.fr")

    def ask(message, language="fr", history=None):
        image_topics._TOPIC_IMAGE_CACHE.clear()
        response = client.post(
            "/chat",
            json={"message": message, "language": language, "history": history or []},
            headers={"X-CSRF-Token": token, "Origin": "https://teranga-ai.fr"},
            base_url="https://teranga-ai.fr",
        )
        events = [json.loads(line) for line in response.get_data(as_text=True).splitlines() if line]
        text = " ".join(event["d"] for event in events if "d" in event)
        images = next((event["img"] for event in events if "img" in event), [])
        return text, images

    yield state, ask
    image_topics._TOPIC_IMAGE_CACHE.clear()


def test_dakar_photos_name_the_subject(photo_client):
    state, ask = photo_client
    text, images = ask("montre moi les photos de Dakar")
    assert text == "Voici quelques photos pour « Dakar »."
    assert len(images) == 3
    assert state["queries"] == ["Dakar"]


def test_english_request_gets_english_text(photo_client):
    _, ask = photo_client
    text, _ = ask("show me photos of Dakar", language="en")
    assert text.startswith("Here are some photos for “Dakar”")


def test_wolof_nataal_is_a_photo_request(photo_client):
    _, ask = photo_client
    text, images = ask("nataal yu Dakar", language="wo")
    assert images and "Dakar" in text


def test_no_photo_found_is_said_honestly(photo_client):
    state, ask = photo_client
    state["photos"] = False
    text, images = ask("montre moi les photos de Dakar")
    assert images == []
    assert text.startswith("Je n'ai pas trouvé de photo fiable")
    assert "Voici" not in text


def test_city_request_is_not_captured_by_a_landmark_short_name():
    from app import knowledge_image_titles

    titles = knowledge_image_titles("montre moi les photos de Dakar")
    assert titles[0] == "Dakar"
    assert not any("Corniche" in title for title in titles)


SALY = [
    {"role": "user", "content": "montre moi des photos de Saly"},
    {"role": "assistant", "content": "Voici quelques photos pour « Saly ». Souhaitez-vous voir encore plus de photos de Saly ou d'une autre plage ?"},
]


def test_yes_after_photo_offer_keeps_the_subject(photo_client):
    state, ask = photo_client
    text, images = ask("Oui", history=SALY + [{"role": "user", "content": "Oui"}])
    assert images
    assert text == "Voici quelques photos pour « Saly »."
    assert state["queries"] and all("Saly" in query for query in state["queries"])


def test_question_after_photos_is_not_a_photo_request():
    from services.chat_payload_service import photo_request

    assert photo_request("Parle moi des personnages de sénégalais", SALY) == (False, "")
    assert photo_request("Oui", [{"role": "assistant", "content": "Voici quelques photos."}]) == (False, "")
    assert photo_request("Oui", [{"role": "assistant", "content": "Tu veux un itinéraire ?"}]) == (False, "")
    assert photo_request("oui merci", SALY) == (True, "montre moi des photos de Saly")


def test_yes_after_offer_in_a_normal_answer_uses_the_question():
    from services.chat_payload_service import photo_request

    history = [
        {"role": "user", "content": "Parle-moi de Saly"},
        {"role": "assistant", "content": "Saly est une station balnéaire… Veux-tu voir des photos de Saly ?"},
    ]
    assert photo_request("oui", history) == (True, "photos : Parle-moi de Saly")


def test_yes_after_offer_in_a_normal_answer_shows_the_place(photo_client):
    state, ask = photo_client
    history = [
        {"role": "user", "content": "Parle-moi de Saly"},
        {"role": "assistant", "content": "Saly est une station balnéaire. Veux-tu voir des photos de Saly ?"},
    ]
    text, images = ask("oui", history=history)
    assert images and text == "Voici quelques photos pour « Saly »."


def test_nataal_en_wolof_avec_et_sans_resultat(photo_client):
    state, ask = photo_client
    texte, images = ask("Nataal yu Ndakaaru", language="wo")
    assert images and "Dakar" in texte and "nataal" in texte.lower()
    state["photos"] = False
    texte, images = ask("Nataal yu Tuubaa", language="wo")
    assert not images and "nataal" in texte.lower()


def test_la_legende_nomme_les_deux_lieux_affiches(photo_client, monkeypatch):
    import app

    _, ask = photo_client
    monkeypatch.setattr(app, "fetch_article_images", lambda title, limit: [
        {"url": f"https://upload.wikimedia.org/{title}/{i}.jpg"} for i in range(limit)
    ])
    texte, images = ask("Photos de Dakar et Saly")
    assert len(images) == 8
    assert "Dakar" in texte and "Saly" in texte
