"""Les galeries restent sur le site, même avec une conversation enregistrée avant le retrait."""

def test_explorer_sans_lien_de_recherche_sur_mobile(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.route("**/explorer-image**", lambda r: r.fulfill(json={"images": []}))
    page.goto(base_url + "/explorer")
    page.locator(".gallery.empty").first.wait_for()
    assert page.locator('.gallery a[href*="google.com"]').count() == 0
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_ancienne_galerie_du_chat(page, base_url):
    page.route("**/explorer-image**", lambda r: r.fulfill(json={"images": []}))
    page.goto(base_url + "/")
    page.evaluate("""() => {
        const col = document.createElement('div');
        document.body.append(col);
        addCityImage(col, [
            {url: '/icon-192.png', display_url: '/icon-192.png', gallery_query: 'Dakar'},
            {url: 'https://example.com/image.jpg', credit: 'Google Images',
             display_url: 'https://encrypted-tbn0.gstatic.com/images?q=test'}
        ]);
    }""")
    galerie = page.locator(".city-gallery")
    assert galerie.locator("a").count() == 0
    assert galerie.locator("img").count() == 1
    assert galerie.locator("img").get_attribute("src") == "/icon-192.png"
