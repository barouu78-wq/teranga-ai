"""Affichage de /cv et /lettre-de-motivation (agent testeur-parcours, 5 décembre 2026).

Les champs Téléphone et E-mail avaient le style par défaut du navigateur (24 px de haut) ; une longue adresse e-mail
faisait défiler toute la page en largeur ; sur grand écran, 5 modèles de CV sur 12 étaient visibles, et le dernier
restait effacé par le fondu de la rangée sur téléphone.
"""

import json

LETTRE = {"employeur": "Société Exemple", "corps": "Je souhaite rejoindre votre équipe.", "a_verifier": [], "alerte": ""}
CV = {
    "nom": "Awa Ndiaye", "titre": "Comptable", "ville": "Dakar", "telephone": "", "email": "",
    "profil": "Comptable avec trois ans d'expérience.",
    "experiences": [{"poste": "Aide-comptable", "employeur": "Entreprise", "lieu": "Dakar", "dates": "2023 – 2026",
                     "taches": ["Saisie des factures"]}],
    "formations": [{"diplome": "BTS Comptabilité", "etablissement": "École", "dates": "2023"}],
    "competences": ["Sage", "Excel"], "langues": ["Français", "Wolof"],
    "lettre": "Madame, Monsieur,\n\nJe souhaite rejoindre votre équipe.", "a_verifier": [], "manque": [], "alerte": "",
}
EMAIL_LONG = "mamediarra.boussondiayefaye@exempletreslongdomaine.sn"


def _lettre(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.route(f"{base_url}/api/lettre",
               lambda r: r.fulfill(body=json.dumps({"lettre": LETTRE}), content_type="application/json"))
    page.goto(base_url + "/lettre-de-motivation")
    page.get_by_text("Tes coordonnées pour l’en-tête").click()


def test_les_quatre_coordonnees_ont_le_meme_champ(page, base_url):
    _lettre(page, base_url)
    styles = page.evaluate("""() => ['lmNom','lmVille','lmTelephone','lmEmail'].map(id => {
      const e = document.getElementById(id), s = getComputedStyle(e);
      return [e.getBoundingClientRect().height, s.borderRadius];
    })""")
    for hauteur, arrondi in styles:
        assert hauteur >= 44, styles
        assert arrondi == styles[0][1], styles


def test_une_longue_adresse_ne_fait_pas_deborder_la_lettre(page, base_url):
    _lettre(page, base_url)
    page.fill("#lmOffre", "Société Exemple recrute un comptable à Dakar.")
    page.fill("#lmParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.fill("#lmNom", "Awa Ndiaye")
    page.fill("#lmEmail", EMAIL_LONG)
    page.get_by_role("button", name="Écrire ma lettre").click()
    page.get_by_role("heading", name="Ta lettre est prête").wait_for()
    assert EMAIL_LONG in page.locator("#lmTexte").inner_text()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def _cv_pret(page, base_url, largeur):
    page.set_viewport_size({"width": largeur, "height": 900})
    page.route(f"{base_url}/api/cv", lambda r: r.fulfill(body=json.dumps({"cv": CV}), content_type="application/json"))
    page.goto(base_url + "/cv")
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()


def test_sur_grand_ecran_tous_les_modeles_sont_visibles(page, base_url):
    _cv_pret(page, base_url, 1280)
    cadre = page.locator(".cv-modeles").bounding_box()
    boutons = page.locator(".cv-modeles .cv-modele")
    assert boutons.count() == 12
    for i in range(boutons.count()):
        b = boutons.nth(i).bounding_box()
        assert b["x"] >= cadre["x"] - 1 and b["x"] + b["width"] <= cadre["x"] + cadre["width"] + 1, (i, b, cadre)


def test_sur_telephone_le_dernier_modele_sort_du_fondu(page, base_url):
    _cv_pret(page, base_url, 390)
    page.evaluate("const r = document.querySelector('.cv-modeles'); r.scrollLeft = r.scrollWidth;")
    cadre = page.locator(".cv-modeles").bounding_box()
    dernier = page.locator(".cv-modeles .cv-modele").last.bounding_box()
    # Le fondu commence à 82 % de la largeur : le dernier modèle doit pouvoir être lu en entier avant.
    assert dernier["x"] + dernier["width"] <= cadre["x"] + cadre["width"] * 0.82 + 1, (dernier, cadre)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
