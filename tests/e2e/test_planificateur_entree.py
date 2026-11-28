"""Planificateur : Entrée (ou « OK » du clavier Android) avance d'une étape, il n'envoie pas tout le formulaire.

Audit du 27 novembre 2026 : à l'étape 2, Entrée dans le champ « adultes » envoyait la demande tout de suite (envoi
implicite du formulaire), en sautant centres d'intérêt, budget, rythme et régions, et en consommant un appel à l'IA.
Le titre de la nouvelle étape reçoit le focus : clavier et lecteur d'écran savent où ils sont.
"""

from .test_clicks import PLAN

STEP = "section.step.active"


def test_entree_a_l_etape_2_passe_a_l_etape_3_sans_envoyer(page, base_url):
    appels = []
    page.route(f"{base_url}/api/trip-planner", lambda route: appels.append(1) or route.fulfill(json=PLAN))
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/trip-planner")
    page.fill("input[name=arrival]", "2027-02-10")
    page.fill("input[name=departure]", "2027-02-17")
    page.locator(f"{STEP} [data-next]").click()
    assert page.locator(STEP).get_attribute("data-step") == "2"

    page.locator("input[name=adults]").fill("2")
    page.locator("input[name=adults]").press("Enter")

    page.locator('section.step.active[data-step="3"]').wait_for(timeout=5000)
    page.wait_for_timeout(300)  # laisse le temps à un envoi éventuel de partir
    assert appels == [], "Entrée a envoyé la demande au lieu de passer à l'étape suivante"
    focus = page.evaluate("document.activeElement && document.activeElement.closest('section.step')?.dataset.step")
    assert focus == "3", focus
    assert page.errors == []


def test_entree_a_la_derniere_etape_envoie_toujours(page, base_url):
    appels = []
    page.route(f"{base_url}/api/trip-planner", lambda route: appels.append(1) or route.fulfill(json=PLAN))
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/trip-planner")
    page.fill("input[name=arrival]", "2027-02-10")
    page.fill("input[name=departure]", "2027-02-17")
    for _ in range(4):
        page.locator(f"{STEP} [data-next]").click()
    assert page.locator(STEP).get_attribute("data-step") == "5"
    page.locator(f"{STEP} button[type='submit']").click()
    page.locator(".day-card").first.wait_for(timeout=5000)
    assert appels == [1]
    assert page.errors == []
