"""Mode autonome (IA en panne) : « Comment négocier au marché ? » reçoit les conseils de la base.

Mesure du 8 décembre 2026 sur les bancs d'essai : sans IA, « Comment négocier au marché ? » et « Entraîne-moi à
marchander » restaient sans réponse, alors que la fiche « markets_bargaining » de data/senegal_knowledge.json
(savoir-vivre, méthode, phrases wolof) est déjà donnée à l'IA. Elle est reprise telle quelle, sans aucun prix.
Même détection que l'IA (services/guide_modes.py) : un loyer, un vol au marché ou le marché du travail n'ajoutent rien.
"""

import os

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

import app as app_module  # noqa: E402
from services.fallback_answer import knowledge_fallback  # noqa: E402

KNOWLEDGE = app_module.SENEGAL_KNOWLEDGE
MODULE = KNOWLEDGE["knowledge_modules"]["markets_bargaining"]


def _reply(question, lang="fr"):
    return knowledge_fallback(question, KNOWLEDGE["places"], KNOWLEDGE["dishes"], lang,
                              people=app_module.SENEGAL_PEOPLE, knowledge=KNOWLEDGE) or ""


@pytest.mark.parametrize("question", ["Comment négocier au marché ?", "Entraîne-moi à marchander"])
def test_conseils_de_la_base_tels_quels(question):
    text = _reply(question)
    assert "Négocier au marché" in text
    assert MODULE["stable_knowledge"][0] in text and MODULE["stable_knowledge"][1] in text
    assert "« Ñaata la ? » = C'est combien ?" in text
    assert MODULE["price_method"][1] in text  # « Comparer dans deux ou trois boutiques… »
    # « price_method » contient aussi une consigne pour l'IA : jamais montrée au lecteur.
    assert "ne cite pas" not in text and "donne la méthode" not in text and "Taxis" not in text


def test_en_anglais_le_titre_signale_un_texte_en_francais():
    assert "(text in French)" in _reply("How to haggle at the market?", "en")


@pytest.mark.parametrize("question", ["Négocier mon loyer", "Le marché du travail au Sénégal",
                                      "On m'a volé mon sac au marché Sandaga"])
def test_pas_de_conseils_de_marchandage_hors_sujet(question):
    assert "Négocier au marché" not in _reply(question)
