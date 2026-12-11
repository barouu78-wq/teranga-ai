"""Noms courants des lieux : « Rufisque » (fiche « Vieux Rufisque ») et « mégalithes » (Sine Ngayène).

Mesure du 8 décembre 2026 sur les questions des bancs d'essai : quand l'IA est en panne, le chat ne
reconnaissait ni « Que voir à Rufisque ? » ni « Les mégalithes du Sénégal », alors que les fiches existent.
Un lieu cité par son nom passe avant un lieu trouvé par un alias : « les mégalithes de Wanar » reste Wanar.
"""

import os

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

import app as app_module  # noqa: E402
from services.fallback_answer import knowledge_fallback  # noqa: E402
from services.places import mentioned_places  # noqa: E402

PLACES = app_module.SENEGAL_KNOWLEDGE["places"]
DISHES = app_module.SENEGAL_KNOWLEDGE["dishes"]


def _first(question):
    found = mentioned_places(question, PLACES, limit=1)
    return found[0]["id"] if found else None


@pytest.mark.parametrize("question, place_id", [
    ("Que voir à Rufisque ?", "rufisque"),
    ("Le vieux Rufisque, ça vaut le coup ?", "rufisque"),
    ("Les mégalithes du Sénégal", "sine-ngayene"),
    ("Où voir les cercles mégalithiques ?", "sine-ngayene"),
    ("Where are the Senegambian stone circles?", "sine-ngayene"),
    ("Les mégalithes de Wanar", "wanar"),          # nom cité : il passe avant l'alias
    ("Cercles mégalithiques de Wanar", "wanar"),
    # Lieu exclu ou simple repère : son nom ne le fait pas passer devant (relecture de la PR #756).
    ("Les mégalithes sauf Wanar", "sine-ngayene"),
    ("Les mégalithes, pas Wanar", "sine-ngayene"),
    ("Stone circles except Wanar", "sine-ngayene"),
])
def test_lieu_reconnu_par_son_nom_courant(question, place_id):
    assert _first(question) == place_id


def test_le_chat_en_panne_repond_sur_rufisque_et_les_megalithes():
    rufisque = knowledge_fallback("Que voir à Rufisque ?", PLACES, DISHES, "fr")
    assert rufisque and "Vieux Rufisque" in rufisque
    megalithes = knowledge_fallback("Les mégalithes du Sénégal", PLACES, DISHES, "fr")
    assert megalithes and "Sine Ngayène" in megalithes and "patrimoine mondial" in megalithes
