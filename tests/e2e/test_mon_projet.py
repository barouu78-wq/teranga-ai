"""Fenêtre « Mon projet » : les étapes n'effacent plus les autres cases, et le clavier reste dans la fenêtre.

Audit du 27 novembre 2026 : la frise d'étapes, le suivi et les opportunités partageaient la classe
« project-progress » ; au 2e clic sur une étape, la case « Opportunités & partenaires » disparaissait et une frise en
double restait. La fenêtre (role=dialog, aria-modal) laissait aussi Tab passer derrière elle, et ne rendait pas le focus
au bouton qui l'avait ouverte. Les réponses de /api/projects/* sont simulées : aucun appel réseau.
"""

import json

PROJET = {
    "name": "Jus naturels à Thiès", "category": "commerce", "city": "Thiès", "budget_fcfa": 150000,
    "next_action": "Faire goûter trois recettes au marché.", "stage": "idea",
    "stage_order": ["idea", "validation", "prototype", "first_customers", "revenue"],
    "steps": [{"title": "Tester", "action": "Faire goûter au marché."}],
    "tracking": {"objective": "Vendre 50 bouteilles par semaine.", "indicators": ["Bouteilles vendues"], "next_review": "Dans 2 semaines."},
}
PISTES = {"matches": {"counts": {"opportunities": 1, "partners": 0},
                      "opportunities": [{"title": "Fonds jeunes entrepreneurs", "organization": "DER/FJ"}]}}


def _ouvrir_et_generer(page, base_url):
    def avancer(route):
        corps = json.loads(route.request.post_data or "{}")
        route.fulfill(json={"project": {**corps["project"], "stage": corps["stage"]}})

    page.route(f"{base_url}/api/projects/plan", lambda route: route.fulfill(json={"project": PROJET}))
    page.route(f"{base_url}/api/projects/matches", lambda route: route.fulfill(json=PISTES))
    page.route(f"{base_url}/api/projects/advance", avancer)
    page.goto(base_url + "/")
    page.evaluate("document.querySelector('#input').focus(); openProjectModal()")
    page.fill("#projectIdea", "Je veux vendre du jus naturel à Thiès")
    page.click("#projectSubmit")
    page.get_by_text("Opportunités & partenaires").wait_for(timeout=5000)


def _titres(page):
    return page.locator("#projectResult .project-progress-title").all_inner_texts()


def test_avancer_deux_etapes_garde_le_suivi_et_les_opportunites(page, base_url):
    _ouvrir_et_generer(page, base_url)
    for etape in ("Validation", "Prototype"):
        page.locator("#projectResult .project-stage", has_text=etape).click()
        page.locator("#projectResult .project-stage.on", has_text=etape).wait_for(timeout=5000)
    titres = _titres(page)
    assert titres.count("Progression du projet") == 1, titres
    assert "Opportunités & partenaires" in titres, titres
    assert "Modèle de suivi" in titres, titres
    assert page.errors == []


def test_tab_reste_dans_la_fenetre_et_le_focus_revient_a_l_ouverture(page, base_url):
    page.goto(base_url + "/")
    page.evaluate("document.querySelector('#input').focus(); openProjectModal()")
    for _ in range(25):  # bien plus que le nombre de champs : on ferait le tour
        page.keyboard.press("Tab")
        dedans = page.evaluate("!!document.activeElement.closest('#projectModal')")
        assert dedans, "Tab est sorti de la fenêtre « Mon projet »"
    page.keyboard.press("Escape")
    assert page.evaluate("document.activeElement === document.querySelector('#input')")
    assert page.errors == []


def test_apres_la_generation_le_focus_reste_dans_la_fenetre(page, base_url):
    """Relecture Codex de la PR #696 : le bouton « Construire » qui avait le focus est masqué avec le formulaire."""
    _ouvrir_et_generer(page, base_url)
    assert page.evaluate("!!document.activeElement.closest('#projectModal')"), "focus perdu après la génération"
    for _ in range(25):
        page.keyboard.press("Tab")
        assert page.evaluate("!!document.activeElement.closest('#projectModal')"), "Tab est sorti après la génération"
    assert page.errors == []
