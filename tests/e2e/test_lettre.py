"""Lettre de motivation dans un vrai navigateur (téléphone, 390 px) : skill free-tools, « go » du 4 décembre 2026.

Le parcours et l'offre partent à /api/lettre (réponse simulée ici) ; les coordonnées ne sont jamais envoyées et
n'entrent que dans l'en-tête. La lettre revient complète (en-tête, objet, corps, politesse), se corrige, se copie
et s'imprime ; rien n'est gardé dans le navigateur. Le texte de l'IA n'est jamais interprété comme du HTML.
"""

import json
import re

LETTRE = {
    "employeur": "Société Exemple",
    "corps": "Votre annonce pour un poste de comptable correspond à ce que je fais depuis trois ans.\n\n"
             "Je saisis les factures <img src=x onerror=window.piege=1> et je fais le rapprochement bancaire.\n\n"
             "Je serais heureuse de vous présenter mon parcours lors d'un entretien.",
    "a_verifier": ["Depuis quand es-tu disponible ?"],
    "alerte": "",
}
PARCOURS = "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar."
CV = {
    "nom": "Awa Ndiaye", "titre": "Comptable", "ville": "Thiès", "telephone": "77 000 00 00", "email": "awa@exemple.sn",
    "profil": "Comptable avec trois ans d'expérience.",
    "experiences": [{"poste": "Aide-comptable", "employeur": "Entreprise", "lieu": "Dakar", "dates": "2023 – 2026",
                     "taches": ["Saisie des factures", "Rapprochement bancaire"]}],
    "formations": [{"diplome": "BTS Comptabilité", "etablissement": "École", "dates": "2023"}],
    "competences": ["Sage", "Excel"], "langues": ["Français", "Wolof"], "lettre": "", "a_verifier": [], "manque": [], "alerte": "",
}


def ouvrir(page, base_url, envois, cv=None):
    def repondre(route):
        envois.append(json.loads(route.request.post_data or "{}"))
        route.fulfill(body=json.dumps({"lettre": LETTRE}), content_type="application/json")

    page.set_viewport_size({"width": 390, "height": 844})
    page.route(f"{base_url}/api/lettre", repondre)
    page.add_init_script("window.__imprime = 0; window.print = () => { window.__imprime += 1; };")
    if cv:
        page.add_init_script(f"localStorage.setItem('teranga-cv', {json.dumps(json.dumps({'cv': cv, 'modele': 'sobre'}))});")
    page.goto(base_url + "/lettre-de-motivation")


def test_changer_de_presentation_garde_la_lettre_modifiee(page, base_url):
    envois = []
    ouvrir(page, base_url, envois)
    page.fill("#lmOffre", "Société Exemple recrute un comptable à Dakar.")
    page.fill("#lmParcours", PARCOURS)
    page.get_by_role("button", name="Écrire ma lettre").click()
    feuille = page.locator("#lmTexte")
    feuille.wait_for(timeout=5000)
    texte = feuille.inner_text() + "\nAwa Diop"
    page.evaluate("texte => navigator.clipboard.writeText(texte)", texte)
    feuille.click()
    feuille.press("Control+a")
    feuille.press("Control+v")
    for modele in ("campus", "parcours", "signature", "sobre"):
        page.locator(f'#lmModeles [data-modele="{modele}"]').click(timeout=3000)
        assert page.locator("#cvLettre").get_attribute("data-style") == modele
        assert feuille.inner_text() == texte
        assert page.locator('#lmModeles [aria-pressed="true"]').count() == 1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.evaluate("navigator.clipboard.writeText('')")
    page.locator("#lmCopier").click()
    page.locator("#lmCopie").filter(has_text="Lettre copiée").wait_for(timeout=5000)
    # Windows utilise CRLF dans le presse-papiers, le DOM utilise LF.
    assert page.evaluate("navigator.clipboard.readText()").replace("\r\n", "\n") == texte
    assert len(envois) == 1 and not page.errors


def test_une_reponse_a_une_offre_donne_une_lettre_complete_qui_reste_sur_le_telephone(page, base_url):
    envois = []
    ouvrir(page, base_url, envois)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.fill("#lmOffre", "Société Exemple recrute un comptable à Dakar.")
    page.fill("#lmPoste", "Comptable")
    page.fill("#lmParcours", PARCOURS)
    page.get_by_text("Tes coordonnées pour l’en-tête").click()
    page.fill("#lmNom", "Awa Ndiaye")
    page.fill("#lmVille", "Thiès")
    page.fill("#lmTelephone", "77 000 00 00")
    page.get_by_role("button", name="Écrire ma lettre").click()
    page.get_by_role("heading", name="Ta lettre est prête").wait_for()
    # Seuls le type, le poste, l'offre et le parcours partent : jamais le nom ni le téléphone.
    assert envois == [{"type": "offre", "poste": "Comptable", "offre": "Société Exemple recrute un comptable à Dakar.",
                       "parcours": PARCOURS}]
    texte = page.locator("#lmTexte").inner_text()
    for morceau in ("Awa Ndiaye\nThiès\n77 000 00 00", "Société Exemple", "Thiès, le ", "Objet : candidature au poste de comptable",
                    "Madame, Monsieur,", "Votre annonce pour un poste de comptable",
                    "Je vous prie d’agréer, Madame, Monsieur, l’expression de mes salutations distinguées."):
        assert morceau in texte, morceau
    assert texte.rstrip().endswith("Awa Ndiaye")
    # Le texte de l'IA reste du texte : aucune balise créée, aucun script lancé.
    assert "<img src=x onerror=window.piege=1>" in texte
    assert page.evaluate("document.querySelectorAll('#cvLettre img').length === 0 && !window.piege")
    assert page.get_by_text("Depuis quand es-tu disponible ?").is_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    # Correction dans la lettre, puis PDF.
    page.locator("#lmTexte").click()
    page.keyboard.press("Control+End")
    page.keyboard.type(" Sow")
    assert page.locator("#lmTexte").inner_text().rstrip().endswith("Awa Ndiaye Sow")
    page.get_by_role("button", name="Télécharger en PDF").click()
    assert page.evaluate("window.__imprime") == 1
    # Rien n'est gardé dans le navigateur (alerte CodeQL de #738 : téléphone partagé, cybercafé) : après un
    # rechargement, ni la lettre ni les coordonnées ne reviennent.
    garde = page.evaluate("JSON.stringify([Object.entries(localStorage), Object.entries(sessionStorage)])")
    assert "Awa" not in garde and "77 000" not in garde and "Madame" not in garde, garde
    page.reload()
    assert page.locator("#lmResultat").is_hidden() and page.input_value("#lmNom") == "" and page.input_value("#lmTelephone") == ""
    assert page.errors == []


def test_apercu_pdf_lent_ne_perd_pas_la_lettre(page, base_url):
    envois = []
    ouvrir(page, base_url, envois)
    page.fill("#lmOffre", "Société Exemple recrute un comptable à Dakar.")
    page.fill("#lmParcours", PARCOURS)
    page.locator("#lmEcrire").click()
    lettre = page.locator("#lmTexte")
    lettre.wait_for()
    lettre.fill("Madame, Monsieur,\n\nJe vous propose ma candidature.\n\nAwa Diop")
    page.evaluate("document.fonts.ready.then(() => 1)")
    page.clock.install()
    page.locator("#lmPdf").click()
    actif = "document.body.classList.contains('imprime-lettre')"
    page.clock.fast_forward(2500)
    assert page.evaluate(actif)
    page.evaluate("document.getElementById('lmPdf').click()")
    assert page.evaluate("window.__imprime") == 1
    page.emulate_media(media="print")
    page.clock.fast_forward(2500)
    assert page.evaluate(actif)
    assert lettre.is_visible() and "Awa Diop" in lettre.inner_text()
    assert not page.locator("#lmPdf").is_visible()
    assert len(re.findall(rb"/Type\s*/Page(?!s)", page.pdf(prefer_css_page_size=True))) == 1
    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
    assert not page.evaluate(actif)
    page.emulate_media(media="screen")
    page.locator("#lmPdf").click()
    assert page.evaluate("window.__imprime") == 2
    page.keyboard.press("Tab")
    assert not page.evaluate(actif)
    assert len(envois) == 1 and not page.errors


def test_une_demande_d_emploi_sans_poste_ou_sans_parcours_n_appelle_pas_l_ia(page, base_url):
    envois = []
    ouvrir(page, base_url, envois)
    page.get_by_text("Demande d’emploi", exact=True).click()
    assert page.locator("#lmOffre").is_hidden() and page.locator("#lmEntreprise").is_visible()
    page.fill("#lmParcours", PARCOURS)
    page.get_by_role("button", name="Écrire ma lettre").click()
    assert page.get_by_text("Écris le poste que tu demandes.").is_visible()
    page.fill("#lmPoste", "Vendeuse")
    page.fill("#lmParcours", "")
    page.get_by_role("button", name="Mes études").click()
    page.get_by_role("button", name="Écrire ma lettre").click()
    assert page.get_by_text("Écris ton parcours en quelques phrases").is_visible()
    assert envois == []
    page.fill("#lmParcours", "Vendeuse deux ans dans la boutique de ma tante, caisse et conseil.")
    page.fill("#lmEntreprise", "Boutique Exemple")
    page.get_by_role("button", name="Écrire ma lettre").click()
    page.get_by_role("heading", name="Ta lettre est prête").wait_for()
    assert envois[0]["type"] == "spontanee" and envois[0]["entreprise"] == "Boutique Exemple" and "offre" not in envois[0]
    assert "Objet : demande d’emploi – vendeuse" in page.locator("#lmTexte").inner_text()
    assert page.errors == []


def test_le_cv_fait_sur_ce_telephone_remplit_le_parcours_et_les_coordonnees(page, base_url):
    envois = []
    ouvrir(page, base_url, envois, cv=CV)
    page.get_by_role("button", name="Utiliser mon CV").click()
    parcours = page.input_value("#lmParcours")
    assert "Expérience : Aide-comptable · Entreprise (Dakar, 2023 – 2026) : Saisie des factures ; Rapprochement bancaire" in parcours
    assert "Formation : BTS Comptabilité · École (2023)" in parcours and "Langues : Français, Wolof" in parcours
    assert page.input_value("#lmNom") == "Awa Ndiaye" and page.input_value("#lmPoste") == "Comptable"
    page.get_by_role("button", name="Écrire ma lettre").click()  # « Je réponds à une offre » sans offre : refusé
    assert envois == [] and page.get_by_text("Colle le texte de l’offre").is_visible()
    page.get_by_text("Demande d’emploi", exact=True).click()
    page.fill("#lmPoste", "Assistante comptable")
    page.get_by_role("button", name="Écrire ma lettre").click()
    page.get_by_role("heading", name="Ta lettre est prête").wait_for()
    # Objet en bon français : minuscule et « d’ » devant une voyelle ; coordonnées du CV dans l'en-tête, jamais envoyées.
    texte = page.locator("#lmTexte").inner_text()
    assert "Objet : demande d’emploi – assistante comptable" in texte and "Awa Ndiaye\nThiès\n77 000 00 00\nawa@exemple.sn" in texte
    assert "77 000" not in json.dumps(envois, ensure_ascii=False)
    assert page.errors == []


def test_mon_cv_et_la_lettre_se_renvoient_l_un_a_l_autre(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/lettre-de-motivation")
    assert page.locator('a[href="/cv"]').count() >= 1
    # Sans CV gardé sur ce téléphone, le bouton « Utiliser mon CV » n'apparaît pas.
    assert page.locator("#lmBlocCv").is_hidden()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert page.errors == []
