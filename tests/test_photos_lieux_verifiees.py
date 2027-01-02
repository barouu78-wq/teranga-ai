"""Photos de lieux contrôlées le 31 décembre 2026 (data/photos_lieux.json, services/place_photos.py).

La recherche renvoyait des photos d'autres lieux, et pour Bakel deux photos de 1891 montrant des morts.
"""

import json
import logging
import re
from pathlib import Path
from urllib.parse import quote

import pytest
from flask import Flask

from routes.explorer import register_explorer_routes
from services import image_topics
from services.images import image_proxy_url, usable_wiki_image
from services.photo_search import _normalize
from services.senegal_knowledge import load_senegal_knowledge

# La recherche, sans les galeries préparées qui la remplacent pour Dakar, Gorée… (tests/test_galeries.py les vérifie).
pytestmark = pytest.mark.usefixtures("sans_galeries")

DATA = json.loads((Path(__file__).resolve().parents[1] / "data" / "photos_lieux.json").read_text(encoding="utf-8"))
KNOWLEDGE = load_senegal_knowledge()
PLACES = {place["id"]: place for place in KNOWLEDGE["places"]}


def photo(name):
    return {"url": "https://upload.wikimedia.org/" + quote(name), "credit": "Wikimédia Commons",
            "page_url": "https://commons.wikimedia.org/wiki/File:" + quote(name.replace(" ", "_"))}


def gallery(place_id, found=()):
    app, calls = Flask(__name__), []

    def search(query, limit=4):
        calls.append(query)
        return [photo(name) for name in found]

    register_explorer_routes(app, KNOWLEDGE, search, image_proxy_url, fetch_article_images=search)
    place = PLACES[place_id]
    response = app.test_client().get("/explorer-image", query_string={"query": place["image_queries"][0], "title": place["name"]})
    return response.get_json()["images"], calls


def chat(message, found=()):
    image_topics._TOPIC_IMAGE_CACHE.clear()
    calls = []

    def search(query, limit=4):
        calls.append(query)
        return [photo(name) for name in found]

    images = image_topics.fetch_topic_images(
        message, KNOWLEDGE, normalize=_normalize, should_fetch_images=lambda m: True, topic_wikipedia_titles=lambda m, n: [],
        fetch_commons_images=search, fetch_article_images=search, fetch_city_image=lambda t: None,
        image_proxy_url=image_proxy_url, logger=logging.getLogger("test"))
    return images, calls


def test_every_choice_names_a_real_place_and_a_place_has_one_decision():
    chosen, neutral = set(DATA["choisies"]), set(DATA["illustration"])
    assert chosen | neutral | set(DATA["exclues"]) <= set(PLACES)
    assert not chosen & neutral


def test_chosen_photos_have_author_licence_and_origin():
    for place_id, photos in DATA["choisies"].items():
        assert photos, place_id
        for item in photos:
            assert item["alt"] and item["artist"] and item["license"], item["url"]
            assert usable_wiki_image(item["url"]) == item["url"]
            assert re.match(r"https://commons\.wikimedia\.org/wiki/File:\S+$", item["page_url"])


@pytest.mark.parametrize("place_id", sorted(DATA["choisies"]))
def test_chosen_photos_replace_the_search(place_id):
    images, calls = gallery(place_id, ["Autre lieu.jpg"])
    assert [i["url"] for i in images] == [i["url"] for i in DATA["choisies"][place_id]]
    assert all(i["display_url"].startswith("/image-proxy?url=") for i in images)
    assert calls == []


@pytest.mark.parametrize("place_id", DATA["illustration"])
def test_a_place_without_verified_photo_shows_a_declared_illustration(place_id):
    images, calls = gallery(place_id, ["Autre lieu.jpg"])
    assert len(images) == 1 and images[0]["illustration"] and "Illustration" in images[0]["credit"]
    assert images[0]["display_url"] == "/static/savane-mobile.webp"
    assert calls == []


def test_wrong_files_are_removed_from_the_search_of_that_place_only():
    images, _ = gallery("cathedrale-dakar", ["Notre-Dame de Paris.jpg", "Dakar cathedrale.jpg"])
    assert [i["page_url"].rsplit(":", 1)[1] for i in images] == ["Dakar_cathedrale.jpg"]
    images, _ = gallery("goree", ["Notre-Dame de Paris.jpg"])
    assert len(images) == 1


def test_an_article_with_only_wrong_files_lets_commons_answer():
    _images, calls = gallery("cathedrale-dakar", ["Notre-Dame de Paris.jpg"])
    assert len(calls) > 1


@pytest.mark.parametrize("name", [
    "Indigène_Bakel_-_photo_Joannès_Barbier_1891.jpg",
    "Joannès_Barbier,_«_Les_corps_traînés_au_bord_du_fleuve_».jpg",
])
def test_the_1891_photos_of_the_dead_are_never_shown(name):
    src = "https://upload.wikimedia.org/wikipedia/commons/a/a1/" + quote(name)
    assert usable_wiki_image(src) == "" and image_proxy_url(src) == ""
    assert usable_wiki_image("https://upload.wikimedia.org/wikipedia/commons/a/a1/Fort_Bakel.jpg")


def test_the_chat_uses_the_same_choices():
    images, calls = chat("photos de Soumbédioune", ["Bracelet Traditionnel.jpg"])
    assert [i["url"] for i in images] == [i["url"] for i in DATA["choisies"]["soumbedioune"]]
    assert calls == []
    images, calls = chat("photos de " + PLACES["wanar"]["name"], ["UNESCO Wassu Stone Circles.jpg"])
    assert images is None and calls == []
    images, _ = chat("photos de " + PLACES["cathedrale-dakar"]["name"], ["Notre-Dame de Paris.jpg", "Dakar cathedrale.jpg"])
    assert [i["page_url"].rsplit(":", 1)[1] for i in images] == ["Dakar_cathedrale.jpg"]


def test_a_precise_subject_keeps_the_search_but_not_the_wrong_files_or_unverified_places():
    images, calls = chat("photos des pirogues de Soumbédioune", ["Pirogues de Soumbédioune.jpg"])
    assert calls and "pirogue" in calls[0] and [i["url"] for i in images] == [photo("Pirogues de Soumbédioune.jpg")["url"]]
    place_id, wrong = next((key, names[0]) for key, names in DATA["exclues"].items() if key not in DATA["choisies"])
    assert chat(f"photos de la plage de {PLACES[place_id]['name']}", [wrong])[0] is None
    neutral = PLACES[DATA["illustration"][0]]["name"]
    assert chat(f"photos de la plage de {neutral}", ["Autre lieu.jpg"]) == (None, [])


def test_the_google_images_pilot_is_not_asked_for_a_place_already_decided(monkeypatch):
    asked = []
    monkeypatch.setattr(image_topics.serper_images, "enabled", lambda: True)
    monkeypatch.setattr(image_topics.serper_images, "search", lambda title: asked.append(title) or [])
    for place_id in (next(iter(DATA["choisies"])), DATA["illustration"][0]):
        chat(f"photos de {PLACES[place_id]['name']}", ["Autre lieu.jpg"])
    assert asked == []
    chat("photos de Bakel", ["Fort de Bakel.jpg"])
    assert len(asked) == 1


def test_the_place_page_credits_each_photo_and_keeps_the_illustration_out_of_the_header():
    from services.places import render_place_page

    html = render_place_page(PLACES["goree"], KNOWLEDGE["places"], "https://teranga-ai.fr")
    assert "x.artist,x.license" in html and "ligne.href=x.page_url" in html
    assert "hero&&!list[0].illustration" in html
    assert r"/^https:\/\/(commons\.wikimedia\.org\/wiki\/File:|www\.flickr\.com\/photos\/)/" in html
