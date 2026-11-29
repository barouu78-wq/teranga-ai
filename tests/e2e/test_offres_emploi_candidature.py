"""Page des offres d'emploi dans un vrai navigateur (téléphone) : métier tapé, plan de candidature, CV prérempli."""


def test_metier_mene_au_cv_avec_le_poste_prerempli(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/offres-emploi")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.fill("#emploiMetier", "Chauffeur")
    page.fill("#emploiVille", "Dakar")
    page.get_by_role("button", name="Préparer ma candidature").click()
    page.get_by_role("heading", name="Ta candidature : Chauffeur à Dakar").wait_for()
    page.get_by_role("link", name="Faire mon CV pour ce poste").click()
    page.wait_for_url("**/cv?poste=Chauffeur")
    assert page.input_value("#cvPoste") == "Chauffeur"
    assert page.errors == []
