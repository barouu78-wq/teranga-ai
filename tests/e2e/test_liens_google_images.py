"""Les galeries restent utiles même sans accès à l'API Google."""

from urllib.parse import parse_qs, urlsplit


def verifier_lien(lien, sujet):
    assert lien.is_visible()
    url = urlsplit(lien.get_attribute("href"))
    assert (url.scheme, url.netloc, url.path) == ("https", "www.google.com", "/search")
    assert parse_qs(url.query) == {"udm": ["2"], "q": [sujet]}
    assert lien.get_attribute("target") == "_blank"
    assert "noreferrer" in lien.get_attribute("rel").split()
    assert lien.bounding_box()["height"] >= 44


def test_explorer_sans_photo_sur_mobile(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.route("**/explorer-image**", lambda r: r.fulfill(json={"images": []}))
    page.goto(base_url + "/explorer")
    galerie = page.locator(".gallery").first
    page.locator(".gallery.empty").first.wait_for()
    verifier_lien(galerie.get_by_role("link", name="Google Images"), galerie.get_attribute("data-query"))
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_lien_du_chat_limite_au_lieu(page, base_url):
    page.route("**/explorer-image**", lambda r: r.fulfill(json={"images": []}))
    page.goto(base_url + "/")
    sujet = "Île de Gorée & alentours Sénégal"
    page.evaluate("""sujet => {
        const col = document.createElement('div');
        document.body.append(col);
        const photo = {url: '/icon-192.png', display_url: '/icon-192.png', search_query: 'texte privé'};
        addCityImage(col, [photo]);
        addCityImage(col, [{...photo, gallery_query: sujet}, photo]);
    }""", sujet)
    liens = page.locator(".city-gallery").get_by_role("link", name="Google Images")
    assert liens.count() == 1
    verifier_lien(liens, sujet)
