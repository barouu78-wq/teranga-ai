"""Accueil Découverte, avec une horloge contrôlée et sans appel à l’IA."""
import datetime

import pytest


def ouvrir(page, base_url, largeur, *, reduire=False):
    page.set_viewport_size({"width": largeur, "height": 844})
    page.emulate_media(reduced_motion="reduce" if reduire else "no-preference")
    page.clock.install(time=datetime.datetime(2026, 10, 5, 11))
    page.goto(base_url + "/")
    page.locator("#escaleLien").wait_for(timeout=5000)
    page.mouse.move(1, 1)


@pytest.mark.parametrize("largeur", [390, 1280])
def test_escales_automatiques_pause_et_saisie(page, base_url, largeur):
    ouvrir(page, base_url, largeur)
    titre = page.locator("#escaleNom")
    assert titre.inner_text() == "Saint-Louis"
    champ = page.locator("#heroInput" if largeur == 390 else "#input")
    assert champ.bounding_box()["y"] < page.locator("#autresEscales").bounding_box()["y"]
    page.clock.fast_forward(8100)
    assert titre.inner_text() == "Dakar"
    assert page.locator("#escaleLien").get_attribute("href") == "/visiter-dakar"
    page.locator("#escalePause").click()
    page.mouse.move(1, 1)
    page.clock.fast_forward(17000)
    assert titre.inner_text() == "Dakar"
    page.locator("#escalePause").click()
    page.mouse.move(1, 1)
    page.clock.fast_forward(8100)
    assert titre.inner_text() == "Casamance"
    champ.fill("Mon trajet")
    page.clock.fast_forward(9000)
    assert titre.inner_text() == "Casamance" and champ.input_value() == "Mon trajet"
    assert page.errors == []


def test_reduction_des_animations_et_choix_manuel(page, base_url):
    ouvrir(page, base_url, 390, reduire=True)
    page.clock.fast_forward(18000)
    assert page.locator("#escaleNom").inner_text() == "Saint-Louis"
    page.locator("#autresEscales button").filter(has_text="Casamance").click()
    assert page.locator("#escaleNom").inner_text() == "Casamance"
    assert page.locator("#escaleLien").get_attribute("href") == "/regions/ziguinchor"
    page.clock.fast_forward(18000)
    assert page.locator("#escaleNom").inner_text() == "Casamance"
    assert page.errors == []


@pytest.mark.parametrize("largeur", [390, 1280])
def test_les_deux_escapades_tournent_sans_doublon_et_menent_aux_bonnes_fiches(page, base_url, largeur):
    ouvrir(page, base_url, largeur)
    cartes = page.locator("#autresEscales button")
    destinations = [
        ("Saint-Louis", "/lieux/saint-louis"), ("Dakar", "/visiter-dakar"),
        ("Casamance", "/regions/ziguinchor"), ("Touba", "/lieux/touba"),
        ("Saly", "/lieux/saly"), ("Thiès", "/lieux/thies"),
        ("Ziguinchor", "/lieux/ziguinchor"), ("Kédougou", "/lieux/kedougou"),
        ("Mbour", "/lieux/mbour"),
    ]
    for i, (nom, lien) in enumerate(destinations):
        assert page.locator("#escaleNom").inner_text() == nom
        assert page.locator("#escaleLien").get_attribute("href") == lien
        assert cartes.all_text_contents() == [destinations[(i + j) % len(destinations)][0] for j in (1, 2)]
        assert cartes.evaluate_all("els => els.every(el => el.scrollWidth <= el.clientWidth)")
        page.clock.fast_forward(8100)
    assert page.locator("#escaleNom").inner_text() == "Saint-Louis"
    assert page.errors == []


def test_une_nouvelle_carte_reste_selectionnable_en_pause(page, base_url):
    ouvrir(page, base_url, 390)
    page.clock.fast_forward(8100)
    page.locator("#escalePause").click()
    cartes = page.locator("#autresEscales button")
    page.clock.fast_forward(17000)
    assert cartes.all_text_contents() == ["Casamance", "Touba"]
    cartes.last.click()
    assert page.locator("#escaleNom").inner_text() == "Touba"
    assert page.locator("#escaleLien").get_attribute("href") == "/lieux/touba"
    assert cartes.all_text_contents() == ["Saly", "Thiès"]
    assert page.errors == []


def geste(page, zone, dx=0, dy=0, *, attente=0):
    """Envoyer un vrai toucher Chromium pour couvrir aussi le clic généré après l'appui."""
    session = page.context.new_cdp_session(page)
    session.send("Emulation.setTouchEmulationEnabled", {"enabled": True})
    page.locator(zone).scroll_into_view_if_needed()
    boite = page.locator(zone).bounding_box()
    cadre = page.locator("#stage").bounding_box()
    assert cadre["y"] < boite["y"] + boite["height"] / 2 < cadre["y"] + cadre["height"]
    x, y = boite["x"] + boite["width"] / 2, boite["y"] + boite["height"] / 2
    try:
        session.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        if attente:
            page.clock.fast_forward(attente)
        if dx or dy:
            session.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x + dx, "y": y + dy}]})
        session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    finally:
        session.detach()


def test_le_defilement_repart_apres_un_appui_tactile(page, base_url):
    ouvrir(page, base_url, 390)
    titre = page.locator("#escaleNom")
    geste(page, "#autresEscales button:first-child")
    assert titre.inner_text() == "Dakar"
    page.clock.fast_forward(8100)
    assert titre.inner_text() == "Casamance"


def test_balayer_les_escapades_dans_les_deux_sens_meme_en_pause(page, base_url):
    ouvrir(page, base_url, 390)
    titre = page.locator("#escaleNom")
    page.locator("#escalePause").click()
    geste(page, "#autresEscales button:first-child", 65, 3)
    assert titre.inner_text() == "Mbour"
    assert page.locator("#escaleLien").get_attribute("href") == "/lieux/mbour"
    geste(page, ".escale-cover", -90)
    page.clock.fast_forward(9000)
    assert titre.inner_text() == "Saint-Louis"
    geste(page, "#autresEscales button:last-child", -55, -78)
    assert titre.inner_text() == "Saint-Louis"
    assert page.errors == []


def test_la_carte_ne_change_pas_sous_le_doigt(page, base_url):
    ouvrir(page, base_url, 390)
    # Traverser une échéance entière, indépendamment de la durée du chargement.
    geste(page, "#autresEscales button:first-child", attente=8100)
    assert page.locator("#escaleNom").inner_text() == "Dakar"


def test_les_fleches_gardent_la_pause_du_clavier(page, base_url):
    ouvrir(page, base_url, 390)
    carte = page.locator("#autresEscales button").first
    carte.focus()
    carte.press("ArrowLeft")
    assert page.locator("#escaleNom").inner_text() == "Mbour"
    carte.press("ArrowRight")
    page.clock.fast_forward(9000)
    assert page.locator("#escaleNom").inner_text() == "Saint-Louis"
    assert page.locator("#escaleAnnonce").inner_text() == "Saint-Louis"
    assert carte.evaluate("el => document.activeElement === el")


def test_le_zoom_ne_relance_pas_le_minuteur_entre_deux_doigts(page, base_url):
    ouvrir(page, base_url, 390)
    zone = page.locator(".escale-cover")
    zone.evaluate("""el => {
        const doigts = [1, 2].map(id => new Touch({identifier:id, target:el, clientX:90 * id, clientY:135}));
        el.dispatchEvent(new TouchEvent('touchstart', {touches:doigts, changedTouches:doigts, bubbles:true}));
        el.dispatchEvent(new TouchEvent('touchend', {touches:[doigts[0]], changedTouches:[doigts[1]], bubbles:true}));
    }""")
    page.clock.fast_forward(9000)
    assert page.locator("#escaleNom").inner_text() == "Saint-Louis"
    zone.evaluate("""el => el.dispatchEvent(new TouchEvent('touchend', {
        touches:[], changedTouches:[new Touch({identifier:1, target:el, clientX:10, clientY:135})], bubbles:true
    }))""")
    assert page.locator("#escaleNom").inner_text() == "Saint-Louis"
    page.clock.fast_forward(8100)
    assert page.locator("#escaleNom").inner_text() == "Dakar"
