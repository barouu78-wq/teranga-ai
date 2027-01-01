"""Fiche d'un lieu : crédit de chaque photo, et illustration annoncée comme telle (31 décembre 2026)."""


def _photo(page_url, artist):
    return {"url": "/icon-192.png", "display_url": "/icon-192.png", "alt": "Vue", "credit": "Wikimédia Commons",
            "artist": artist, "license": "CC BY-SA 4.0", "page_url": page_url}


def test_chaque_photo_a_son_auteur_sa_licence_et_sa_fiche(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    images = [_photo("https://commons.wikimedia.org/wiki/File:A.jpg", "Manu25"), _photo("javascript:alert(1)", "Remi")]
    page.route("**/explorer-image**", lambda r: r.fulfill(json={"images": images}))
    page.goto(base_url + "/lieux/goree")
    credits = page.locator("#gallery-credit > *")
    credits.nth(1).wait_for()
    assert credits.all_inner_texts() == ["Photo 1 : Wikimédia Commons · Manu25 · CC BY-SA 4.0",
                                         "Photo 2 : Wikimédia Commons · Remi · CC BY-SA 4.0"]
    links = page.locator("#gallery-credit a")
    assert links.count() == 1 and links.get_attribute("href") == "https://commons.wikimedia.org/wiki/File:A.jpg"
    assert links.bounding_box()["height"] >= 44
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_un_lieu_sans_photo_verifiee_montre_la_savane_sans_la_mettre_en_tete(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/lieux/wanar")
    page.locator("#gallery-credit > *").wait_for()
    assert page.locator("#gallery-credit").inner_text() == "Illustration, pas encore de photo vérifiée de ce lieu"
    assert page.locator("#placeHero").is_hidden()
    image = page.locator("#gallery img")
    image.scroll_into_view_if_needed()
    assert image.evaluate("img => img.decode().then(() => img.naturalWidth)") > 0
    assert image.get_attribute("alt") == "Illustration de savane avec des baobabs"


def test_l_explorer_credite_la_photo_affichee(page, base_url):
    from playwright.sync_api import expect  # absent du contrôle pytest, qui tourne sans navigateur

    page.set_viewport_size({"width": 390, "height": 844})
    images = [_photo("https://commons.wikimedia.org/wiki/File:A.jpg", "Manu25"),
              _photo("https://commons.wikimedia.org/wiki/File:B.jpg", "Remi")]
    page.route("**/explorer-image**", lambda r: r.fulfill(json={"images": images}))
    page.goto(base_url + "/explorer")
    # Attente par locator : la CSP de la page interdit, à raison, l'attente par une chaîne de JavaScript.
    credit = page.locator(".gallery-credit").first
    expect(credit).to_contain_text("Manu25")
    page.locator(".gallery-track").first.evaluate("t => { t.scrollLeft = t.clientWidth }")
    expect(credit).to_contain_text("Remi")
    expect(credit).to_contain_text("CC BY-SA 4.0")
