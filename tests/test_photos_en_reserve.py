"""Wikimedia saturé : un lieu garde les dernières photos trouvées au lieu de s'afficher sans image.

Le 24 décembre 2026, Thiès et Touba n'avaient plus de photo : la copie de 6 h avait expiré pendant que la recherche
Commons répondait « cirrussearch-too-busy-error ».
"""

import pytest
from flask import Flask

from routes import explorer

LIEU = {"name": "Thiès", "image_queries": ["Thiès Sénégal"]}
ADRESSE = "/explorer-image?query=Thiès Sénégal&title=Thiès"


class FauxRedis:
    def __init__(self):
        self.store, self.durees = {}, {}

    def get(self, key):
        return self.store.get(key)

    def setex(self, key, ttl, value):
        self.store[key], self.durees[key] = value, ttl

    def ttl(self, key):
        return self.durees.get(key, -2)


@pytest.fixture
def site():
    redis, etat = FauxRedis(), {"mode": "ok"}

    def commons(requete, limit=4):
        if etat["mode"] == "panne":
            raise OSError("saturé")
        return [{"url": "https://upload.wikimedia.org/t.jpg"}] if etat["mode"] == "ok" else []

    def client():
        """Un nouveau processus : sans copie en mémoire, avec le même Redis."""
        app = Flask(__name__)
        explorer.register_explorer_routes(app, {"places": [LIEU], "regions": []}, commons,
                                          lambda url: "/image-proxy?url=t", redis_client=redis)
        return app.test_client()

    def expirer():
        """La copie courte (6 h) disparaît, la réserve reste."""
        for key in [k for k in redis.store if redis.durees[k] <= explorer.IMAGE_CACHE_TTL]:
            del redis.store[key]

    return redis, etat, client, expirer


def test_pendant_une_panne_le_lieu_garde_ses_dernieres_photos(site):
    _redis, etat, client, expirer = site
    assert client().get(ADRESSE).get_json()["images"]
    expirer()
    etat["mode"] = "panne"
    images = client().get(ADRESSE).get_json()["images"]
    assert images and images[0]["url"].endswith("t.jpg")


def test_une_vraie_absence_de_photo_n_est_pas_masquee(site):
    _redis, etat, client, expirer = site
    client().get(ADRESSE)
    expirer()
    etat["mode"] = "vide"
    assert client().get(ADRESSE).get_json()["images"] == []


def test_la_reserve_est_bornee_aux_lieux_de_la_base(site):
    redis, _etat, client, _expirer = site
    client().get("/explorer-image?query=n'importe quoi")
    client().get("/explorer-image?query=n'importe quoi&title=Inconnu")
    assert all(duree <= explorer.IMAGE_CACHE_TTL for duree in redis.durees.values())


def test_une_panne_sans_reserve_ou_sans_redis_reste_sans_photo(site):
    redis, etat, client, _expirer = site
    etat["mode"] = "panne"
    assert client().get(ADRESSE).get_json()["images"] == []
    redis.get = redis.setex = lambda *a: 1 / 0
    reponse = client().get(ADRESSE)
    assert reponse.status_code == 200 and reponse.get_json()["images"] == []


def test_une_recherche_etrangere_au_lieu_ne_remplit_pas_sa_reserve(site):
    """« query=chats&title=Thiès » ne doit pas faire passer des chats pour Thiès pendant un mois."""
    redis, etat, client, expirer = site
    for requete in ("chats", "reserve"):
        client().get(f"/explorer-image?query={requete}&title=Thiès")
    assert all(duree <= explorer.IMAGE_CACHE_TTL for duree in redis.durees.values())
    etat["mode"] = "panne"
    assert client().get(ADRESSE).get_json()["images"] == []
