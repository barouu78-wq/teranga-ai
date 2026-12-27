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
    idees = page.locator("#idees button")
    assert idees.all_text_contents() == ["Créer mon CV", "Écrire ma lettre de motivation", "Aller à Gorée"]
    assert page.locator("#bonjour").is_visible()
    assert page.locator("#bonjour").bounding_box()["y"] < saisie.bounding_box()["y"]
    assert saisie.bounding_box()["y"] < page.locator("#escales").bounding_box()["y"]
    assert saisie.get_attribute("placeholder") == "Pose ta question…"
    plus = page.locator(".plus-idees:visible")
    idees.nth(1).click()
    assert saisie.input_value() == "Comment rédiger ma lettre de motivation ?"
    saisie.fill("")
    plus.click()
    assert idees.first.inner_text() == "Préparer mon entretien"
    idees.first.click()
    assert saisie.input_value() == "Comment préparer mon entretien d’embauche ?"
    saisie.fill("")
    plus.click()
    page.locator("#idees button").last.click()
    assert saisie.input_value() == "Où prendre la chaloupe pour Gorée ?"
    assert saisie.evaluate("el => el === document.activeElement")
    saisie.fill("Mon brouillon")
    page.locator("#idees button").first.click()
    assert "Mon brouillon" in saisie.input_value()
    assert not requetes
    page.locator('#langs [data-lang="en"]').click()
    assert idees.nth(1).inner_text() == "Write my cover letter"
    assert page.locator("#idees button").last.inner_text() == "Visit Gorée"
    saisie.fill("")
    page.locator("#idees button").last.click()
    assert saisie.input_value() == "Where can I take the ferry to Gorée?"
    page.locator('#langs [data-lang="wo"]').click()
    assert idees.nth(1).inner_text() == "Bataaxalu liggéey"
    saisie.fill("")
    idees.nth(1).click()
    assert saisie.input_value() == "Naka laay binde bataaxalu ñaan liggéey ?"
    assert not requetes and not page.errors
