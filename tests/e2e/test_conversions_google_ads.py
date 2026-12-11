"""Conversions Google Ads dans le navigateur (constat du 23 novembre 2026) : envoyées seulement après « Accepter »,
une fois par session et par action. gtag.js de Google est remplacé par un script vide : aucun accès réseau."""

import pytest

from services.google_ads_tag import google_ads_config

TAG = "AW-18578242897"
QUESTION = TAG + "/question_lbl1"
APPLI = TAG + "/appli_lbl22"
CV = TAG + "/cv_lbl333"
CONVERSIONS = """() => (window.dataLayer || []).map(a => Array.from(a))
  .filter(a => a[0] === 'event' && a[1] === 'conversion').map(a => a[2].send_to)"""


@pytest.fixture
def ads(monkeypatch):
    import app as app_module

    monkeypatch.setitem(app_module.app.config, "GOOGLE_ADS",
                        google_ads_config(TAG, f"question:{QUESTION},appli:{APPLI},cv:{CV}"))


def _prepare(page, choice):
    page.route("https://www.googletagmanager.com/**", lambda route: route.fulfill(content_type="text/javascript",
                                                                                body="/* gtag simulé */"))
    page.route("**/chat", lambda route: route.fulfill(content_type="application/x-ndjson",
                                                      body='{"d":"Réponse simulée."}\n{"done":true}\n'))
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(page.base + "/")
    page.locator(f".teranga-ads-consent-panel [data-choice='{choice}']").click()


def _ask(page, text):
    page.fill("#heroInput", text)
    page.press("#heroInput", "Enter")
    page.get_by_text("Réponse simulée.").last.wait_for(timeout=5000)


def test_une_question_compte_une_seule_conversion_apres_accord(page, base_url, ads):
    page.base = base_url
    _prepare(page, "accept")
    _ask(page, "Comment aller à Gorée ?")
    assert page.evaluate(CONVERSIONS) == [QUESTION]
    page.fill("#input", "Et le prix ?")
    page.click("#send")
    page.get_by_text("Réponse simulée.").nth(1).wait_for(timeout=5000)
    assert page.evaluate(CONVERSIONS) == [QUESTION]  # une seule par session
    assert page.errors == []


def test_aucune_conversion_si_le_visiteur_refuse(page, base_url, ads):
    page.base = base_url
    requests = []
    page.on("request", lambda req: requests.append(req.url))
    _prepare(page, "reject")
    _ask(page, "Comment aller à Gorée ?")
    assert page.evaluate(CONVERSIONS) == []
    assert not any("googletagmanager" in url or "doubleclick" in url for url in requests)
    assert page.errors == []


def test_le_lien_de_l_appli_compte_une_conversion(page, base_url, ads, monkeypatch):
    monkeypatch.setenv("ANDROID_PLAY_PUBLIC", "1")  # le lien Google Play n'apparaît qu'une fois l'appli publique
    page.base = base_url
    page.route("https://www.googletagmanager.com/**", lambda route: route.fulfill(content_type="text/javascript",
                                                                                body="/* gtag simulé */"))
    page.goto(base_url + "/telecharger")
    page.locator(".teranga-ads-consent-panel [data-choice='accept']").click()
    page.evaluate("""() => document.querySelectorAll('a').forEach(a => a.addEventListener('click', e => e.preventDefault()))""")
    page.locator("a[href$='.apk']").first.click()
    page.locator("a[href*='play.google.com/store/apps']").first.click()
    assert page.evaluate(CONVERSIONS) == [APPLI]  # une seule, même après deux liens
    assert page.errors == []


def _cv_cree(page, base_url, choice):
    """Ouvre /cv (venu d'une annonce : la campagne active du 23 novembre 2026 mène ici), répond au bandeau et crée un CV."""
    import json

    from tests.e2e.test_cv import CV as REPONSE

    page.route("https://www.googletagmanager.com/**", lambda route: route.fulfill(content_type="text/javascript",
                                                                                body="/* gtag simulé */"))
    page.route(f"{base_url}/api/cv", lambda route: route.fulfill(body=json.dumps({"cv": REPONSE}),
                                                                  content_type="application/json"))
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/cv")
    page.locator(f".teranga-ads-consent-panel [data-choice='{choice}']").click()
    page.get_by_text("Je n’ai pas de CV").click()
    page.fill("#cvParcours", "BTS comptabilité en 2023, puis trois ans d'aide-comptable à Dakar.")
    page.get_by_role("button", name="Créer mon CV").click()
    page.get_by_role("heading", name="Ton CV est prêt").wait_for()


def test_un_cv_cree_compte_une_conversion_cv(page, base_url, ads):
    _cv_cree(page, base_url, "accept")
    assert page.evaluate(CONVERSIONS) == [CV]
    assert page.errors == []


def test_un_cv_cree_sans_accord_ne_compte_rien(page, base_url, ads):
    _cv_cree(page, base_url, "reject")
    assert page.evaluate(CONVERSIONS) == []
    assert page.errors == []


LETTRE = TAG + "/lettre_lbl4"


def _lettre_ecrite(page, base_url, monkeypatch, choice, plus_tard=False):
    """Annonce « lettre de motivation » (6 décembre 2026) : la page d'arrivée est /lettre-de-motivation."""
    import json

    import app as app_module
    from tests.e2e.test_lettre import LETTRE as REPONSE, PARCOURS

    monkeypatch.setitem(app_module.app.config, "GOOGLE_ADS",
                        google_ads_config(TAG, f"cv:{CV},lettre:{LETTRE}"))
    page.route("https://www.googletagmanager.com/**", lambda route: route.fulfill(content_type="text/javascript",
                                                                                body="/* gtag simulé */"))
    page.route(f"{base_url}/api/lettre", lambda route: route.fulfill(body=json.dumps({"lettre": REPONSE}),
                                                                      content_type="application/json"))
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/lettre-de-motivation")
    if not plus_tard:
        page.locator(f".teranga-ads-consent-panel [data-choice='{choice}']").click()
    page.fill("#lmOffre", "Société Exemple recrute un comptable à Dakar.")
    page.fill("#lmParcours", PARCOURS)
    page.get_by_role("button", name="Écrire ma lettre").click()
    page.get_by_role("heading", name="Ta lettre est prête").wait_for()
    if plus_tard:
        assert page.evaluate(CONVERSIONS) == []  # rien avant le choix
        page.locator(f".teranga-ads-consent-panel [data-choice='{choice}']").click()


def test_une_lettre_ecrite_compte_une_conversion_lettre(page, base_url, monkeypatch):
    _lettre_ecrite(page, base_url, monkeypatch, "accept")
    assert page.evaluate(CONVERSIONS) == [LETTRE]
    assert page.errors == []


def test_une_lettre_ecrite_sans_accord_ne_compte_rien(page, base_url, monkeypatch):
    _lettre_ecrite(page, base_url, monkeypatch, "reject")
    assert page.evaluate(CONVERSIONS) == []
    assert page.errors == []


def test_une_lettre_ecrite_avant_le_choix_compte_apres_accepter(page, base_url, monkeypatch):
    """Relecture Codex de #743 : le visiteur écrit sa lettre, puis répond au bandeau."""
    _lettre_ecrite(page, base_url, monkeypatch, "accept", plus_tard=True)
    assert page.evaluate(CONVERSIONS) == [LETTRE]
    assert page.errors == []


def test_une_lettre_ecrite_avant_le_choix_ne_compte_rien_apres_refuser(page, base_url, monkeypatch):
    _lettre_ecrite(page, base_url, monkeypatch, "reject", plus_tard=True)
    assert page.evaluate(CONVERSIONS) == []
    assert page.errors == []
