"""La suggestion CV est visible dès l'ouverture. La carte sous les thèmes ouvre l'outil /cv."""

import datetime

PHONE = {"width": 390, "height": 844}


def _boite(page, selecteur):
    return page.evaluate("(s) => { const r = document.querySelector(s).getBoundingClientRect();"
                         " return {top: r.top, bottom: r.bottom, height: r.height}; }", selecteur)


def test_l_accueil_mene_au_cv_des_le_premier_ecran(page, base_url):
    page.set_viewport_size(PHONE)
    page.clock.install(time=datetime.datetime(2026, 10, 5, 11, 0))
    page.goto(base_url + "/")
    suggestion = page.locator("#idees button").filter(has_text="Créer mon CV")
    suggestion.wait_for(timeout=5000)
    zone = suggestion.bounding_box()
    assert zone["height"] >= 44 and zone["y"] + zone["height"] <= _boite(page, "#tabbar")["top"]
    suggestion.click()
    assert page.locator("#heroInput").input_value() == "Comment faire mon premier CV ?"
    carte = page.locator("a#cvCta")
    carte.wait_for(timeout=5000)
    carte.scroll_into_view_if_needed()
    assert carte.get_attribute("href") == "/cv"
    assert "Faire mon CV gratuit" in carte.inner_text()
    boite, barre = _boite(page, "#cvCta"), _boite(page, "#tabbar")
    assert boite["height"] >= 44 and _boite(page, "#stage")["top"] <= boite["top"] < boite["bottom"] <= barre["top"]
    assert _boite(page, "#heroChips")["bottom"] <= boite["top"] <= _boite(page, ".hero-discover")["top"]
    # Même ordre au clavier qu'à l'écran : la carte vient avant « À découvrir » dans la page.
    assert page.evaluate("document.querySelector('#cvCta').compareDocumentPosition(document.querySelector('.hero-discover'))"
                         " & Node.DOCUMENT_POSITION_FOLLOWING")
    page.click("#langs button[data-lang='en']")
    assert "CV" in carte.inner_text() and "French" in carte.inner_text()
    carte.click()
    page.wait_for_url("**/cv")
