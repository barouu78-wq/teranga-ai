import pytest

from pathlib import Path

from flask import Flask

from routes.explorer import register_explorer_routes

# La recherche, sans les galeries préparées qui la remplacent pour Dakar, Gorée… (tests/test_galeries.py les vérifie).
pytestmark = pytest.mark.usefixtures("sans_galeries")


def test_explorer_returns_article_images_without_fallback():
    app = Flask(__name__)
    calls = []

    def article(query, limit=4):
        calls.append("article")
        return [{"url": "https://example.com/original.jpg", "display_url": "https://example.com/thumb.jpg"}]

    def commons(query, limit=4):
        calls.append("commons")
        return [{"url": "https://upload.wikimedia.org/example.jpg"}]

    register_explorer_routes(app, {"places": [], "regions": []}, commons, lambda url: "/image-proxy", fetch_article_images=article)
    response = app.test_client().get("/explorer-image?query=Dindefello&title=Dindefello")

    assert response.status_code == 200
    assert response.get_json()["images"][0]["display_url"] == "https://example.com/thumb.jpg"
    assert calls == ["article"]


def test_explorer_uses_commons_without_title():
    app = Flask(__name__)
    calls = []

    def commons(query, limit=4):
        calls.append("commons")
        return [{"url": "https://upload.wikimedia.org/example.jpg"}]

    register_explorer_routes(app, {"places": [], "regions": []}, commons, lambda url: "/image-proxy?url=encoded")
    response = app.test_client().get("/explorer-image?query=Dindefello")

    assert response.status_code == 200
    assert response.get_json()["images"][0]["display_url"] == "/image-proxy?url=encoded"
    assert calls == ["commons"]


def test_explorer_uses_wikipedia_article_photos_with_short_title():
    app = Flask(__name__)
    calls = []

    def article(title, limit=4):
        calls.append(("article", title))
        # « Île de Saint-Louis » n'a pas d'article : le nom court « Saint-Louis » en a un.
        return [{"url": "https://upload.wikimedia.org/sl.jpg", "display_url": "/image-proxy?url=sl"}] if title == "Saint-Louis" else []

    register_explorer_routes(
        app, {"places": [], "regions": [{"name": "Dakar"}]}, lambda q, limit=4: [], lambda url: "/p",
        fetch_article_images=article,
    )
    data = app.test_client().get("/explorer-image?query=Île Saint-Louis Sénégal&title=Île de Saint-Louis").get_json()
    assert data["images"][0]["url"].endswith("sl.jpg")
    assert calls == [("article", "Île de Saint-Louis"), ("article", "Saint-Louis")]


def test_article_titles_skip_a_short_name_that_is_a_whole_region():
    from routes.explorer import article_titles

    assert article_titles("Corniche de Dakar", ["Dakar"]) == ["Corniche de Dakar"]
    assert article_titles("Lac Rose / Lac Retba") == ["Lac Rose"]
    assert article_titles("") == []


def test_explorer_cards_show_french_type_and_send_the_place_name():
    from app import app as main_app

    html = main_app.test_client().get("/explorer").get_data(as_text=True)
    assert "Patrimoine · Dakar" in html and "heritage ·" not in html
    assert 'data-title="Île de Gorée"' in html
    script = (Path(__file__).resolve().parents[1] / "static" / "explorer.js").read_text(encoding="utf-8")
    assert "&title='" in script


def _knowledge():
    return {
        "regions": [{"name": "Diourbel"}],
        "places": [{"id": "touba", "name": "Touba", "image_queries": ["Touba Sénégal Grande Mosquée", "Grande Mosquée de Touba"]}],
    }


def test_commons_tries_the_other_queries_of_the_place():
    app = Flask(__name__)
    calls = []

    def commons(query, limit=4):
        calls.append(query)
        return [{"url": "https://upload.wikimedia.org/touba.jpg"}] if query == "Grande Mosquée de Touba" else []

    register_explorer_routes(app, _knowledge(), commons, lambda url: "/p?u=" + url,
                             fetch_article_images=lambda t, limit=4: [])
    data = app.test_client().get("/explorer-image?query=Touba Sénégal Grande Mosquée&title=Touba").get_json()
    assert data["images"][0]["display_url"] == "/p?u=https://upload.wikimedia.org/touba.jpg"
    assert calls == ["Touba Sénégal Grande Mosquée", "Grande Mosquée de Touba"]


def test_la_vue_du_fleuve_est_reservee_a_sedhiou_et_non_au_fort():
    import json

    knowledge = json.loads((Path(__file__).resolve().parents[1] / "data/senegal_knowledge.json").read_text("utf-8"))
    app = Flask(__name__)

    def commons(query, limit=4):
        if query in ("Sedhiou Waterfront", "Sédhiou Sénégal fleuve Casamance"):
            return [{"url": "https://upload.wikimedia.org/Sedhiou_Waterfront.jpg"}]
        return []

    register_explorer_routes(app, knowledge, commons, lambda url: "/image-proxy")
    client = app.test_client()

    def galerie(nom):
        lieu = next(p for p in knowledge["places"] if p["name"] == nom)
        params = {"title": nom, "query": lieu["image_queries"][0], "w": 500}
        return client.get("/explorer-image", query_string=params).get_json()["images"]

    assert not galerie("Fort Pinet-Laprade de Sédhiou")
    assert galerie("Sédhiou")[0]["url"].endswith("Sedhiou_Waterfront.jpg")


def test_les_photos_de_la_ville_et_de_dakar_ne_representent_pas_le_fort():
    from services.photo_search import relevant_image_evidence

    query = "Fort Pinet-Laprade Sédhiou"
    assert not relevant_image_evidence(query, "File:Sedhiou Waterfront.jpg")
    assert not relevant_image_evidence(query, "File:Dakar en 1850 et 1880.jpg", "Pinet-Laprade")
    assert relevant_image_evidence(query, "File:Fort de Sédhiou.jpg")
    assert relevant_image_evidence(query, "File:Fort Pinet-Laprade.jpg", "Sédhiou")
    for voisin in ("Toubab Dialaw", "Toubacouta"):
        assert not relevant_image_evidence("Touba Sénégal Grande Mosquée", voisin)


def test_no_photo_is_remembered_briefly_to_limit_requests():
    app = Flask(__name__)
    calls = []

    def commons(query, limit=4):
        calls.append(query)
        return []

    register_explorer_routes(app, {"places": [], "regions": []}, commons, lambda url: "/p")
    client = app.test_client()
    client.get("/explorer-image?query=Rien")
    client.get("/explorer-image?query=Rien")
    assert calls == ["Rien"]


def test_found_photos_are_shared_through_redis():
    class FakeRedis:
        def __init__(self):
            self.store = {}

        def get(self, key):
            return self.store.get(key)

        def setex(self, key, ttl, value):
            self.store[key] = value

    redis = FakeRedis()
    calls = []

    def commons(query, limit=4):
        calls.append(query)
        return [{"url": "https://example.com/a.jpg", "display_url": "https://example.com/a.jpg"}]

    first, second = Flask("w1"), Flask("w2")  # deux workers Gunicorn
    for flask_app in (first, second):
        register_explorer_routes(flask_app, {"places": [], "regions": []}, commons, lambda url: "/p", redis_client=redis)
    first.test_client().get("/explorer-image?query=Goree")
    data = second.test_client().get("/explorer-image?query=Goree").get_json()
    assert data["images"][0]["url"] == "https://example.com/a.jpg" and calls == ["Goree"]


def test_article_images_try_the_short_title_when_the_first_request_fails():
    import io
    import json as _json

    from services.images import fetch_article_images

    requested = []
    payload = {"query": {"pages": {"1": {"title": "Fichier:Touba.jpg", "imageinfo": [{
        "mime": "image/jpeg", "width": 1600, "height": 1000, "url": "https://upload.wikimedia.org/t.jpg",
        "thumburl": "https://upload.wikimedia.org/t.jpg", "extmetadata": {}}]}}}}

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def opener(req, timeout=5):
        requested.append(req.full_url)
        if "Touba_test%20%28S%C3%A9n%C3%A9gal%29" in req.full_url or "Touba_test+%28S%C3%A9n%C3%A9gal%29" in req.full_url:
            raise OSError("panne passagère")
        return Resp(_json.dumps(payload).encode())

    photos = fetch_article_images("Touba_test", urlopen_fn=opener)
    assert len(requested) == 2 and photos and photos[0]["url"].endswith("t.jpg")
