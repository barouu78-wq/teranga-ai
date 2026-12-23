"""Photo d'un lieu : l'article Wikipédia cité dans ses sources sert quand son nom exact n'en a pas.

Le 23 décembre 2026, un visiteur venu de Bing a ouvert /lieux/rufisque sans aucune photo : « Vieux Rufisque » n'a pas
donné de photo d'article, la recherche Commons a échoué, et l'article « Rufisque », cité dans la fiche, n'était pas essayé.
"""

import io
import json
from pathlib import Path

import pytest
from flask import Flask

from routes.explorer import register_explorer_routes, source_article_titles
from services import images

BASE = json.loads((Path(__file__).resolve().parents[1] / "data" / "senegal_knowledge.json").read_text(encoding="utf-8"))
REGIONS = [r["name"] for r in BASE["regions"]]


def _lieu(nom):
    return next(p for p in BASE["places"] if p["name"] == nom)


@pytest.mark.parametrize("nom,article", [
    ("Vieux Rufisque", "Rufisque"),
    ("Linguère", "Linguère (ville)"),
    ("Diembering", "Diembéring"),
    ("Cathédrale du Souvenir africain", "Cathédrale du Souvenir africain de Dakar"),
    ("Îles de la Madeleine", "Parc national des îles de la Madeleine"),
])
def test_l_article_cite_dans_les_sources_est_propose(nom, article):
    assert article in source_article_titles(_lieu(nom), REGIONS)


@pytest.mark.parametrize("nom,article", [
    ("Podor", "Baaba Maal"),
    ("Fleuve Sénégal à Matam", "Matam (Sénégal)"),
    ("Mausolée de Seydina Limamou Laye", "Limamou Thiaw"),
    ("Rivière Gambie au Niokolo-Koba", "Parc national du Niokolo-Koba"),
])
def test_un_article_sur_un_autre_sujet_n_illustre_pas_le_lieu(nom, article):
    assert any(article.replace(" ", "_") in __import__("urllib.parse", fromlist=["unquote"]).unquote(s) for s in _lieu(nom)["sources"])
    assert article not in source_article_titles(_lieu(nom), REGIONS)


def test_une_region_entiere_n_illustre_jamais_un_lieu():
    lieu = {"name": "Corniche", "aliases": ["Dakar"], "sources": ["https://fr.wikipedia.org/wiki/Dakar"]}
    assert source_article_titles(lieu, ["Dakar"]) == []


def test_rufisque_a_une_photo_meme_si_commons_est_en_panne():
    app = Flask(__name__)
    essais = []

    def article(titre, limit=4):
        essais.append(titre)
        return [{"url": "https://upload.wikimedia.org/r.jpg", "display_url": "/image-proxy?url=r"}] if titre == "Rufisque" else []

    def commons(requete, limit=4):
        raise OSError("panne")

    register_explorer_routes(app, BASE, commons, lambda url: "/p", fetch_article_images=article)
    data = app.test_client().get("/explorer-image?query=Vieux Rufisque Sénégal&title=Vieux Rufisque").get_json()
    assert data["images"][0]["url"].endswith("r.jpg")
    assert essais == ["Vieux Rufisque", "Rufisque"]


def test_le_journal_donne_la_cause_renvoyee_par_wikimedia(caplog):
    app = Flask(__name__)

    def ouvrir(req, timeout=5):
        return io.BytesIO(json.dumps({"error": {"code": "ratelimited", "info": "Texte\nlibre"}}).encode())

    register_explorer_routes(
        app, {"places": [], "regions": []}, lambda q, limit=4: images.fetch_commons_images(q, limit, urlopen_fn=ouvrir),
        lambda url: "/p")
    app.test_client().get("/explorer-image?query=Lieu inconnu xyz")
    assert "explorer-image commons: MediaWikiError ratelimited" in caplog.text
    assert "libre" not in caplog.text
