"""L'accueil Conversation prépare la question sans déclencher le chat."""
import datetime

import pytest


@pytest.mark.parametrize("largeur,champ", [(390, "#heroInput"), (1280, "#input")])
def test_conversation_prepare_une_question_modifiable(page, base_url, largeur, champ):
    page.set_viewport_size({"width": largeur, "height": 844})
    page.clock.install(time=datetime.datetime(2026, 10, 5, 11))
    requetes = []
    page.route(f"{base_url}/chat", lambda route: (requetes.append(route.request.url), route.abort()))
    page.goto(base_url + "/")
    saisie = page.locator(champ)
    saisie.wait_for()
    assert saisie.bounding_box()["height"] >= 43.5
    assert page.locator("#idees button").all_text_contents() == ["Créer mon CV", "Parler wolof", "Aller à Gorée"]
    assert page.locator("#bonjour").is_visible()
    assert page.locator("#bonjour").bounding_box()["y"] < saisie.bounding_box()["y"]
    assert saisie.bounding_box()["y"] < page.locator("#escales").bounding_box()["y"]
    assert saisie.get_attribute("placeholder") == "Pose ta question…"
    plus = page.locator(".plus-idees:visible")
    plus.click()
    assert page.locator("#idees button").first.inner_text() == "Lettre de motivation"
    plus.click()
    page.locator("#idees button").last.click()
    assert saisie.input_value() == "Où prendre la chaloupe pour Gorée ?"
    assert saisie.evaluate("el => el === document.activeElement")
    saisie.fill("Mon brouillon")
    page.locator("#idees button").first.click()
    assert "Mon brouillon" in saisie.input_value()
    assert not requetes
    page.locator('#langs [data-lang="en"]').click()
    assert page.locator("#idees button").last.inner_text() == "Visit Gorée"
    saisie.fill("")
    page.locator("#idees button").last.click()
    assert saisie.input_value() == "Where can I take the ferry to Gorée?"
    page.locator('#langs [data-lang="wo"]').click()
    assert page.locator("#idees button").nth(1).inner_text() == "Làkk wolof"
    assert not requetes and not page.errors


@pytest.mark.parametrize("largeur", [390, 1280])
def test_la_saisie_des_fetes_reste_sur_une_ligne(page, base_url, largeur):
    page.set_viewport_size({"width": largeur, "height": 844})
    page.clock.install(time=datetime.datetime(2026, 11, 7, 11))
    page.goto(base_url + "/")
    assert page.locator("body").get_attribute("data-fete") == "joj"
    assert page.locator("#idees").is_hidden()
    assert page.locator(".plus-idees:visible").count() == 0
    assert page.locator("#hero .dock").count() == 0
    champ, envoi = ("#heroInput", "#heroSend") if largeur == 390 else ("#input", "#send")
    boite = page.locator(champ).bounding_box()
    bouton = page.locator(envoi).bounding_box()
    assert boite["height"] >= 43.5
    assert bouton["height"] >= 43.5
    assert boite["x"] + boite["width"] <= bouton["x"]
    assert bouton["x"] + bouton["width"] <= largeur
    assert boite["y"] <= bouton["y"] + bouton["height"] / 2 <= boite["y"] + boite["height"]
    assert not page.errors
