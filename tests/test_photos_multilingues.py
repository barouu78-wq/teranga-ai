"""La galerie et le chat doivent comprendre les mêmes demandes de photos."""

from services.chat_payload_service import photo_page, photo_request
from services.images import should_fetch_images, _normalize
from services.image_topics import _build_primary_query


def test_sujets_libres_multilingues():
    for message, subject in [
        ("Envoie-moi des photos du marché aux poissons", "marché aux poissons"),
        ("Je voudrais une image de pirogue", "pirogue"),
        ("Peux-tu m’envoyer des photos d’artisanat ?", "artisanat"),
        ("Show me pictures of fishing boats", "fishing boats"),
        ("Please send me some photographs of baobabs", "baobabs"),
        ("Pics of street food", "street food"),
        ("Nataal yu Dakar", "Dakar"),
        ("Nataalu Ndar", "Ndar"),
        ("Nataali Ndar", "Ndar"),
    ]:
        assert photo_request(message, []) == (True, message)
        assert should_fetch_images(message)
        assert _build_primary_query(message, [], [], _normalize) == subject + " Sénégal"


def test_suite_de_galerie_en_anglais():
    history = [{"role": "user", "content": "Pictures of fishing boats"}]
    for message in ["More pictures", "More pics please", "Encore des photos"]:
        assert photo_request(message, history) == (True, history[0]["content"])
        assert photo_page(message, history) == 1


def test_mots_sans_demande_visuelle():
    for message in ["Un paysage pittoresque", "A picturesque street", "La photographie"]:
        assert not should_fetch_images(message)
        assert photo_request(message, []) == (False, "")


def test_sujet_et_lieu_exiges():
    from services.photo_search import relevant_image_evidence

    assert not relevant_image_evidence("Dakar pirogue", "Dakar skyline.jpg")
    assert not relevant_image_evidence("Dakar pirogue", "Pirogues de Saly.jpg")
    assert relevant_image_evidence("Dakar pirogue", "Pirogues_de_Dakar.jpg")
    assert relevant_image_evidence("Dakar plage", "Beach in Dakar.jpg")


def test_galerie_precise_sans_repli_sur_la_ville():
    import logging
    from services.image_topics import fetch_topic_images

    calls = []
    result = fetch_topic_images(
        "photos de pirogues à Dakar", {"places": [{"name": "Dakar"}]},
        normalize=_normalize, should_fetch_images=should_fetch_images,
        topic_wikipedia_titles=lambda *_: [],
        fetch_article_images=lambda title, limit: [{"url": "article-ville"}],
        fetch_commons_images=lambda title, limit: calls.append(title) or [],
        fetch_city_image=lambda title: {"url": "ville"},
        image_proxy_url=str, logger=logging.getLogger(__name__),
    )
    assert calls == ["Dakar pirogue"]
    assert result is None
