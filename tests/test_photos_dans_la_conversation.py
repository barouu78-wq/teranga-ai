"""Le mot « photo » ne suffit pas à remplacer la réponse par une galerie.

Journaux du 31 décembre 2026 : « Oui avec des photo », en réponse à Teranga, a été cherché tel quel sur Wikimedia et a
donné « Je n'ai pas trouvé de photo fiable ». Le même raccourci répondait par une galerie à « Fais-moi un itinéraire de
3 jours à Saly avec des photos » (sans itinéraire) et à « photo d'identité pour le passeport, quel format ? ».
"""

import os

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from services.chat_payload_service import photo_page, photo_request  # noqa: E402
from services.image_topics import _build_primary_query  # noqa: E402
from services.images import _normalize  # noqa: E402
from services.web_policy import should_use_web  # noqa: E402


def fil(*questions):
    """Une conversation : chaque question, puis une réponse sans proposition de photos."""
    return [turn for q in questions for turn in ({"role": "user", "content": q}, {"role": "assistant", "content": "Voici l'essentiel."})]


@pytest.mark.parametrize("demande", [
    "Oui avec des photo", "oui des photos", "Oui je veux des photos", "avec des photos", "des photos", "photos ?",
    "tu as des photos ?", "As-tu de belles photos ?", "envoie moi des photos stp", "montre moi des photos",
    "Je veux voir des photos", "et les photos ?", "Peux-tu me montrer des photos s'il te plaît ?", "Je peux voir en photo ?",
    "show me pictures", "do you have photos?", "Can I see some photos please?", "nataal yi",
])
def test_une_demande_sans_sujet_prend_celui_de_la_conversation(demande):
    assert photo_request(demande, fil("Parle-moi de Lompoul")) == (True, "photos : Parle-moi de Lompoul")
    assert photo_page(demande, fil("Parle-moi de Lompoul")) == 0


def test_le_sujet_est_cherche_avant_les_relances_et_les_remerciements():
    assert photo_request("des photos", fil("Parle-moi de Lompoul", "Comment y aller ?")) == (True, "photos : Parle-moi de Lompoul")
    assert photo_request("des photos", fil("Parle-moi de Lompoul", "Merci")) == (True, "photos : Parle-moi de Lompoul")
    # Un nouveau sujet remplace l'ancien.
    assert photo_request("des photos", fil("Parle-moi de Saly", "C'est quoi le thiéboudienne ?")) == (True, "photos : C'est quoi le thiéboudienne ?")


def test_sans_conversation_ni_sujet_ce_sont_des_photos_du_senegal():
    for demande in ("montre moi des photos", "Oui avec des photo", "show me pictures"):
        assert photo_request(demande, []) == (True, "photos du Sénégal")


def test_apres_une_galerie_une_demande_sans_sujet_montre_la_suite():
    galerie = [{"role": "user", "content": "photos de Saly"}, {"role": "assistant", "content": "Voici quelques photos pour « Saly »."}]
    assert photo_request("montre moi des photos", galerie) == (True, "photos de Saly")
    assert photo_page("montre moi des photos", galerie) == 1


@pytest.mark.parametrize("demande,lieu", [
    ("photos de la plage", "Parle-moi de Saly"),
    ("des photos du marché", "Parle-moi de Saint-Louis"),
    ("show me photos of the beach", "Tell me about Saly"),
])
def test_la_plage_est_celle_du_lieu_dont_on_parle(demande, lieu):
    from services.intelligence import detect_location

    trouve, requete = photo_request(demande, fil(lieu))
    assert trouve and requete.startswith(demande) and detect_location(requete) == detect_location(lieu)


@pytest.mark.parametrize("demande", ["photos de pirogues", "photos de Gorée", "Oui avec des photos de Gorée", "photos du marché Kermel"])
def test_un_sujet_nomme_reste_celui_de_la_demande(demande):
    assert photo_request(demande, fil("Parle-moi de Saly")) == (True, demande)


@pytest.mark.parametrize("question", [
    "Fais-moi un itinéraire de 3 jours à Saly avec des photos", "Parle-moi de Gorée avec des photos",
    "Raconte l'histoire de Gorée et montre des photos", "Plan a 5 days trip in Senegal with pictures",
    "Donne-moi la recette du yassa avec une photo", "Explique la lutte sénégalaise avec des images",
])
def test_une_question_avec_photos_recoit_aussi_sa_reponse(question):
    assert photo_request(question, []) == (False, "")


SUR_LA_PHOTO = [
    "Comment prendre de belles photos au lac Rose ?", "Ai-je le droit de prendre des photos des gens ?",
    "Où développer des photos à Dakar ?", "photo d'identité pour le passeport, quel format ?",
    "Combien de photos d'identité pour la carte d'identité ?", "Je cherche un photographe et un studio photo à Dakar",
    "Peut-on faire des photos au marché Sandaga ?", "Can I take pictures of the presidential palace?",
    "Quel appareil photo emporter au Djoudj ?", "Écris une légende pour ma photo de Gorée",
]


@pytest.mark.parametrize("question", SUR_LA_PHOTO)
def test_une_question_sur_la_photo_n_est_pas_une_galerie(question):
    assert photo_request(question, fil("Parle-moi de Dakar")) == (False, "")


@pytest.mark.parametrize("demande", [
    "Où trouver des photos de Saly ?", "Quelles photos as-tu de Gorée ?", "Fais voir des photos de Dakar", "photos d'hôtels à Saly",
])
def test_ces_demandes_restent_des_galeries(demande):
    assert photo_request(demande, []) == (True, demande)


def _payload(message, history=()):
    import app as app_module

    with app_module.app.test_request_context("/chat", method="POST", json={"message": message, "history": list(history), "language": "fr"}):
        payload, error = app_module.parse_chat_payload()
    assert error is None
    return payload


def _plan(payload):
    from services.orchestrator import build_agent_plan

    return build_agent_plan(payload, model="modele", complex_model="modele")


def test_l_itineraire_arrive_avec_ses_photos():
    payload = _payload("Fais-moi un itinéraire de 3 jours à Saly avec des photos")
    assert payload["photo_only"] is False and payload["planner"]
    assert _plan(payload).use_images is True
    # Sans le demander, un itinéraire reste sans galerie, comme avant.
    assert _plan(_payload("Fais-moi un itinéraire de 3 jours à Saly")).use_images is False


@pytest.mark.parametrize("question", SUR_LA_PHOTO)
def test_une_question_sur_la_photo_n_ajoute_pas_de_galerie(question):
    payload = _payload(question)
    assert payload["photo_only"] is False and _plan(payload).use_images is False


def test_la_requete_ne_garde_pas_la_tournure_de_la_question():
    def requete(question):
        return _build_primary_query("photos : " + question, [], [], _normalize)

    assert requete("Parle-moi de la lutte sénégalaise").startswith("lutte")
    assert requete("C'est quoi le sabar ?").startswith("sabar")
    assert requete("Tell me about the kora").startswith("kora")


def test_voir_des_photos_ne_lance_pas_une_recherche_web():
    """Les photos viennent de la galerie du site : la recherche web de l'IA (10 s) n'en rapporte aucune."""
    for question in ("Parle-moi de Gorée avec des photos", "Explique le sabar avec des images", "À quoi ressemble un baobab ?"):
        assert should_use_web(question) is False
