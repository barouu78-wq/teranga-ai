"""Mon CV dans un vrai navigateur (téléphone, 390 px) : « Go emploi » du 15 novembre 2026.

Le parcours part à /api/cv (réponse simulée ici), le CV revient dans un modèle, se corrige dans l'aperçu, reste dans
ce navigateur après un rechargement, et « Télécharger en PDF » lance l'impression. Le texte de l'IA n'est jamais
interprété comme du HTML.
"""

import json
import re

import pytest

CV = {
    "nom": "Awa Ndiaye", "titre": "Comptable", "ville": "Dakar", "telephone": "", "email": "",
    "profil": "Comptable avec trois ans d'expérience.",
    "experiences": [{"poste": "Aide-comptable", "employeur": "Entreprise", "lieu": "Dakar", "dates": "2023 – 2026",
                     "taches": ["Saisie des factures", "<img src=x onerror=window.piege=1>"]}],
    "formations": [{"diplome": "BTS Comptabilité", "etablissement": "École", "dates": "2023"}],
    "competences": ["Sage", "Excel"], "langues": ["Français", "Wolof"],
    "lettre": "Madame, Monsieur,\n\nJe souhaite rejoindre votre équipe.", "a_verifier": ["Préciser le nom de l'école"],
    "manque": ["Permis B"], "alerte": "",
}


def ouvrir(page, base_url, envois):
    def repondre(route):
        envois.append(json.loads(route.request.post_data or "{}"))
        route.fulfill(body=json.dumps({"cv": CV}), content_type="application/json")

    page.set_viewport_size({"width": 390, "height": 844})
    page.route(f"{base_url}/api/cv", repondre)
    page.add_init_script("window.__imprime = 0; window.print = () => { window.__imprime += 1; };")
    page.goto(base_url + "/cv")


def test_corriger_nom_coordonnees_et_dates_sans_recreer_le_cv(page, base_url):
    envois = []
    ouvrir(page, base_url, envois)
    cv = dict(CV, telephone="77 000 00 00", email="awa@example.org")
    page.evaluate("cv => localStorage.setItem('teranga-cv', JSON.stringify({cv, modele:'signature'}))", cv)
    page.reload()
    feuille = page.locator("#cvFeuille")
    feuille.locator(".cv-nom").fill("Mariama Fall")
    assert feuille.locator(".cv-mono").inner_text() == "MF"
    assert feuille.locator(".cv-nom").evaluate("el => el === document.activeElement")
    corrections = {
        "telephone": "77 000 00 01", "ville": "Thiès", "email": "mf@example.org",
        "experiences.0.dates": "2022 – 2025", "experiences.0.lieu": "Mbour", "formations.0.dates": "2021",
    }
    for champ, texte in corrections.items():
        feuille.locator(f'[data-champ="{champ}"]').fill(texte, timeout=3000)
    page.get_by_role("button", name="Moderne", exact=True).click()
    page.reload()
    assert feuille.locator(".cv-mono").inner_text() == "MF"
    for champ, texte in corrections.items():
        assert feuille.locator(f'[data-champ="{champ}"]').text_content() == texte
    assert feuille.locator(".cv-contact svg").count() == 3
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    # Effacer une information ne doit laisser ni icône ni séparateur isolé dans le PDF.
    feuille.locator('[data-champ="telephone"]').fill("")
    feuille.locator('[data-champ="experiences.0.lieu"]').fill("")
    page.locator("#cvPdf").click()
    assert feuille.locator(".cv-contact svg").count() == 2
    assert feuille.locator(".cv-quand").first.text_content() == "2022 – 2025"
    assert not envois and not page.errors


def test_comparer_les_modeles_puis_garder_ses_corrections(page, base_url):
    envois = []
    ouvrir(page, base_url, envois)
    choix = page.locator("#cvApercuModele")
    assert page.locator("#cvApercuModele option[value]:not([value=''])").count() == 15
    choix.select_option("campus", timeout=2500)
    assert page.locator("#cvExempleFeuille.campus").is_visible()
    page.locator("#cvAgrandir").click()
    assert page.locator("#cvAgrandir").get_attribute("aria-expanded") == "true"
    assert not envois and not page.evaluate("localStorage.getItem('teranga-cv')")
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.locator("#cvFeuille.campus").wait_for(timeout=5000)
    titres = page.locator("#cvFeuille .cv-rubrique").all_text_contents()
    assert titres.index("Formation") < titres.index("Expérience")
    page.locator("#cvFeuille .cv-nom").fill("Awa Diop")
    for modele in ("parcours", "signature", "campus"):
        page.locator(f'.cv-modele[data-modele="{modele}"]').click()
        assert page.locator("#cvFeuille .cv-nom").inner_text() == "Awa Diop"
        assert page.locator("#cvLettre").get_attribute("data-style") == modele
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.evaluate("document.body.classList.add('imprime-cv')")
        assert pages_pdf(page) == 1
        page.evaluate("document.body.classList.remove('imprime-cv')")
    page.reload()
    assert page.locator("#cvFeuille.campus .cv-nom").inner_text() == "Awa Diop"
    assert len(envois) == 1 and not page.errors


def test_un_parcours_devient_un_cv_modifiable_garde_sur_le_telephone(page, base_url):
    envois = []
    ouvrir(page, base_url, envois)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.fill("#cvPoste", "Comptable")
    page.fill("#cvOffre", "Recrute comptable, permis B souhaité.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    assert envois[-1] == {"poste": "Comptable", "offre": "Recrute comptable, permis B souhaité.",
                          "parcours": "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar."}
    feuille = page.locator("#cvFeuille")
    assert feuille.get_by_text("Awa Ndiaye").is_visible() and feuille.get_by_text("Saisie des factures").is_visible()
    # Le texte de l'IA reste du texte : aucune balise créée, aucun script lancé.
    assert feuille.get_by_text("<img src=x onerror=window.piege=1>").is_visible()
    assert page.evaluate("document.querySelectorAll('#cvFeuille img').length === 0 && !window.piege")
    assert page.get_by_text("Permis B").is_visible() and page.locator("#cvLettre").get_by_text("Je souhaite rejoindre").is_visible()
    # Modèle Moderne, puis correction dans l'aperçu.
    page.get_by_role("button", name="Moderne").click()
    assert "moderne" in feuille.get_attribute("class")
    nom = feuille.get_by_text("Awa Ndiaye")
    nom.click()
    page.keyboard.press("End")
    page.keyboard.type(" Sow")
    page.get_by_role("button", name="Télécharger en PDF").click()
    assert page.evaluate("window.__imprime") == 1
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    # Rechargé : le CV corrigé et le modèle reviennent, sans nouvel appel.
    page.reload()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    assert page.locator("#cvFeuille").get_by_text("Awa Ndiaye Sow").is_visible()
    assert "moderne" in page.locator("#cvFeuille").get_attribute("class")
    assert len(envois) == 1


def test_un_cv_en_pdf_part_avec_le_poste_et_recommencer_efface_tout(page, base_url):
    envois = []
    ouvrir(page, base_url, envois)
    page.get_by_text("J’ai déjà un CV").click()  # le départ par défaut est le parcours depuis le 23 novembre 2026
    page.set_input_files("#cvFichier", files=[{"name": "mon-cv.pdf", "mimeType": "application/pdf",
                                               "buffer": b"%PDF-1.4\n%%EOF\n"}])
    page.get_by_text("Fichier prêt : mon-cv.pdf").wait_for()
    page.fill("#cvPoste", "Comptable")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    assert envois[-1]["fichier"]["nom"] == "mon-cv.pdf" and envois[-1]["fichier"]["type"] == "application/pdf"
    page.get_by_role("button", name="Recommencer").click()
    assert page.locator("#cvResultat").is_hidden() and page.locator("#cvForm").is_visible()
    page.reload()
    assert page.locator("#cvResultat").is_hidden()


@pytest.mark.parametrize("echec", [False, True])
def test_seul_le_dernier_fichier_choisi_peut_partir(page, base_url, echec):
    envois = []
    ouvrir(page, base_url, envois)
    page.get_by_text("J’ai déjà un CV").click()
    # La première lecture finit après la seconde, avec ou sans erreur.
    page.evaluate("""() => {
      const lire = FileReader.prototype.readAsDataURL;
      FileReader.prototype.readAsDataURL = function(blob) {
        if (blob.name === 'ancien.pdf') {
          window.finLecture = erreur => {
            if (erreur) this.onerror();
            else { Object.defineProperty(this, 'result', {value:'data:application/pdf;base64,QQ=='}); this.onload(); }
          };
        } else lire.call(this, blob);
      };
    }""")
    for nom in ("ancien.pdf", "nouveau.pdf"):
        page.set_input_files("#cvFichier", {"name": nom, "mimeType": "application/pdf", "buffer": b"B"})
    page.get_by_text("Fichier prêt : nouveau.pdf").wait_for()
    page.evaluate("erreur => window.finLecture(erreur)", echec)
    assert page.locator("#cvFichier").evaluate("el => el.files[0]?.name") == "nouveau.pdf"
    assert page.locator("#cvFichierEtat").inner_text() == "Fichier prêt : nouveau.pdf"
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    assert [e["fichier"] for e in envois] == [{"nom": "nouveau.pdf", "type": "application/pdf", "donnees": "Qg=="}]
    assert not page.errors


def test_echec_du_stockage_signale_sans_perdre_le_pdf(page, base_url):
    envois = []
    ouvrir(page, base_url, envois)
    page.evaluate("""() => {
      for (const methode of ['setItem', 'removeItem']) {
        const original = Storage.prototype[methode];
        Storage.prototype[methode] = function(cle, ...args) {
          if (cle === 'teranga-cv' && window.bloquer === methode) throw new DOMException('quota', 'QuotaExceededError');
          return original.call(this, cle, ...args);
        };
      }
      window.bloquer='setItem';
    }""")
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.locator("#cvFeuille").wait_for()
    alerte = page.locator("#cvStockage")
    assert alerte.is_visible() and alerte.get_attribute("role") == "alert"
    assert "deux PDF" in alerte.inner_text()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator("#cvPdf").click()
    assert page.evaluate("window.__imprime") == 1
    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
    page.locator("#cvLettre [data-champ]").fill("Madame, Monsieur, je vous propose ma candidature.")
    rappel = page.locator("#cvStockageLettre")
    assert rappel.is_visible() and "PDF" in rappel.inner_text()
    page.locator("#cvLettrePdf").click()
    assert page.evaluate("window.__imprime") == 2
    page.emulate_media(media="print")
    assert page.locator("#cvLettre").is_visible() and not rappel.is_visible()
    assert not page.locator("#cvFeuille").is_visible() and pages_pdf(page) == 1
    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
    page.emulate_media(media="screen")
    page.evaluate("window.bloquer = 'removeItem'")
    page.locator("#cvFeuille .cv-nom").fill("Awa Diop")
    assert alerte.is_hidden() and rappel.is_hidden()
    assert page.evaluate("JSON.parse(localStorage.getItem('teranga-cv')).cv.nom") == "Awa Diop"
    page.locator("#cvRecommencer").click()
    assert page.locator("#cvForm").is_visible()
    assert "effacement" in page.locator("#cvErreur").inner_text()
    assert not page.errors


def test_sans_cv_ni_parcours_rien_ne_part(page, base_url):
    envois = []
    ouvrir(page, base_url, envois)
    page.get_by_role("button", name="Créer mon CV").click()  # départ par défaut : le parcours
    page.locator("#cvErreur").get_by_text("Écris une ou deux phrases : tes études, puis un travail").wait_for()
    page.get_by_text("J’ai déjà un CV").click()
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_text("Choisis ton CV : PDF, Word ou photo.").wait_for()
    assert envois == []


def test_les_modeles_a_colonne_passent_sur_deux_colonnes_sur_grand_ecran(page, base_url):
    # La largeur se lit sur le bloc qui contient la feuille : une requête de conteneur ne s'applique jamais à
    # l'élément conteneur lui-même (défaut vu le 15 novembre 2026, colonnes seulement en PDF).
    envois = []
    ouvrir(page, base_url, envois)
    page.set_viewport_size({"width": 1100, "height": 900})
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    colonnes = "getComputedStyle(document.getElementById('cvFeuille')).gridTemplateColumns.split(' ').length"
    for nom, attendu in (("Moderne", 2), ("Océan", 2), ("Élégant", 2), ("Sahel", 2), ("Sobre", 1), ("Créatif", 1),
                         ("Passe-partout", 1), ("Compact", 1)):
        page.get_by_role("button", name=nom, exact=True).click()
        assert page.evaluate(colonnes) == attendu, nom
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_role("button", name="Moderne", exact=True).click()
    assert page.evaluate(colonnes) == 1


LONG = dict(
    CV, nom="Fatou Diop", titre="Vendeuse", ville="Mbour",
    profil=("Vendeuse avec une licence en gestion administrative. A tenu seule un commerce de tissus : accueil et "
            "conseil des clients, suivi des stocks, approvisionnement auprès des fournisseurs et organisation des ventes. "
            "Utilise Word, Excel et Photoshop au quotidien."),
    experiences=[
        {"poste": "Gérante", "employeur": "Commerce de tissus", "lieu": "Mbour", "dates": "2023 – 2024",
         "taches": ["Accueillait et conseillait les clients.", "Organisait les ventes et les promotions du marché.",
                    "Suivait les stocks et préparait les commandes.", "Assurait l'approvisionnement auprès des fournisseurs.",
                    "Gérait l'administration et les finances de l'activité.", "Tenait le cahier des ventes chaque soir."]},
        {"poste": "Stagiaire, secrétariat général", "employeur": "Mairie", "lieu": "Mbour", "dates": "Mars – juin 2022",
         "taches": ["Élaborait les bordereaux administratifs.", "Traitait les ordres de recettes.",
                    "Soumettait les dossiers pour signature et en assurait le suivi.",
                    "Vérifiait et mettait en conformité les documents après signature.",
                    "Classait et archivait les dossiers du service.", "Accueillait et orientait les usagers."]},
        {"poste": "Vendeuse saisonnière", "employeur": "Boutique de prêt-à-porter", "lieu": "Dakar", "dates": "2021",
         "taches": ["Conseillait la clientèle en rayon.", "Tenait la caisse et les encaissements.",
                    "Mettait en place les vitrines."]},
        {"poste": "Animatrice bénévole", "employeur": "Association de quartier", "lieu": "Mbour", "dates": "2018 – 2020",
         "taches": ["Organisait les activités des jeunes le samedi.", "Tenait la liste des inscrits.",
                    "Préparait les réunions mensuelles."]},
    ],
    formations=[
        {"diplome": "Licence en gestion administrative des entreprises et collectivités locales",
         "etablissement": "Université", "dates": "2019 – 2022"},
        {"diplome": "Baccalauréat L", "etablissement": "Lycée", "dates": "2017 – 2018"},
        {"diplome": "BFEM", "etablissement": "Collège", "dates": "2014"},
    ],
    competences=["Accueil, conseil et relation clientèle", "Suivi des stocks et approvisionnement",
                 "Organisation des ventes", "Word : courriers et rapports", "Excel : tableaux et formules",
                 "Photoshop : supports de communication"],
    langues=["Français", "Wolof", "Anglais (notions)"],
)


def pages_pdf(page):
    # Pages du PDF que Chromium imprimerait (format et marges de la règle @page du site).
    return len(re.findall(rb"/Type\s*/Page(?!s)", page.pdf(prefer_css_page_size=True, print_background=True)))


def test_un_cv_un_peu_long_tient_sur_une_page_a4(page, base_url):
    # Vu le 15 novembre 2026 sur le PDF du propriétaire (modèle Élégant) : une seule ligne de formation passait en
    # page 2, avec un morceau de la colonne. Le CV est réduit juste assez, au moment du PDF, pour tenir sur une page.
    page.set_viewport_size({"width": 390, "height": 844})
    page.route(f"{base_url}/api/cv", lambda route: route.fulfill(body=json.dumps({"cv": LONG}), content_type="application/json"))
    page.add_init_script("window.print = () => { window.__echelle = getComputedStyle(document.getElementById('cvFeuille'))"
                         ".getPropertyValue('--cv-echelle').trim(); };")
    page.goto(base_url + "/cv")
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "Licence en gestion, gérante d'un commerce de tissus à Mbour, stage à la mairie.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    page.get_by_role("button", name="Élégant", exact=True).click()
    page.get_by_role("button", name="Télécharger en PDF").click()
    echelle = page.evaluate("window.__echelle")
    assert echelle and 0.6 <= float(echelle) < 1  # cible 90 % de la page (marge Safari, 24 novembre 2026)
    # Simuler aussi la fermeture de l'aperçu, puis rétablir le mode impression pour le PDF.
    # Import ici : le job pytest du CI n'installe pas Playwright, il doit pouvoir lire ce fichier et l'ignorer.
    from playwright.sync_api import expect

    expect(page.locator("body")).to_have_class(re.compile("imprime-cv"))
    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
    expect(page.locator("body")).not_to_have_class(re.compile("imprime-cv"))
    page.emulate_media(media="print")
    page.evaluate("document.body.classList.add('imprime-cv')")
    assert pages_pdf(page) == 2  # sans réduction, le CV déborde bien
    page.evaluate(f"document.getElementById('cvFeuille').style.setProperty('--cv-echelle', '{echelle}')")
    assert pages_pdf(page) == 1


# CV du propriétaire (24 novembre 2026, modèle Océan) : 5 expériences et 12 compétences sortaient sur 2 pages, une date
# en bas de la page 1 et son poste en haut de la page 2. Réduire jusqu'à 70 % le fait tenir sur une page.
PLUS_LONG = dict(LONG, experiences=LONG["experiences"] + [
    {"poste": "Stagiaire en maintenance", "employeur": "Collège", "lieu": "Thiès", "dates": "Octobre 2014",
     "taches": ["Contrôlait les structures et les réseaux.", "Remplaçait l'appareillage défectueux.",
                "Rangeait l'atelier.", "Tenait le registre des interventions."]},
], competences=LONG["competences"] + ["Gestion des stocks et inventaires", "Préparation de commandes",
                                      "Contrôle des prix et des promotions", "PowerPoint", "AutoCAD", "Permis B (en cours)"])


def test_un_cv_tres_long_tient_aussi_sur_une_page(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.route(f"{base_url}/api/cv",
               lambda route: route.fulfill(body=json.dumps({"cv": PLUS_LONG}), content_type="application/json"))
    page.add_init_script("window.print = () => { window.__echelle = getComputedStyle(document.getElementById('cvFeuille'))"
                         ".getPropertyValue('--cv-echelle').trim(); };")
    page.goto(base_url + "/cv")
    page.fill("#cvParcours", "BTS management commercial, quatre ans en rayon, intérim de conseiller de vente.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    page.get_by_role("button", name="Océan", exact=True).click()
    page.get_by_role("button", name="Télécharger en PDF").click()
    echelle = page.evaluate("window.__echelle")
    assert echelle and 0.6 <= float(echelle) < 0.8, echelle
    from playwright.sync_api import expect

    # Certains navigateurs ne signalent pas la fermeture de l'aperçu.
    expect(page.locator("body")).to_have_class(re.compile("imprime-cv"))
    page.keyboard.press("Tab")
    expect(page.locator("body")).not_to_have_class(re.compile("imprime-cv"))
    page.emulate_media(media="print")
    page.evaluate("document.body.classList.add('imprime-cv')")
    page.evaluate(f"document.getElementById('cvFeuille').style.setProperty('--cv-echelle', '{echelle}')")
    assert pages_pdf(page) == 1


def test_le_pdf_garde_une_marge_pour_safari(page, base_url):
    """iPhone du propriétaire (24 novembre 2026, modèle Moderne) : même réduit, le CV débordait de quelques lignes en
    page 2 (Safari n'imprime pas exactement comme Chromium). Le CV réduit doit tenir dans 90 % de la hauteur A4."""
    page.set_viewport_size({"width": 390, "height": 844})
    page.route(f"{base_url}/api/cv",
               lambda route: route.fulfill(body=json.dumps({"cv": PLUS_LONG}), content_type="application/json"))
    page.add_init_script("window.print = () => { window.__echelle = getComputedStyle(document.getElementById('cvFeuille'))"
                         ".getPropertyValue('--cv-echelle').trim(); };")
    page.goto(base_url + "/cv")
    page.fill("#cvParcours", "BTS management commercial, quatre ans en rayon, intérim de conseiller de vente.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    page.get_by_role("button", name="Moderne", exact=True).click()
    page.get_by_role("button", name="Télécharger en PDF").click()
    echelle = float(page.evaluate("window.__echelle") or 1)
    hauteur = page.evaluate("""(z) => {
        const boite = document.createElement('div'); boite.className = 'cv-resultat';
        boite.style.cssText = 'position:absolute;left:-10000px;top:0;width:688px;margin:0';
        const copie = document.getElementById('cvFeuille').cloneNode(true); copie.removeAttribute('id');
        copie.style.zoom = z; boite.appendChild(copie); document.body.appendChild(boite);
        const h = boite.getBoundingClientRect().height; boite.remove(); return h; }""", echelle)
    assert hauteur <= 900, (echelle, hauteur)


# CV du propriétaire (20 décembre 2026, modèle Moderne, iPhone) : réduit à 70 %, il prenait 880 px sur ~1 017 et la
# rubrique Formation, qui ne se coupe pas, partait entière en page 2 avec un morceau de la colonne. Coordonnées fictives.
CV_IPHONE = dict(
    CV, nom="Prénom NOM", titre="Vendeur", ville="Mantes-la-Ville",
    profil=("Vendeur en formation BTS Management commercial opérationnel en alternance (2023-2025). Plus de cinq ans en "
            "libre-service chez Action, après des missions intérim comme conseiller à la vente chez LIDL. Accueille, "
            "conseille et fidélise les clients, tient les rayons et gère les stocks."),
    experiences=[
        {"poste": "Conseiller à la vente (10 missions d'intérim)", "employeur": "LIDL, via ADECCO",
         "lieu": "Mantes-la-Jolie (78), sur différents sites du département", "dates": "Depuis juin 2017",
         "taches": ["Accueillait la clientèle et travaillait à la fidélisation des clients.",
                    "Mettait les produits en rayon et valorisait les têtes de gondoles.",
                    "Réceptionnait les marchandises et vérifiait les arrivages.",
                    "Préparait les commandes, gérait les stocks et rangeait les produits.",
                    "Travaillait dans une équipe de 7 salariés."]},
        {"poste": "Employé libre-service", "employeur": "Action", "lieu": "", "dates": "Mars 2019 – 2023",
         "taches": ["Mettait en rayon, respectait l'emplacement des produits et étiquetait les ruptures.",
                    "Accompagnait et conseillait les clients.", "Passait les commandes et assurait le réapprovisionnement.",
                    "Réalisait les inventaires mensuels.", "Préparait les commandes clients.",
                    "Vérifiait les prix et les promotions en cours."]},
        {"poste": "Alternant, BTS Management commercial opérationnel", "employeur": "Entreprise", "lieu": "",
         "dates": "2023 – 2025", "taches": []},
        {"poste": "Stagiaire électrotechnicien (6 semaines)", "employeur": "Entreprise", "lieu": "Limay (78)",
         "dates": "Oct 2015",
         "taches": ["Entretenait, dépannait et réparait des installations, au sein d'une équipe de techniciens.",
                    "Installait des canalisations électriques et posait des réseaux de câbles.",
                    "Raccordait des équipements industriels et informatiques.", "Effectuait les essais et les réglages."]},
        {"poste": "Stagiaire électricien", "employeur": "Entreprise", "lieu": "Magnanville (78)", "dates": "Oct 2014",
         "taches": ["Posait des appareillages.", "Tirait des câbles.", "Contrôlait les installations."]},
    ],
    formations=[
        {"diplome": "BTS Management commercial opérationnel (alternance)", "etablissement": "CFA", "dates": "2023 – 2025"},
        {"diplome": "Bac Pro ELEEC (Électrotechnique, Énergie, Équipements Communicants)",
         "etablissement": "Lycée, Les Mureaux (78)", "dates": "2015 – 2017"},
        {"diplome": "BEP", "etablissement": "Lycée, Les Mureaux (78)", "dates": "2014 – 2015"},
        {"diplome": "CAP Maintenance de bâtiments de collectivités (MBC)", "etablissement": "Lycée (78)",
         "dates": "2010 – 2014"},
    ],
    competences=["Accueil et conseil client", "Fidélisation de la clientèle", "Mise en rayon et valorisation des produits",
                 "Gestion des stocks et inventaires", "Préparation de commandes", "Contrôle des prix et des promotions",
                 "Word", "Excel", "PowerPoint", "AutoCAD"],
    langues=["Français", "Pulaar", "Anglais : correct"],
)


def test_un_cv_d_iphone_garde_une_marge_de_20_pour_cent(page, base_url):
    """Safari sur iPhone imprime plus long que Chromium : le CV réduit vise environ 80 % de la hauteur utile A4."""
    page.set_viewport_size({"width": 390, "height": 844})
    page.add_init_script("localStorage.setItem('teranga-cv', %s);"
                         "window.print = () => { window.__echelle = getComputedStyle(document.getElementById('cvFeuille'))"
                         ".getPropertyValue('--cv-echelle').trim(); };"
                         % json.dumps(json.dumps({"cv": CV_IPHONE, "modele": "moderne"})))
    page.goto(base_url + "/cv")
    page.get_by_role("button", name="Télécharger en PDF").click()
    page.wait_for_function("window.__echelle !== undefined")
    echelle = float(page.evaluate("window.__echelle") or 1)
    hauteur = page.evaluate("""(z) => {
        const boite = document.createElement('div'); boite.className = 'cv-resultat';
        boite.style.cssText = 'position:absolute;left:-10000px;top:0;width:688px;margin:0';
        const copie = document.getElementById('cvFeuille').cloneNode(true); copie.removeAttribute('id');
        copie.style.zoom = z; boite.appendChild(copie); document.body.appendChild(boite);
        const h = boite.getBoundingClientRect().height; boite.remove(); return h; }""", echelle)
    assert 0.6 <= echelle < 1 and hauteur <= 820, (echelle, hauteur)


def test_cv_long_compact_par_defaut_ou_modele_choisi(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.route(f"{base_url}/api/cv", lambda route: route.fulfill(json={"cv": CV_IPHONE}))
    page.goto(base_url + "/cv")
    for choix in ("compact", "moderne"):
        if choix == "moderne":
            page.locator("#cvRecommencer").click()
            page.select_option("#cvApercuModele", choix)
        page.fill("#cvParcours", "Vendeur en alternance, expérience en magasin et BTS commerce.")
        page.locator("#cvCreer").click()
        feuille = page.locator("#cvFeuille")
        feuille.wait_for()
        assert choix in feuille.get_attribute("class").split()
        assert page.locator('.cv-modele[aria-pressed="true"]').get_attribute("data-modele") == choix
        assert feuille.locator(".cv-bloc").count() == 9
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.reload()
        assert choix in feuille.get_attribute("class").split()
    # Un ancien CV avec le modèle Moderne peut passer à Compact sans relancer la création.
    compact = page.get_by_role("button", name="Compact", exact=True)
    assert compact.bounding_box()["x"] + compact.bounding_box()["width"] <= 390
    compact.click()
    assert "compact" in feuille.get_attribute("class").split()
    assert not page.errors


@pytest.mark.parametrize("modele", ["moderne", "compact"])
def test_pdf_moderne_iphone_sans_animation_ni_coupure(page, base_url, modele):
    """Le réglage de mouvement réduit ne doit pas retarder la mesure ni la mise à l’échelle."""
    page.set_viewport_size({"width": 390, "height": 844})
    page.emulate_media(reduced_motion="reduce")
    cv = dict(CV_IPHONE, telephone="77 000 00 00", email="vendeur@example.org")
    page.add_init_script(f"localStorage.setItem('teranga-cv', {json.dumps(json.dumps({'cv': cv, 'modele': modele}))});"
                         "window.__impressions = 0; window.print = () => { window.__impressions++;"
                         "window.__zoomCV = cvFeuille.style.getPropertyValue('--cv-echelle'); };")
    page.goto(base_url + "/cv")
    page.evaluate("document.fonts.ready.then(() => 1)")
    page.clock.install()
    page.locator("#cvPdf").click()
    # Le navigateur peut tarder à signaler le début de l'impression.
    page.clock.fast_forward(2500)
    assert page.evaluate("document.body.classList.contains('imprime-cv')")
    page.evaluate("document.getElementById('cvPdf').click()")
    assert page.evaluate("window.__impressions") == 1
    zoom = float(page.evaluate("window.__zoomCV"))
    assert 0.6 <= zoom < 1
    page.emulate_media(media="print")
    page.set_viewport_size({"width": 635, "height": 1016})
    # Une prévisualisation peut rester ouverte longtemps, surtout sur mobile.
    page.clock.fast_forward(2500)
    feuille = page.locator("#cvFeuille")
    assert page.evaluate("document.body.classList.contains('imprime-cv')")
    assert feuille.evaluate("el => Number(getComputedStyle(el).zoom)") == zoom
    dernier = feuille.locator(".cv-bloc").last
    assert "CAP Maintenance" in dernier.inner_text()
    assert dernier.bounding_box()["y"] + dernier.bounding_box()["height"] <= 900
    assert pages_pdf(page) == 1
    page.evaluate("window.dispatchEvent(new Event('afterprint'))")
    assert not page.evaluate("document.body.classList.contains('imprime-cv')")
    assert not page.errors


def test_la_lettre_seule_sort_sur_une_page(page, base_url):
    # Le reste de la page, même invisible, ajoutait des pages blanches au PDF.
    envois = []
    ouvrir(page, base_url, envois)
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.fill("#cvOffre", "Recrute comptable, permis B souhaité.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    page.emulate_media(media="print")
    page.evaluate("document.body.classList.add('imprime-lettre')")
    assert pages_pdf(page) == 1


def test_un_cv_court_n_est_pas_reduit(page, base_url):
    envois = []
    ouvrir(page, base_url, envois)
    page.add_init_script("window.print = () => { window.__echelle = getComputedStyle(document.getElementById('cvFeuille'))"
                         ".getPropertyValue('--cv-echelle').trim(); };")
    page.reload()
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    page.get_by_role("button", name="Télécharger en PDF").click()
    assert page.evaluate("window.__echelle") in ("", "1")


def test_les_contacts_et_les_rubriques_portent_une_icone_decorative(page, base_url):
    # « Go icônes » du 18 novembre 2026 : icônes Lucide (licence ISC) dans l'en-tête et devant chaque rubrique,
    # dessinées par cv.js (aucun fichier ni script d'un autre site), ignorées par les lecteurs d'écran.
    page.route(f"{base_url}/api/cv", lambda r: r.fulfill(
        body=json.dumps({"cv": dict(CV, telephone="77 000 00 00", email="awa@exemple.sn")}), content_type="application/json"))
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/cv")
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    feuille = page.locator("#cvFeuille")
    contacts = feuille.locator(".cv-contact li")
    assert contacts.count() == 3
    for i, icone in enumerate(("ville", "telephone", "email")):
        assert contacts.nth(i).locator(f"svg.cv-ico[data-icone='{icone}'][aria-hidden='true']").count() == 1
    rubriques = feuille.locator(".cv-rubrique")
    assert rubriques.count() >= 4
    for i in range(rubriques.count()):
        assert rubriques.nth(i).locator("svg.cv-ico[aria-hidden='true']").count() == 1, rubriques.nth(i).inner_text()
    # Le texte reste lisible et copiable tel quel : l'icône n'ajoute aucun caractère.
    assert contacts.nth(1).inner_text().strip() == "77 000 00 00"
    page.get_by_role("button", name="Élégant", exact=True).click()
    assert feuille.locator(".cv-rubrique svg.cv-ico").count() == rubriques.count()


def test_l_exemple_de_cv_fini_mene_au_formulaire_et_s_efface_quand_mon_cv_est_pret(page, base_url):
    from playwright.sync_api import expect

    envois = []
    ouvrir(page, base_url, envois)
    exemple = page.locator("#cvExemple")
    assert exemple.get_by_text("personne fictive").is_visible()
    feuille = page.locator("#cvExempleFeuille")
    feuille.get_by_text("Assistante comptable").wait_for()
    # Même rendu que le vrai CV (icônes comprises), mais rien à modifier : ce n'est pas le CV de la personne.
    assert feuille.locator("svg.cv-ico").count() >= 5
    assert feuille.locator("[contenteditable]").count() == 0
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.get_by_role("link", name="Faire le mien").click()
    expect(page.locator("#cvForm")).to_be_in_viewport()
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    assert exemple.is_hidden()
    page.reload()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    assert exemple.is_hidden()
    page.get_by_role("button", name="Recommencer").click()
    assert exemple.is_visible()


def test_les_etapes_du_formulaire_sont_signalees_une_fois_chacune(page, base_url):
    """« Go 1 » du 23 novembre 2026 : savoir où les visiteurs s'arrêtent. Chaque étape part une seule fois par visite,
    sans rien de ce que la personne écrit dans l'adresse."""
    envois, etapes = [], []
    page.on("request", lambda req: etapes.append(req.url.split("/cv/etape/", 1)[1]) if "/cv/etape/" in req.url else None)
    ouvrir(page, base_url, envois)
    page.get_by_role("link", name="Faire le mien").click()
    page.get_by_text("J’ai déjà un CV").click()
    with page.expect_file_chooser():
        page.get_by_role("button", name="Créer mon CV").click()  # sans fichier : refusé, le choix du fichier s'ouvre
    page.get_by_text("Choisis ton CV : PDF, Word ou photo.").wait_for()
    with page.expect_file_chooser():
        page.get_by_role("button", name="Créer mon CV").click()  # deuxième refus : pas de nouveau signal
    page.set_input_files("#cvFichier", files=[{"name": "cv.txt", "mimeType": "text/plain", "buffer": b"texte"}])
    page.get_by_text("Ce type de fichier n’est pas accepté").wait_for()
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "Trop court")
    page.get_by_role("button", name="Créer mon CV").click()
    page.locator("#cvErreur").get_by_text("Écris une ou deux phrases : tes études, puis un travail").wait_for()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    page.wait_for_timeout(300)  # les signaux partent sans attendre de réponse
    assert sorted(etapes) == sorted(["faire-le-mien", "debut", "refus-fichier", "fichier-refuse", "refus-parcours",
                                     "envoi"]), etapes
    assert len(envois) == 1


def test_envoyer_a_un_ami_est_compte_une_fois_sans_rien_du_cv(page, base_url):
    """« Go parrainage » du 24 novembre 2026 : savoir si quelqu'un partage. Le clic sur « Envoyer à un ami sur
    WhatsApp » compte l'étape « partage » une fois par visite ; WhatsApp ne reçoit que l'adresse de /cv."""
    envois, etapes = [], []
    page.on("request", lambda req: etapes.append(req.url.split("/cv/etape/", 1)[1]) if "/cv/etape/" in req.url else None)
    page.context.route("https://wa.me/**", lambda route: route.fulfill(body="ok"))
    ouvrir(page, base_url, envois)
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    for _ in range(2):
        with page.context.expect_page() as onglet:
            page.get_by_role("link", name="Envoyer à un ami sur WhatsApp").click()
        assert "Ndiaye" not in onglet.value.url and "comptabilit" not in onglet.value.url
        onglet.value.close()
    page.wait_for_timeout(300)  # le signal part sans attendre de réponse
    assert etapes.count("partage") == 1, etapes


def test_sans_cv_le_nom_et_trois_lignes_suffisent(page, base_url):
    """Départ par défaut (« Go 1 » du 23 novembre 2026) : pas de fichier à chercher. Le nom part en tête du parcours."""
    envois = []
    ouvrir(page, base_url, envois)
    assert page.locator("#cvParcours").is_visible() and page.locator("#cvNom").is_visible()
    assert page.locator("#cvBlocFichier").is_hidden()
    page.fill("#cvNom", "Awa Ndiaye")
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.fill("#cvPoste", "Comptable")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    assert envois[-1]["parcours"] == "Nom : Awa Ndiaye\nBTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar."
    # Recommencer revient au départ par défaut, nom compris.
    page.get_by_role("button", name="Recommencer").click()
    assert page.locator("#cvParcours").is_visible() and page.locator("#cvBlocFichier").is_hidden()
    assert page.input_value("#cvNom") == ""


def test_cliquer_creer_sans_toucher_un_champ_n_est_pas_un_debut(page, base_url):
    """Relecture Codex (#644) : « debut » veut dire « premier champ touché » ; le clic sur « Créer mon CV » seul n'en
    est pas un."""
    envois, etapes = [], []
    page.on("request", lambda req: etapes.append(req.url.split("/cv/etape/", 1)[1]) if "/cv/etape/" in req.url else None)
    ouvrir(page, base_url, envois)
    page.get_by_role("button", name="Créer mon CV").click()
    page.locator("#cvErreur").wait_for()
    page.wait_for_timeout(300)
    assert "debut" not in etapes, etapes
    page.get_by_text("Je n’ai pas de CV").click()
    page.wait_for_timeout(300)
    assert etapes.count("debut") == 1, etapes


def test_le_bouton_du_formulaire_reste_visible_au_dessus_du_bandeau_des_cookies(page, base_url, monkeypatch):
    """Constat du 23 novembre 2026 : sur téléphone, le visiteur venu d'une annonce voyait le bandeau « Cookies
    publicitaires » recouvrir « Faire le mien », placé sous l'exemple. Un bouton sous le titre reste visible."""
    import app as app_module
    from services.google_ads_tag import google_ads_config

    monkeypatch.setitem(app_module.app.config, "GOOGLE_ADS", google_ads_config("AW-18578242897"))
    page.route("https://www.googletagmanager.com/**", lambda route: route.fulfill(content_type="text/javascript", body=""))
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/cv")
    bandeau = page.locator(".teranga-ads-consent-panel")
    bandeau.wait_for()
    bouton = page.locator(".cv-hero a[href='#cvForm']")
    haut_bandeau = bandeau.bounding_box()["y"]
    boite = bouton.bounding_box()
    assert boite["y"] + boite["height"] <= haut_bandeau
    bouton.click()
    assert page.evaluate("location.hash") == "#cvForm"
    assert page.errors == []


def test_le_bouton_du_titre_disparait_avec_le_formulaire_et_revient_avec_recommencer(page, base_url):
    """Relecture Codex (#653) : un CV gardé sur le téléphone cache le formulaire ; le bouton du titre, qui y mène,
    doit disparaître aussi au lieu de rester sans effet, puis revenir avec « Recommencer »."""
    envois = []
    ouvrir(page, base_url, envois)
    bouton = page.locator(".cv-hero a[href='#cvForm']")
    assert bouton.is_visible()
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    assert not bouton.is_visible()
    page.reload()  # CV restauré depuis le téléphone
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    assert not bouton.is_visible()
    page.get_by_role("button", name="Recommencer").click()
    assert bouton.is_visible()
    assert page.errors == []


TITRES = """() => [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')]
  .filter(h => h.getBoundingClientRect().height > 0).map(h => +h.tagName[1])"""


def test_les_titres_du_cv_ne_sautent_pas_de_niveau(page, base_url):
    """Audit d'accessibilité du 23 novembre 2026 : les rubriques du CV (Profil, Expérience…) étaient des h4 sous un
    h2, un saut de niveau qui gêne la navigation au lecteur d'écran. Vrai pour l'exemple et pour le CV créé."""
    envois = []
    ouvrir(page, base_url, envois)
    def sans_saut():
        niveaux = page.evaluate(TITRES)
        assert niveaux.count(1) == 1
        assert all(b <= a + 1 for a, b in zip(niveaux, niveaux[1:])), niveaux

    sans_saut()  # exemple de CV
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    sans_saut()  # CV créé
    # Les rubriques gardent leur style de CV (12 px), pas celui des titres « À vérifier » (17 px).
    tailles = page.evaluate("""() => [...document.querySelectorAll('#cvFeuille .cv-rubrique')]
      .map(h => getComputedStyle(h).fontSize)""")
    assert tailles and set(tailles) == {"12px"}, tailles
    assert page.errors == []


def test_le_resultat_reste_court_et_le_pdf_toujours_a_portee(page, base_url):
    """Remarque du propriétaire (24 novembre 2026, iPhone) : « La page est longue... ». Les modèles tiennent sur une
    ligne qui défile, et « Télécharger en PDF » reste visible pendant qu'on lit le CV."""
    ouvrir(page, base_url, [])
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    modeles = page.locator(".cv-modeles").bounding_box()
    assert modeles["height"] < 64, modeles  # une seule ligne de boutons (44 px)
    page.get_by_role("button", name="Élégant").scroll_into_view_if_needed()
    page.get_by_role("button", name="Élégant").click()
    assert "elegant" in page.locator("#cvFeuille").get_attribute("class")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    # Au milieu du CV, le bouton de téléchargement est à l'écran.
    page.locator("#cvFeuille").get_by_text("Saisie des factures").scroll_into_view_if_needed()
    page.evaluate("window.scrollBy(0, 200)")
    pdf = page.locator("#cvPdf").bounding_box()
    assert 0 <= pdf["y"] and pdf["y"] + pdf["height"] <= 844, pdf


def test_a_l_impression_le_cv_reste_dans_le_flux_de_la_page(page, base_url):
    """iPhone du propriétaire (24 novembre 2026) : en position absolue, Safari coupait ce qui dépassait de la page 1
    (fin de la formation perdue) au lieu de créer une page 2. Le CV et la lettre s'impriment dans le flux normal."""
    ouvrir(page, base_url, [])
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.fill("#cvOffre", "Recrute comptable, permis B souhaité.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    page.emulate_media(media="print")
    for classe, cible in (("imprime-cv", "cvFeuille"), ("imprime-lettre", "cvLettre")):
        page.evaluate(f"document.body.className = '{classe}'")
        assert page.evaluate(f"getComputedStyle(document.getElementById('{cible}')).position") == "static", classe


def test_les_debuts_de_phrase_aident_a_ecrire_le_parcours(page, base_url):
    """Journaux des 27 et 28 novembre 2026 : quatre personnes arrêtées par « parcours trop court », aucune n'est allée au
    bout. Les boutons écrivent le début des phrases ; la personne complète, et le CV part."""
    envois = []
    ouvrir(page, base_url, envois)
    page.get_by_text("Je n’ai pas de CV").click()
    page.get_by_role("button", name="Mes études").click()
    page.keyboard.type("BFEM en 2021 au lycée de Thiès.")
    page.get_by_role("button", name="Mon expérience").click()
    page.keyboard.type("vendeur au marché deux ans.")
    texte = page.input_value("#cvParcours")
    assert texte == ("Mes études : BFEM en 2021 au lycée de Thiès.\n"
                     "Mon expérience (même un petit job ou un stage) : vendeur au marché deux ans.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    assert envois[-1]["parcours"] == texte
    assert page.errors == []


def test_un_debut_de_phrase_seul_ne_part_pas(page, base_url):
    """Relecture Codex de #712 : toucher « Mon expérience » puis envoyer sans rien écrire ne part pas à l'IA."""
    envois = []
    ouvrir(page, base_url, envois)
    page.get_by_text("Je n’ai pas de CV").click()
    page.get_by_role("button", name="Mon expérience").click()
    page.get_by_role("button", name="Créer mon CV").click()
    page.locator("#cvErreur").get_by_text("Écris une ou deux phrases : tes études, puis un travail").wait_for()
    assert envois == []
    assert page.errors == []


def test_passe_partout_est_lisible_par_les_logiciels_de_tri(page, base_url):
    """Skill resume-formatter (1er décembre 2026) : une colonne, pas de médaillon ni d'icône, texte sombre sur blanc,
    compétences en texte simple plutôt qu'en pastilles colorées, même au format A4 du PDF."""
    ouvrir(page, base_url, [])
    page.set_viewport_size({"width": 1100, "height": 900})
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    page.get_by_role("button", name="Passe-partout", exact=True).click()
    etat = """() => {
      const f = document.getElementById('cvFeuille'), cs = e => getComputedStyle(e);
      const visibles = s => [...f.querySelectorAll(s)].filter(e => cs(e).display !== 'none' && e.getClientRects().length);
      const tag = f.querySelector('.cv-tags li');
      return {colonnes: cs(f).gridTemplateColumns.split(' ').length, mono: visibles('.cv-mono').length,
              icones: visibles('.cv-ico').length, fondTag: cs(tag).backgroundColor, couleurNom: cs(f.querySelector('.cv-nom')).color,
              pastilles: visibles('.cv-bloc').some(b => cs(b, '::before').content !== 'none')};
    }"""
    for media in ("screen", "print"):
        page.emulate_media(media=media)
        if media == "print":
            page.evaluate("document.body.classList.add('imprime-cv')")
        e = page.evaluate(etat)
        assert e["colonnes"] == 1 and e["mono"] == 0 and e["icones"] == 0, (media, e)
        assert e["fondTag"] in ("rgba(0, 0, 0, 0)", "transparent"), (media, e)
        assert e["couleurNom"] in ("rgb(0, 0, 0)", "rgb(17, 17, 17)", "rgb(34, 32, 28)"), (media, e)
    assert page.errors == []


def test_compact_met_la_date_sur_la_ligne_du_poste(page, base_url):
    ouvrir(page, base_url, [])
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    page.get_by_role("button", name="Compact", exact=True).click()
    bloc = page.locator("#cvFeuille .cv-bloc").first
    quand, poste = bloc.locator(".cv-quand").bounding_box(), bloc.locator(".cv-poste").bounding_box()
    assert abs(quand["y"] - poste["y"]) < 8 and quand["x"] > poste["x"], (quand, poste)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert page.errors == []


def test_sahel_met_le_nom_dans_la_colonne_et_tient_sur_une_page(page, base_url):
    ouvrir(page, base_url, [])
    page.set_viewport_size({"width": 1100, "height": 900})
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()
    page.get_by_role("button", name="Sahel", exact=True).click()
    feuille = page.locator("#cvFeuille")
    tete, cote, corps = (feuille.locator(s).bounding_box() for s in (".cv-tete", ".cv-cote", ".cv-corps"))
    # Nom et compétences dans la même colonne, à gauche du corps.
    assert abs(tete["x"] - cote["x"]) < 2 and tete["x"] + tete["width"] <= corps["x"] + 1, (tete, cote, corps)
    page.emulate_media(media="print")
    page.evaluate("document.body.classList.add('imprime-cv')")
    assert page.evaluate("getComputedStyle(document.getElementById('cvFeuille')).gridTemplateColumns.split(' ').length") == 2
    assert pages_pdf(page) == 1
    assert page.errors == []


def test_la_page_reste_courte_et_les_questions_s_ouvrent_au_toucher(page, base_url):
    """« La page de CV est longue quand même » (propriétaire, 1er décembre 2026) : 3 411 px sur téléphone, dont 1 144 px
    de questions fréquentes dépliées. Les réponses se replient (le texte reste dans la page pour Google) et l'aperçu
    de l'exemple est plus court : le formulaire arrive plus tôt."""
    ouvrir(page, base_url, [])
    assert page.evaluate("document.documentElement.scrollHeight") < 2600
    assert page.evaluate("document.getElementById('cvForm').getBoundingClientRect().top + scrollY") < 760
    question = page.get_by_text("Quel modèle de CV choisir ?")
    reponse = page.get_by_text("certains logiciels de tri lisent mal")
    assert reponse.is_hidden()
    question.click()
    assert reponse.is_visible()
    sommaire = page.locator(".cv-faq summary").first.bounding_box()
    assert sommaire["height"] >= 44, sommaire
    assert page.errors == []
