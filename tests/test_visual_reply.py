"""Recherche visuelle avec flux découpé, sans appel réseau."""
import json
import logging
import os
from types import SimpleNamespace
from unittest.mock import patch

from services.chat_payload_service import photo_request, photo_page
from services.visual_reply import VisualReply

os.environ.setdefault("OPENAI_API_KEY", "test-key")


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


def _flux(message, fragments):
    """Texte affiché pendant le flux, puis ce qui reste retenu à la fin."""
    visual = _visual(message)
    shown = "".join(visual.feed(fragment) for fragment in fragments)
    return visual, shown


def test_signal_apres_une_phrase_jamais_affiche_et_photos_trouvees():
    visual, shown = _flux("Montre les tissus de Thiès", ["Avec plaisir ! ", "[", "[VUE:tissus", " de Thiès]", "]"])
    assert shown == "Avec plaisir ! "
    reply, photos = visual.resolve(visual.pending, None, lambda subject: [{"alt": subject}])
    assert reply == "Photos de tissus de Thiès" and photos == [{"alt": "tissus de Thiès"}]


def test_signal_entoure_de_texte_dans_une_reponse_entiere():
    reply, photos = _visual("Montre les tissus de Thiès").resolve(
        "Avec plaisir !\n[[VUE:tissus de Thiès]]\nBonne visite.", None, lambda subject: [{"alt": subject}])
    assert "VUE" not in reply and "[[" not in reply and photos


def test_crochets_ordinaires_et_texte_apres_le_signal():
    visual, shown = _flux("Un lien", ["Voir [", "le guide] et [[", "note]] fin"])
    assert shown + visual.pending == "Voir [le guide] et [[note]] fin" and not visual.pending
    visual, shown = _flux("Montre les tissus de Thiès", ["Oui [[VUE:tissus de Thiès]] et", " voilà"])
    assert shown == "Oui " and "et voilà" in visual.pending


def test_le_chat_montre_les_photos_quand_le_signal_suit_une_phrase(monkeypatch):
    import app as app_module

    def create_response(payload, stream=False):
        for delta in ("Avec plaisir ! ", "[[VUE:tissus", " de Thiès]]"):
            yield SimpleNamespace(type="response.output_text.delta", delta=delta)
        yield SimpleNamespace(type="response.completed", response=SimpleNamespace(
            output_text="Avec plaisir ! [[VUE:tissus de Thiès]]", sources=[], status="completed"))

    monkeypatch.setitem(app_module._CHAT_SERVICE, "create_response", create_response)
    client, base = app_module.app.test_client(), "https://teranga-ai.fr"
    token = client.get("/csrf", base_url=base).get_json()["token"]
    client.set_cookie("teranga_csrf", token, domain="teranga-ai.fr")
    message = "Je rêve de découvrir les tissus de Thiès"
    with patch("services.visual_reply.fetch_commons_images", return_value=[{"alt": "Tissus de Thies", "url": "u"}]):
        response = client.post("/chat", json={"message": message, "history": [], "language": "fr", "audience": "tourist"},
                               headers={"X-CSRF-Token": token, "Origin": base}, base_url=base,
                               environ_base={"REMOTE_ADDR": "198.51.100.231"})
        events = [json.loads(line) for line in response.get_data(as_text=True).splitlines() if line.strip()]
    assert "".join(e.get("d", "") for e in events) == "Avec plaisir ! Photos de tissus de Thiès"
    assert [photo["alt"] for e in events for photo in e.get("img") or []] == ["Tissus de Thies"]
    assert events[-1].get("done") is True

