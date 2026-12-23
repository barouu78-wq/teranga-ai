"""Erreur au milieu d'une réponse : la bulle ne reste pas « en train d'écrire » (audit du 27 novembre 2026).

La route `/chat` est simulée : aucun appel réseau. Le flux envoie un début de réponse, puis une erreur du serveur
(panne du fournisseur d'IA en cours de route). Avant la correction, le curseur clignotait sans fin, la bulle gardait
la classe « live », et le message d'erreur était écrasé par le texte partiel (ou l'effaçait).
"""

import json


def _flux(*events):
    return "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events)


def test_une_erreur_apres_du_texte_garde_le_texte_et_affiche_l_erreur(page, base_url):
    page.route(f"{base_url}/chat", lambda route: route.fulfill(
        body=_flux({"d": "Début de la réponse sur Gorée."}, {"error": "Le service est momentanément saturé."}),
        content_type="application/x-ndjson"))
    page.goto(base_url + "/")
    page.fill("#input", "Parle-moi de Gorée")
    page.click("#send")

    page.get_by_role("button", name="Réessayer").wait_for(timeout=5000)
    bulle = page.locator(".msg.assistant .bubble").last
    texte = bulle.inner_text()
    assert "Début de la réponse sur Gorée." in texte  # le texte déjà lu n'est pas effacé
    assert "Le service est momentanément saturé." in texte  # l'erreur est bien dite
    assert page.locator(".cursor").count() == 0  # plus de curseur qui clignote
    assert page.locator(".live").count() == 0  # la bulle n'est plus « en train d'écrire »
    page.fill("#input", "Ma question suivante")
    page.get_by_role("button", name="Réessayer").click()
    page.get_by_role("button", name="Réessayer").wait_for(timeout=5000)
    assert page.input_value("#input") == "Ma question suivante"
    assert page.errors == []


def test_un_flux_coupe_en_plein_json_garde_la_reponse_et_permet_de_reessayer(page, base_url):
    flux = _flux({"d": "Début de réponse."}) + '{"d":"Fin manquante'
    page.route(f"{base_url}/chat", lambda r: r.fulfill(body=flux, content_type="application/x-ndjson"))
    page.goto(base_url + "/")
    page.fill("#input", "Parle-moi du Sénégal")
    page.click("#send")
    page.get_by_role("button", name="Réessayer").wait_for(timeout=5000)
    assert "Début de réponse." in page.locator(".msg.assistant .bubble").inner_text()
    assert not page.errors


def test_une_erreur_sans_texte_affiche_seulement_l_erreur(page, base_url):
    page.route(f"{base_url}/chat", lambda route: route.fulfill(
        body=_flux({"error": "Le service est momentanément saturé."}), content_type="application/x-ndjson"))
    page.goto(base_url + "/")
    page.fill("#input", "Parle-moi de Gorée")
    page.click("#send")

    page.get_by_role("button", name="Réessayer").wait_for(timeout=5000)
    assert page.get_by_text("Le service est momentanément saturé.").count() == 1
    assert page.locator(".cursor").count() == 0 and page.locator(".live").count() == 0
    assert page.errors == []
