"""Repère « teranga » : ce que veut dire le mot (services/facts/teranga.py).

« Teranga ça veut dire quoi ? » (banc d'essai) restait sans réponse quand l'IA est en panne : rien dans la base.
Le nom du site (« Teranga AI », « Teranga Hôtes »), un hôtel ou les Lions de la Teranga n'ajoutent rien.
"""

import os

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from services.fallback_answer import knowledge_fallback  # noqa: E402
from services.practical_facts import matching_topics  # noqa: E402

MEANING = "mot wolof qui se traduit par « hospitalité »"


@pytest.mark.parametrize("question", [
    "Teranga ça veut dire quoi ?",
    "Que veut dire teranga ?",
    "C'est quoi la teranga ?",
    "La teranga sénégalaise, c'est quoi exactement ?",
    "What does teranga mean?",
    "Signification du mot teraanga",
])
def test_question_sur_le_mot(question):
    assert "teranga" in matching_topics(question)


@pytest.mark.parametrize("question", [
    "Qu'est-ce que Teranga AI ?",
    "Teranga AI ça veut dire quoi ?",
    "Comment marche Teranga Hôtes ?",
    "L'hôtel Teranga à Saly est bien ?",
    "Les Lions de la Teranga jouent quand ?",
    "Merci Teranga",
])
def test_le_nom_du_site_un_hotel_ou_les_lions_n_ajoutent_rien(question):
    assert "teranga" not in matching_topics(question)


def test_le_chat_en_panne_repond():
    text = knowledge_fallback("Teranga ça veut dire quoi ?", [], [], "fr")
    assert text and MEANING in text and "\nTeranga\n" in text  # titre du sujet, pas « Repères pratiques »


@pytest.mark.parametrize("previous, message, absent", [
    (("que voir a gorée",), "Que veut dire la teranga ?", {"Île de Gorée"}),
    (("visiter le lac rose",), "Que signifie le mot teranga ?", {"Lac Rose / Lac Retba"}),
    # Limite connue : « Teranga ça veut dire quoi ? » garde le lieu du fil, car « ça » compte partout comme un renvoi
    # au tour précédent (« Ça coûte combien ? », services/intelligence.py). Le repère est donné à l'IA dans les deux cas.
])
def test_un_nouveau_sujet_ne_garde_pas_le_lieu_du_fil(previous, message, absent):
    """Relecture de la PR #764 : « teranga » est un repère national ; le lieu du tour précédent ne doit pas rester
    dans le contexte de l'IA (services/chat_payload_service.py, _NATIONAL_TOPICS)."""
    from test_contexte_par_sujet import places, site

    found = places(site(*previous, message))
    assert not absent & set(found), found
