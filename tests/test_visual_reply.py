"""Recherche visuelle avec flux découpé, sans appel réseau."""
import logging
from unittest.mock import patch

from services.chat_payload_service import photo_request, photo_page
from services.visual_reply import VisualReply


def test_lieu_seul_sans_mot_photo():
    for text, place in [("Montre-moi Dakar", "Dakar"), ("Montre moi Saly !", "Saly"),
                        ("Show me Gorée", "Gorée"), ("Won ma Saint-Louis", "Saint-Louis")]:
        assert photo_request(text, []) == (True, "photos de " + place)
        history = [{"role": "user", "content": text}]
        assert photo_page("Encore des photos", history) == 1
    for text in ("Montre-moi comment aller à Dakar", "Show me the price of a taxi", "Parle-moi de Saly"):
        assert not photo_request(text, [])[0]


def _visual(message):
    return VisualReply({"visual_enabled": True, "message": message}, logging.getLogger(__name__))


def test_sujet_libre_et_flux_decoupe():
    visual = _visual("J’aimerais voir les tissus de Thiès")
    for fragment in ["[", "[VU", "E:tissus", " de Thiès]", "]"]:
        assert visual.feed(fragment) == ""
    with patch("services.visual_reply.fetch_commons_images", return_value=[
        {"alt": "Ville de Thiès"}, {"alt": "Tissus de Thies"}, {"alt": "Tissus de Dakar"}
    ]) as fetch:
        reply, photos = visual.resolve(visual.pending, None)
    assert fetch.call_args.args[0] == "tissus de Thiès"
    assert reply == "Photos de tissus de Thiès"
    assert [photo["alt"] for photo in photos] == ["Tissus de Thies"]


def test_texte_ordinaire_transmis_sans_attendre():
    visual = _visual("Comment aller à Saly ?")
    assert not visual.feed("\n").strip()
    assert visual.feed("Prends") == "Prends"
    assert visual.feed(" le bus") == " le bus"
    visual = _visual("Lien")
    assert visual.feed("[") == ""
    assert visual.feed("Guide]") == "[Guide]"


def test_requete_inventee_ou_lien_ecarte():
    for marker in ["[[VUE:Dakar]]", "[[VUE:https://example.com]]", "[[VUE:Saly"]:
        reply, photos = _visual("Je veux découvrir Saly").resolve(marker, [], lambda _: [{"url": "wrong"}])
        assert not photos and "Que veux-tu" in reply


def test_absence_de_resultat_ne_montre_pas_une_autre_ville():
    reply, photos = _visual("Je veux découvrir Saly").resolve(
        "[[VUE:Saly]]", [{"alt": "Dakar"}], lambda _: []
    )
    assert not photos and "pas trouvé" in reply
