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


def test_cv_deja_garde_recommencer_garde_le_poste_vise(page, base_url):
    """Relecture Codex de #710 : un CV déjà gardé sur le téléphone s'affiche ; après « Recommencer », le poste venu de
    la page des offres est toujours prérempli."""
    garde = '{"cv":{"nom":"Awa","titre":"Vendeuse","experiences":[],"formations":[],"competences":[],"langues":[]},"modele":"sobre"}'
    page.add_init_script(f"try{{localStorage.setItem('teranga-cv', {garde!r});}}catch(_){{}}")
    page.goto(base_url + "/cv?poste=Chauffeur")
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    page.get_by_role("button", name="Recommencer").click()
    assert page.input_value("#cvPoste") == "Chauffeur"
    assert page.errors == []
