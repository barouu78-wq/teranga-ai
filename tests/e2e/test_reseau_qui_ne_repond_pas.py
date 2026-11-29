"""Réseau qui ne répond jamais : les boutons ne restent pas bloqués (proposition 3 du 28 novembre 2026).

Avant, le jeton /csrf de l'outil CV et l'envoi des formulaires (avis, partenaire) n'avaient aucun délai maximum : sur un
réseau mobile bloqué, « Création de ton CV… » ou « Envoi… » restaient affichés et le bouton désactivé indéfiniment.
Les requêtes simulées ne répondent jamais ; le délai de la page les arrête. Aucun réseau extérieur.
"""


def test_avis_reseau_bloque_le_bouton_se_libere_avec_un_message(page, base_url):
    page.route(f"{base_url}/api/avis", lambda route: None)  # jamais de réponse
    page.goto(base_url + "/avis")
    page.fill("textarea[name=message]", "Le micro ne marche pas sur mon téléphone.")
    bouton = page.get_by_role("button", name="Envoyer mon avis")
    bouton.click()
    page.get_by_text("Envoi…").wait_for(timeout=5000)
    # 30 s de délai maximum pour l'envoi, plus une marge.
    page.get_by_text("L'envoi n'a pas fonctionné. Réessayez dans un instant.").wait_for(timeout=40000)
    assert bouton.is_enabled()
    assert page.errors == []


def test_cv_jeton_bloque_le_bouton_se_libere(page, base_url):
    envois = []

    def cv(route):
        envois.append(1)
        route.fulfill(status=503, body='{"error": "Le service est saturé."}', content_type="application/json")

    page.route(f"{base_url}/csrf", lambda route: None)  # jeton jamais rendu
    page.route(f"{base_url}/api/cv", cv)
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/cv")
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    bouton = page.locator("#cvCreer")
    bouton.click()
    # 10 s de délai maximum pour le jeton, puis la demande part et la réponse s'affiche.
    page.get_by_text("Le service est saturé.").wait_for(timeout=20000)
    assert envois == [1]
    assert bouton.is_enabled() and bouton.inner_text() == "Créer mon CV"
    assert page.errors == []
