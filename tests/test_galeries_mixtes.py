"""Galeries de plusieurs destinations, noms wolof et coût des pages suivantes."""

from collections import Counter
import os

import pytest

from services import image_topics

os.environ.setdefault("OPENAI_API_KEY", "test-key")


@pytest.fixture
def galerie(monkeypatch):
    import app

    monkeypatch.setattr(image_topics, "_TOPIC_IMAGE_CACHE", {})
    appels = []
    sources = {"article": 8, "commons": 0}

    def fournisseur(source):
        def chercher(titre, limit=1):
            appels.append((source, titre))
            return [{"url": f"https://upload.wikimedia.org/{source}/{titre}/{i}.jpg"}
                    for i in range(min(limit, sources.get(source, 0)))]
        return chercher

    monkeypatch.setattr(app, "fetch_article_images", fournisseur("article"))
    monkeypatch.setattr(app, "fetch_commons_images", fournisseur("commons"))
    monkeypatch.setattr(app, "fetch_city_image", fournisseur("ville"))
    return app.fetch_topic_images, appels, sources


@pytest.mark.parametrize("demande, premier, second", [
    ("Photos de Dakar et de Saly", "Dakar", "Saly"),
    ("Photos de Saly et Dakar", "Saly", "Dakar"),
    ("Photos of Dakar and Mbour", "Dakar", "Mbour"),
    ("Photos de Dakar, Gorée", "Dakar", "Île de Gorée"),
    ("Nataal yu Ndakaaru ak Tuubaa", "Dakar", "Touba"),
    ("Photos de Mbour et de Saly", "Mbour", "Saly"),
])
def test_deux_destinations_partagent_la_galerie(galerie, demande, premier, second):
    chercher, appels, _ = galerie
    images = chercher(demande)
    assert [photo["search_query"].split(" Sénégal")[0] for photo in images] == [premier, second] * 4
    assert len(appels) == 2


def test_commons_complete_la_destination_absente(galerie, monkeypatch):
    import app

    chercher, _, sources = galerie
    sources["commons"] = 4
    article = app.fetch_article_images
    monkeypatch.setattr(app, "fetch_article_images",
                        lambda titre, limit: article(titre, limit) if titre == "Dakar" else [])
    images = chercher("Photos de Dakar et Saly")
    assert len(images) == 8
    assert sum("Saly" in photo["search_query"] for photo in images) == 4


@pytest.mark.parametrize("alias, ville", [
    ("Ndakaaru", "Dakar"), ("Dakaar", "Dakar"), ("Ndar", "Saint-Louis"),
    ("Tuubaa", "Touba"), ("Tubaa", "Touba"),
])
def test_nom_wolof_et_nom_francais_partagent_la_galerie(galerie, alias, ville):
    chercher, _, _ = galerie
    assert chercher("Nataal yu " + alias) == chercher("Photos de " + ville)


def test_quatrieme_page_vide_une_seule_recherche_par_source(galerie):
    chercher, appels, sources = galerie
    sources["article"] = 0
    assert not chercher("Photos de Dakar", page=3)
    assert Counter(appels) == Counter({(source, "Dakar"): 1 for source in ("article", "commons", "ville")})


def test_suite_sans_cache_ne_repete_pas_les_images(galerie):
    chercher, appels, sources = galerie
    sources["article"] = 32
    pages = []
    for page in range(4):
        image_topics._TOPIC_IMAGE_CACHE.clear()
        images = chercher("Photos de Dakar", page=page)
        pages.extend(photo["url"] for photo in images)
    assert len(set(pages)) == len(pages) == 32
    assert len(appels) == 4


def test_un_nom_compose_garde_sa_requete_precise(galerie):
    chercher, _, _ = galerie
    images = chercher("Photos de Dakar et du Parc forestier et zoologique de Hann")
    assert [photo["search_query"] for photo in images[:2]] == ["Dakar", "Parc de Hann Dakar"]
