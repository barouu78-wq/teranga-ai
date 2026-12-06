"""Bandeau des cookies Google Ads compact sur téléphone (30 novembre 2026, accord du propriétaire).

Avant, le bandeau couvrait environ un quart d'un écran de 844 px, dont le début du formulaire du CV, pour tous les
visiteurs venus des annonces. Il garde le même choix : « Refuser » et « Accepter » de même poids, un lien vers la page
de confidentialité, et rien n'est chargé avant « Accepter ».
"""

import pytest

from services.google_ads_tag import google_ads_config


@pytest.fixture
def ads(monkeypatch):
    import app as app_module

    monkeypatch.setitem(app_module.app.config, "GOOGLE_ADS", google_ads_config("AW-18578242897", ""))


def _bandeau(page, base_url, chemin="/cv"):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + chemin)
    return page.locator(".teranga-ads-consent-panel")


def test_bandeau_compact_meme_choix(page, base_url, ads):
    page.route("https://www.googletagmanager.com/**", lambda route: route.fulfill(content_type="text/javascript", body=""))
    bandeau = _bandeau(page, base_url)
    bandeau.wait_for(timeout=5000)
    hauteur = bandeau.bounding_box()["height"]
    assert hauteur <= 150, hauteur  # environ 230 px avant : un quart de l'écran
    refuser = bandeau.locator("[data-choice='reject']").bounding_box()
    accepter = bandeau.locator("[data-choice='accept']").bounding_box()
    assert abs(refuser["width"] - accepter["width"]) < 2 and refuser["height"] >= 44 and accepter["height"] >= 44
    assert bandeau.locator("a.teranga-ads-consent-more").get_attribute("href") == "/confidentialite"
    assert page.evaluate("!document.querySelector('script[src*=googletagmanager]')")  # rien avant « Accepter »
    assert page.errors == []
