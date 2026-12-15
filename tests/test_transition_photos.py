"""Priorité à Google Images si le projet est autorisé, puis relais par Wikipédia et Commons."""

from datetime import datetime, timezone

import pytest
from flask import Flask

import app as app_module
from routes.explorer import register_explorer_routes


@pytest.mark.parametrize("source", ["article", "commons"])
def test_transition_des_photos_sans_redemarrage(monkeypatch, source):
    monkeypatch.setattr(app_module, "LEGACY_GOOGLE_IMAGES", True)
    bascule = datetime(2027, 1, 1, tzinfo=timezone.utc).timestamp()
    monkeypatch.setattr(app_module, "GOOGLE_API_KEY", "cle-de-test")
    monkeypatch.setattr(app_module, "GOOGLE_CSE_ID", "cx-test")
    monkeypatch.setattr(app_module, "redis_client", None)
    monkeypatch.setattr(app_module, "_google_paused_until", 0.0)
    monkeypatch.setattr(app_module.time, "time", lambda: bascule - 1)
    appels = []

    def google(*args):
        appels.append("google")
        return []

    def article(titre, limit):
        appels.append("article")
        return [{"url": "https://upload.wikimedia.org/article.jpg"}] if source == "article" else []

    def commons(titre, limit):
        appels.append("commons")
        return [{"url": "https://upload.wikimedia.org/commons.jpg"}]

    monkeypatch.setattr(app_module, "_fetch_google_images", google)
    app_module.fetch_google_images("Dakar")
    assert appels == ["google"]
    appels.clear()

    monkeypatch.setattr(app_module.time, "time", lambda: bascule)
    site = Flask(__name__)
    register_explorer_routes(site, {}, app_module.fetch_google_images, commons, lambda url: "/image-proxy",
                             fetch_article_images=article)
    reponse = site.test_client().get("/explorer-image?query=Dakar&title=Dakar")
    assert reponse.status_code == 200
    assert reponse.get_json()["images"][0]["url"].endswith(f"/{source}.jpg")
    assert appels == (["article"] if source == "article" else ["article", "commons"])
    etat = app_module.app.test_client().get("/health").get_json()
    assert etat["status"] == "ok" and etat["google_images"] == "retired"


def test_chat_et_vignettes_sans_google_si_desactive(monkeypatch):
    monkeypatch.setattr(app_module, "LEGACY_GOOGLE_IMAGES", False)
    from services import image_topics

    monkeypatch.setattr(image_topics, "_TOPIC_IMAGE_CACHE", {})
    monkeypatch.setattr(app_module, "GOOGLE_API_KEY", "cle-de-test")
    monkeypatch.setattr(app_module, "GOOGLE_CSE_ID", "cx-test")
    monkeypatch.setattr(app_module, "_google_paused_until", 0.0)
    monkeypatch.setattr(app_module, "redis_client", None)
    appels = []

    def google(*args):
        appels.append("google")
        return []

    def article(*args):
        appels.append("article")
        return [{"url": "https://upload.wikimedia.org/Dakar.jpg", "alt": "Dakar"}]

    monkeypatch.setattr(app_module, "_fetch_google_images", google)
    monkeypatch.setattr(app_module, "_fetch_article_images", article)
    monkeypatch.setattr(app_module, "_fetch_commons_images", lambda *args: [])
    monkeypatch.setattr(app_module, "fetch_city_image", lambda titre: None)

    photos = app_module.fetch_topic_images("Montre-moi des photos de Dakar")
    assert photos and photos[0]["url"].endswith("/Dakar.jpg")
    assert photos[0]["gallery_query"] == "Dakar"
    client = app_module.app.test_client()
    vignette = client.get("/explorer-image?query=Dakar+test+transition&title=Dakar&w=500")
    assert vignette.get_json()["images"][0]["url"].endswith("/Dakar.jpg")
    assert "google" not in appels
    assert client.get("/health").get_json()["google_images"] == "disabled"


def test_google_prioritaire_si_configure_sauf_desactivation(monkeypatch):
    monkeypatch.delenv("TERANGA_LEGACY_GOOGLE_IMAGES", raising=False)
    monkeypatch.setenv("GOOGLE_API_KEY", "cle-de-test")
    monkeypatch.setenv("GOOGLE_CSE_ID", "cx-test")
    assert app_module.google_images_enabled()
    monkeypatch.setenv("TERANGA_LEGACY_GOOGLE_IMAGES", "false")
    assert not app_module.google_images_enabled()
    monkeypatch.delenv("TERANGA_LEGACY_GOOGLE_IMAGES")
    monkeypatch.setenv("GOOGLE_CSE_ID", " ")
    assert not app_module.google_images_enabled()
