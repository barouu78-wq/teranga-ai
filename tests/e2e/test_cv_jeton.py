"""Mon CV : un jeton de sécurité refusé (403 « csrf ») n'affiche plus le mot « csrf » (relecture du 29 novembre 2026).

Avant, la page affichait tel quel « csrf » à la personne, par exemple quand /csrf n'avait pas répondu à temps sur un
réseau lent. Comme le chat de l'accueil, elle redemande maintenant un jeton et réessaie une fois. Réponses simulées.
"""

import json

CV = {
    "nom": "Awa Ndiaye", "titre": "Comptable", "ville": "Dakar", "telephone": "", "email": "",
    "profil": "Comptable avec trois ans d'expérience.", "experiences": [], "formations": [],
    "competences": ["Sage"], "langues": ["Français"], "lettre": "", "a_verifier": [], "manque": [], "alerte": "",
}


def _remplir_et_envoyer(page, base_url, reponses, envois):
    def repondre(route):
        envois.append(route.request.headers.get("x-csrf-token", ""))
        statut, corps = reponses[min(len(envois), len(reponses)) - 1]
        route.fulfill(status=statut, body=json.dumps(corps), content_type="application/json")

    page.set_viewport_size({"width": 390, "height": 844})
    page.route(f"{base_url}/api/cv", repondre)
    page.goto(base_url + "/cv")
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()


def test_jeton_refuse_une_fois_on_reessaie_et_le_cv_arrive(page, base_url):
    envois = []
    _remplir_et_envoyer(page, base_url, [(403, {"error": "csrf"}), (200, {"cv": CV})], envois)
    page.get_by_role("heading", name="Ton CV est prêt").wait_for(timeout=10000)
    assert len(envois) == 2
    assert page.errors == []


def test_jeton_toujours_refuse_message_clair_sans_le_mot_csrf(page, base_url):
    envois = []
    _remplir_et_envoyer(page, base_url, [(403, {"error": "csrf"})], envois)
    page.get_by_text("Le CV n’a pas pu être créé. Réessaie dans un moment.").wait_for(timeout=10000)
    assert len(envois) == 2  # une seule nouvelle tentative, pas de boucle
    assert page.locator("#cvErreur").inner_text() != "csrf"
    assert page.locator("#cvCreer").is_enabled()
    assert page.errors == []
