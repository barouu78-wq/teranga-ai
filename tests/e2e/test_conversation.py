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
    assert page.locator("#idees button").all_text_contents() == ["Créer mon CV", "Trouver un emploi", "Aller à Gorée"]
    assert page.locator("#bonjour").is_visible()
    assert page.locator("#bonjour").bounding_box()["y"] < saisie.bounding_box()["y"]
    assert saisie.bounding_box()["y"] < page.locator("#escales").bounding_box()["y"]
    assert saisie.get_attribute("placeholder") == "Pose ta question…"
    plus = page.locator(".plus-idees:visible")
    plus.click()
    assert page.locator("#idees button").first.inner_text() == "Lettre de motivation"
    plus.click()
    emploi = page.locator("#idees button").nth(1)
    emploi.click()
    assert saisie.input_value() == "Où chercher des offres d’emploi au Sénégal ?"
    saisie.fill("")
    page.locator("#idees button").last.click()
    assert saisie.input_value() == "Où prendre la chaloupe pour Gorée ?"
    assert saisie.evaluate("el => el === document.activeElement")
    saisie.fill("Mon brouillon")
    page.locator("#idees button").first.click()
    assert "Mon brouillon" in saisie.input_value()
    assert not requetes
    page.locator('#langs [data-lang="en"]').click()
    assert page.locator("#idees button").last.inner_text() == "Visit Gorée"
    assert emploi.inner_text() == "Find a job"
    saisie.fill("")
    emploi.click()
    assert saisie.input_value() == "Where can I find job listings in Senegal?"
    saisie.fill("")
    page.locator("#idees button").last.click()
    assert saisie.input_value() == "Where can I take the ferry to Gorée?"
    page.locator('#langs [data-lang="wo"]').click()
    assert emploi.inner_text() == "Wut liggéey"
    saisie.fill("")
    emploi.click()
    assert saisie.input_value() == "Fan laa man a wut liggéey ci Senegaal ?"
    assert not requetes and not page.errors
