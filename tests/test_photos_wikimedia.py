"""Une ancienne configuration Google ne doit plus déclencher de recherche."""

import pytest

import app as serveur
from services import image_topics, images

# La recherche, sans les galeries préparées qui la remplacent pour Dakar, Gorée… (tests/test_galeries.py les vérifie).
pytestmark = pytest.mark.usefixtures("sans_galeries")


def test_retrait_du_client_et_du_diagnostic_google():
    assert not hasattr(images, "fetch_google_images")
    assert not hasattr(serveur, "fetch_google_images")
    assert "google_images" not in serveur.app.test_client().get("/health").get_json()


@pytest.mark.parametrize("source", ["article", "commons"])
def test_chat_et_vignettes_wikimedia(monkeypatch, source):
    monkeypatch.setattr(image_topics, "_TOPIC_IMAGE_CACHE", {})
    appels = []
    url = f"https://upload.wikimedia.org/{source}.jpg"

    def article(*args):
        appels.append("article")
        return [{"url": url}] if source == "article" else []

    def commons(*args):
        appels.append("commons")
        return [{"url": url}]

    monkeypatch.setattr(serveur, "_fetch_article_images", article)
    monkeypatch.setattr(serveur, "_fetch_commons_images", commons)
    monkeypatch.setattr(serveur, "fetch_city_image", lambda titre: None)
    photos = serveur.fetch_topic_images("Montre-moi des photos de Dakar")
    assert photos[0]["url"] == url
    assert "gallery_query" not in photos[0]
    appels.clear()
    resultat = serveur.app.test_client().get(
        f"/explorer-image?query=Dakar+test+{source}&title=Dakar&w=500"
    ).get_json()
    assert resultat["images"][0]["url"] == url
    assert appels == (["article"] if source == "article" else ["article", "commons"])
