"""Après la fermeture de Custom Search, les images de l'Explorer restent disponibles."""

from datetime import datetime, timezone

import pytest
from flask import Flask

import app as app_module
from routes.explorer import register_explorer_routes


@pytest.mark.parametrize("source", ["article", "commons"])
def test_transition_des_photos_sans_redemarrage(monkeypatch, source):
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
