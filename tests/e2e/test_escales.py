"""Accueil Découverte, avec une horloge contrôlée et sans appel à l’IA."""
import datetime

import pytest


def ouvrir(page, base_url, largeur, *, reduire=False):
    page.set_viewport_size({"width": largeur, "height": 844})
    page.emulate_media(reduced_motion="reduce" if reduire else "no-preference")
    page.clock.install(time=datetime.datetime(2026, 10, 5, 11))
    page.goto(base_url + "/")
    page.locator("#escaleLien").wait_for(timeout=5000)
    page.mouse.move(1, 1)


@pytest.mark.parametrize("largeur", [390, 1280])
def test_escales_automatiques_pause_et_saisie(page, base_url, largeur):
    ouvrir(page, base_url, largeur)
    titre = page.locator("#escaleNom")
    assert titre.inner_text() == "Saint-Louis"
    champ = page.locator("#heroInput" if largeur == 390 else "#input")
    assert champ.bounding_box()["y"] < page.locator("#autresEscales").bounding_box()["y"]
    page.clock.fast_forward(8100)
    assert titre.inner_text() == "Dakar"
    assert page.locator("#escaleLien").get_attribute("href") == "/visiter-dakar"
    page.locator("#escalePause").click()
    page.mouse.move(1, 1)
    page.clock.fast_forward(17000)
    assert titre.inner_text() == "Dakar"
    page.locator("#escalePause").click()
    page.mouse.move(1, 1)
    page.clock.fast_forward(8100)
    assert titre.inner_text() == "Casamance"
    champ.fill("Mon trajet")
    page.clock.fast_forward(9000)
    assert titre.inner_text() == "Casamance" and champ.input_value() == "Mon trajet"
    assert page.errors == []


def test_reduction_des_animations_et_choix_manuel(page, base_url):
    ouvrir(page, base_url, 390, reduire=True)
    page.clock.fast_forward(18000)
    assert page.locator("#escaleNom").inner_text() == "Saint-Louis"
    page.locator("#autresEscales button").filter(has_text="Casamance").click()
    assert page.locator("#escaleNom").inner_text() == "Casamance"
    assert page.locator("#escaleLien").get_attribute("href") == "/regions/ziguinchor"
    page.clock.fast_forward(18000)
    assert page.locator("#escaleNom").inner_text() == "Casamance"
    assert page.errors == []
