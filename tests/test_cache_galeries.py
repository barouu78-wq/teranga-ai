"""Une indisponibilité de Wikimedia ne prouve pas qu'un lieu est sans photo."""

import io
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from flask import Flask

from routes import explorer
from services import images


URL = "/explorer-image?query=Dakar&title=Dakar"
PHOTO = {"url": "https://upload.wikimedia.org/Dakar.jpg"}


def client(commons, article=None, redis=None):
    site = Flask(__name__)
    explorer.register_explorer_routes(
        site, {}, commons, lambda url: "/image-proxy", fetch_article_images=article, redis_client=redis,
    )
    return site.test_client()


@pytest.mark.parametrize("panne", ["article", "commons"])
def test_nouvelle_recherche_apres_une_minute(monkeypatch, panne):
    maintenant = 0
    monkeypatch.setattr(explorer, "time", SimpleNamespace(time=lambda: maintenant))
    article = Mock(side_effect=[TimeoutError() if panne == "article" else [], [PHOTO]])
    commons = Mock(side_effect=[TimeoutError() if panne == "commons" else []])
    site = client(commons, article)

    assert site.get(URL).get_json()["images"] == []
    maintenant = 59
    assert site.get(URL).get_json()["images"] == []
    assert article.call_count == commons.call_count == 1
    maintenant = 60
    assert site.get(URL).get_json()["images"] == [PHOTO]
    assert article.call_count == 2


@pytest.mark.parametrize("article,commons,duree", [
    (TimeoutError(), [], 60),
    ([], [], 900),
    (TimeoutError(), [PHOTO.copy()], 21600),
    ([PHOTO], [], 21600),
])
def test_duree_partagee_avec_redis(article, commons, duree):
    redis = Mock()
    redis.get.return_value = None
    site = client(Mock(side_effect=[commons]), Mock(side_effect=[article]), redis)
    resultat = site.get(URL).get_json()["images"]
    assert bool(resultat) == (duree == 21600)
    assert redis.setex.call_args.args[1] == duree


@pytest.mark.parametrize("reste", [0, -2, OSError()])
def test_redis_ne_prolonge_pas_une_galerie_vide(monkeypatch, reste):
    maintenant = 0
    monkeypatch.setattr(explorer, "time", SimpleNamespace(time=lambda: maintenant))
    redis = Mock()
    redis.get.side_effect = [b"[]", None]
    redis.ttl.side_effect = [reste]
    site = client(Mock(return_value=[PHOTO.copy()]), redis=redis)
    assert site.get(URL).get_json()["images"] == []
    maintenant = 1
    assert site.get(URL).get_json()["images"][0]["url"] == PHOTO["url"]


def test_article_vide_et_autre_titre_en_panne(monkeypatch):
    monkeypatch.setattr(images, "_ARTICLE_CACHE", {})
    ouvrir = Mock(side_effect=[io.BytesIO(b'{"query": {}}'), TimeoutError()])
    with pytest.raises(OSError):
        images.fetch_article_images("Dakar", urlopen_fn=ouvrir)
    assert not images._ARTICLE_CACHE


def test_erreur_api_dans_une_reponse_http_200(monkeypatch):
    monkeypatch.setattr(images, "_COMMONS_CACHE", {})
    ouvrir = Mock(return_value=io.BytesIO(b'{"error":{"code":"maxlag"}}'))
    with pytest.raises(OSError):
        images.fetch_commons_images("Dakar", urlopen_fn=ouvrir)
    assert not images._COMMONS_CACHE


def test_autre_worker_respecte_la_duree_restante(monkeypatch):
    maintenant = 55
    monkeypatch.setattr(explorer, "time", SimpleNamespace(time=lambda: maintenant))
    redis = Mock()
    redis.get.side_effect = [b"[]", None]
    redis.ttl.return_value = 5
    site = client(Mock(return_value=[PHOTO.copy()]), redis=redis)
    assert site.get(URL).get_json()["images"] == []
    maintenant = 59
    assert site.get(URL).get_json()["images"] == []
    assert redis.get.call_count == 1
    maintenant = 60
    assert site.get(URL).get_json()["images"][0]["url"] == PHOTO["url"]
