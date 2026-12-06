"""Retour arrière sur /cv et /lettre-de-motivation (agent testeur-parcours, 5 décembre 2026).

Quand on revient sur la page par le bouton retour du téléphone, le navigateur remet le choix coché et les champs remplis.
Les blocs affichés doivent suivre ce choix (sinon « J'ai déjà un CV » coché montre le champ du parcours, et l'offre
collée n'est pas envoyée), et le poste rempli ne doit pas être vidé (`autocomplete="off"` empêche Chrome de le remettre).
"""


def _aller_et_revenir(page, base_url):
    page.goto(base_url + "/lieux")
    page.go_back()
    page.wait_for_load_state("load")


def test_cv_le_bloc_affiche_suit_le_choix_coche_apres_un_retour(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/cv")
    page.get_by_text("J’ai déjà un CV").click()
    page.fill("#cvPoste", "Comptable")
    _aller_et_revenir(page, base_url)
    fichier = page.evaluate("document.querySelector('input[name=depart]:checked').value") == "fichier"
    assert page.is_hidden("#cvBlocParcours") == fichier
    assert page.is_hidden("#cvBlocFichier") == (not fichier)
    assert page.input_value("#cvPoste") == "Comptable"


def test_lettre_le_bloc_affiche_suit_le_choix_coche_apres_un_retour(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/lettre-de-motivation")
    page.get_by_text("Demande d’emploi").first.click()
    page.fill("#lmPoste", "Assistante comptable")
    _aller_et_revenir(page, base_url)
    offre = page.evaluate("document.querySelector('input[name=type]:checked').value") == "offre"
    assert page.is_hidden("#lmBlocOffre") == (not offre)
    assert page.is_hidden("#lmBlocEntreprise") == offre
    assert page.input_value("#lmPoste") == "Assistante comptable"
