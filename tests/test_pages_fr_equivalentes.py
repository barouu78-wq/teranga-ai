"""Pages /fr/ traduites qui doublaient une vraie page française (audit SEO du 27 novembre 2026).

Six sujets traduits avaient une page française plus complète sur le même sujet (par exemple /fr/where-to-eat-in-dakar,
248 mots, face à /restaurants-dakar, 647 mots) : elles se faisaient concurrence. Comme pour Gorée et le visa
(tests/test_goree_page_unique.py), la version /fr/ redirige vers la page française, sort du plan du site, et les liens
hreflang pointent dans les deux sens. Aucun accès réseau.
"""

import os
import re

os.environ.setdefault("OPENAI_API_KEY", "test-key")

import pytest  # noqa: E402

from app import SITE_URL, app  # noqa: E402

B = "https://teranga-ai.fr"
HTML = {"Accept": "text/html"}
PAIRES = {
    "senegal-travel-guide": "/voyage-senegal",
    "dakar-travel-guide": "/dakar",
    "things-to-do-in-dakar": "/visiter-dakar",
    "dakar-airport-to-city": "/aibd-dakar",
    "where-to-eat-in-dakar": "/restaurants-dakar",
    "senegal-transport": "/transport-senegal",
}


@pytest.fixture(scope="module")
def client():
    return app.test_client()


def _get(client, path):
    return client.get(path, base_url=B, headers=HTML, environ_base={"REMOTE_ADDR": "203.0.113.63"})


@pytest.mark.parametrize("sujet,page_fr", PAIRES.items())
def test_la_copie_fr_redirige_vers_la_page_francaise(client, sujet, page_fr):
    reponse = _get(client, f"/fr/{sujet}")
    assert reponse.status_code == 301
    assert reponse.headers["Location"].endswith(page_fr)


@pytest.mark.parametrize("sujet,page_fr", PAIRES.items())
def test_hreflang_dans_les_deux_sens(client, sujet, page_fr):
    anglais = _get(client, f"/en/{sujet}").get_data(as_text=True)
    assert f'hreflang="fr" href="{SITE_URL}{page_fr}"' in anglais
    francais = _get(client, page_fr)
    assert francais.status_code == 200
    page = francais.get_data(as_text=True)
    for lang in ("en", "es", "de", "it"):
        assert f'hreflang="{lang}" href="{SITE_URL}/{lang}/{sujet}"' in page
    assert f'hreflang="fr" href="{SITE_URL}{page_fr}"' in page


def test_le_plan_du_site_ne_garde_que_les_pages_francaises(client):
    sitemap = _get(client, "/sitemap.xml").get_data(as_text=True)
    for sujet, page_fr in PAIRES.items():
        assert f"<loc>{SITE_URL}/fr/{sujet}</loc>" not in sitemap
        assert f"<loc>{SITE_URL}{page_fr}</loc>" in sitemap
        assert f"<loc>{SITE_URL}/en/{sujet}</loc>" in sitemap


def test_les_sujets_sans_equivalent_exact_gardent_leur_page_fr(client):
    for sujet in ("senegal-weather", "things-to-do-in-senegal", "senegal-sim-card"):
        assert _get(client, f"/fr/{sujet}").status_code == 200


@pytest.mark.parametrize("langue", ["en", "es", "de", "it"])
def test_aucun_titre_ne_promet_une_liste_absente(client, langue):
    page = _get(client, f"/{langue}/things-to-do-in-dakar").get_data(as_text=True)
    titre = re.search(r"<title>([^<]+)</title>", page).group(1)
    assert not re.match(r"\s*15\b", titre), titre
