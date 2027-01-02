"""Galeries préparées à l'avance (data/galeries.json) : photos Flickr libres, choisies à l'œil, servies sans recherche.

Demande du propriétaire, 2 janvier 2027 : ne plus dépendre de Wikimedia pour les photos du guide."""

import json
import re
from pathlib import Path
from urllib.parse import quote

import pytest

from services.images import allowed_image_url, image_proxy_url, pinned_image_url, smaller_thumb, usable_image
from services.place_photos import GALERIES

PHOTOS = [(key, item) for group in GALERIES.values() for key, items in group.items() for item in items]
UNE = PHOTOS[0][1]["url"]
KNOWLEDGE = json.loads((Path(__file__).resolve().parents[1] / "data" / "senegal_knowledge.json").read_text(encoding="utf-8"))


def test_chaque_photo_a_son_auteur_sa_licence_et_sa_page():
    for key, item in PHOTOS:
        assert item["alt"] and item["artist"] and item["credit"] == "Flickr", (key, item["url"])
        # Licences qui permettent la réutilisation et le redimensionnement ; ni NC ni ND.
        assert re.fullmatch(r"CC BY(?:-SA)? [1-4]\.0|CC0 1\.0|Domaine public", item["license"]), (key, item["license"])
        assert re.fullmatch(r"https://www\.flickr\.com/photos/[\w@-]+/\d+", item["page_url"]), item["page_url"]
        assert usable_image(item["url"]) == item["url"] and allowed_image_url(item["url"])


def test_chaque_galerie_designe_un_lieu_reel_sans_photo_en_double():
    assert set(GALERIES["lieux"]) <= {place["id"] for place in KNOWLEDGE["places"]}
    for group in GALERIES.values():
        for key, items in group.items():
            urls = [item["url"] for item in items]
            assert 1 <= len(urls) == len(set(urls)), key


@pytest.mark.parametrize("src", [
    "https://live.staticflickr.com/1/1_aaaaaaaaaa_b.jpg",  # vraie forme, mais photo jamais choisie
    "https://live.staticflickr.com/../secret.jpg",
    "http://live.staticflickr.com/" + UNE.split("/", 3)[3],
    "https://farm1.staticflickr.com/" + UNE.split("/", 3)[3],
    UNE + "/../../x.jpg",
])
def test_le_relais_ne_sert_de_flickr_que_les_photos_choisies(src):
    assert usable_image(src) == "" and image_proxy_url(src) == ""


def test_une_photo_choisie_passe_par_le_relais_dans_toutes_ses_tailles():
    assert image_proxy_url(UNE) == "/image-proxy?url=" + quote(UNE, safe="")
    assert pinned_image_url(UNE) == UNE
    petite = smaller_thumb(UNE, 500)
    assert petite == re.sub(r"_[a-z]\.jpg$", ".jpg", UNE) and usable_image(petite) == petite
    assert smaller_thumb(UNE, 330) == re.sub(r"_[a-z]\.jpg$", "_n.jpg", UNE)
    assert smaller_thumb(petite, 960) == petite  # jamais agrandie


# --- Dans le chat et sur les fiches ---------------------------------------------------------------------------------

@pytest.fixture
def chat(monkeypatch):
    import app as app_module
    import services.image_topics as image_topics

    asked = []
    monkeypatch.setattr(app_module, "fetch_article_images", lambda title, limit=6: asked.append(title) or [])
    monkeypatch.setattr(app_module, "fetch_commons_images", lambda title, limit=4: asked.append(title) or [])
    monkeypatch.setattr(app_module, "fetch_city_image", lambda title: asked.append(title))

    def ask(message, page=0):
        image_topics._TOPIC_IMAGE_CACHE.clear()
        asked.clear()
        return [item["url"] for item in app_module.fetch_topic_images(message, page=page) or []], list(asked)

    return ask


def _urls(group, key):
    return [item["url"] for item in GALERIES[group][key]]


@pytest.mark.parametrize("demande,groupe,cle", [
    ("photos de Gorée", "lieux", "goree"), ("photos : Parle-moi de Lompoul", "lieux", "desert-de-lompoul"),
    ("Montre-moi des photos de Dakar", "sujets", "dakar"), ("photos du Sénégal", "sujets", "senegal"),
    ("photos de pirogues", "sujets", "pirogue"), ("photos de baobabs", "sujets", "baobab"),
])
def test_une_galerie_prete_ne_lance_aucune_recherche(chat, demande, groupe, cle):
    urls, asked = chat(demande)
    assert urls == _urls(groupe, cle)[:8] and asked == []


def test_la_plage_de_popenguine_ne_montre_que_ses_plages(chat):
    urls, asked = chat("photos de la plage popenguine")
    attendu = [item["url"] for item in GALERIES["lieux"]["popenguine"] if "plage" in item.get("sujets", [])]
    assert len(attendu) >= 3 and urls == attendu and asked == []


def test_une_galerie_courte_passe_devant_la_recherche(chat):
    urls, asked = chat("photos de Bandafassi")
    assert urls == _urls("lieux", "bandafassi") and len(urls) < 3 and asked


def test_plus_de_photos_montre_la_suite_de_la_galerie(chat):
    premiere, _ = chat("photos de Dakar")
    suite, _ = chat("photos de Dakar", page=1)
    assert premiere + suite == _urls("sujets", "dakar") and suite


def test_la_fiche_du_lieu_montre_la_meme_galerie():
    import app as app_module

    client = app_module.app.test_client()
    images = client.get("/explorer-image?query=Lompoul&title=Désert de Lompoul&w=500").get_json()["images"]
    assert [item["page_url"] for item in images] == [item["page_url"] for item in GALERIES["lieux"]["desert-de-lompoul"]]
    assert all("_b.jpg" not in item["display_url"] and item["display_url"].startswith("/image-proxy?url=") for item in images)


@pytest.mark.parametrize("demande,groupe,cle", [
    ("photos de Dakar et pas de Saly", "sujets", "dakar"), ("photos de Saly, pas de Dakar", "lieux", "saly"),
    ("photos de Gorée depuis Dakar", "lieux", "goree"), ("photos du Lac Rose près de Dakar", "lieux", "lac-rose"),
    ("Show me Saly, not Dakar", "lieux", "saly"), ("photos près de Saly", "lieux", "saly"),
    ("photos de St Louis", "lieux", "saint-louis"), ("Show me photos of Pink Lake", "lieux", "lac-rose"),
    ("photos du Djoudj", "lieux", "djoudj"), ("photos de Touba", "lieux", "touba"),
])
def test_la_galerie_est_celle_du_lieu_demande(chat, demande, groupe, cle):
    urls, _asked = chat(demande)
    assert urls == _urls(groupe, cle)[:8]


def test_deux_lieux_sont_montres_a_tour_de_role(chat):
    urls, asked = chat("photos de Mbour et de Saly")
    assert urls[:4] == [_urls("lieux", "mbour")[0], _urls("lieux", "saly")[0], _urls("lieux", "mbour")[1], _urls("lieux", "saly")[1]]
    assert asked == []


@pytest.mark.parametrize("demande", ["photos de Toubab Dialaw", "photos de Pikine", "photos de baobabs à Ndayane", "photos de femmes du Sénégal"])
def test_un_sujet_sans_galerie_garde_la_recherche_et_ne_recoit_pas_les_photos_d_un_autre(chat, demande):
    urls, asked = chat(demande)
    assert urls == [] and asked


def test_soumbedioune_garde_ses_photos_deja_verifiees_apres_la_galerie(chat):
    from services.place_photos import _DATA

    urls, asked = chat("photos de Soumbédioune")
    assert urls == _urls("lieux", "soumbedioune") + [item["url"] for item in _DATA["choisies"]["soumbedioune"]] and asked == []
