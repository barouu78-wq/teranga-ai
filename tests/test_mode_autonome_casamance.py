"""Mode autonome (IA en panne) : « Que faire en Casamance ? » reçoit les trois régions de la Casamance.

Mesure du 8 décembre 2026 : sans IA, « Que faire en Casamance ? » restait sans réponse. La Casamance n'est pas une
région administrative : les dossiers de Ziguinchor, Sédhiou et Kolda se présentent comme Basse-, Moyenne- et
Haute-Casamance. Leurs textes sont repris tels quels, avec le lien vers le guide de chaque région.
Quand l'IA marche, la question lui reste (aucune réponse prête : tests/test_reponse_seule_regions.py, décision
du propriétaire du 31 octobre 2026) ; accord du propriétaire pour ce secours le 8 décembre 2026.
"""

import os

os.environ.setdefault("OPENAI_API_KEY", "test-key")

import app as app_module  # noqa: E402
from services.fallback_answer import knowledge_fallback  # noqa: E402
from services.quick_answers import quick_answer  # noqa: E402

KNOWLEDGE = app_module.SENEGAL_KNOWLEDGE
PLACES, DISHES = KNOWLEDGE["places"], KNOWLEDGE["dishes"]


def _reply(question, lang="fr"):
    return knowledge_fallback(question, PLACES, DISHES, lang, people=app_module.SENEGAL_PEOPLE, knowledge=KNOWLEDGE)


def _region(name):
    return next(r for r in KNOWLEDGE["regions"] if r["name"] == name)


def test_que_faire_en_casamance_donne_les_trois_regions():
    text = _reply("Que faire en Casamance ?")
    assert text and "Casamance : ses trois régions" in text
    for name, slug in (("Ziguinchor", "ziguinchor"), ("Sédhiou", "sedhiou"), ("Kolda", "kolda")):
        region = _region(name)
        assert region["regional_dossier"]["identity"] in text  # texte de la base, tel quel
        assert f"teranga-ai.fr/regions/{slug}" in text
    assert "Dakar" not in text.split("\n", 1)[1]  # aucune autre région


def test_en_anglais_le_titre_signale_un_texte_en_francais():
    assert "(text in French)" in _reply("What to do in Casamance?", "en")


def test_un_lieu_de_casamance_nomme_garde_sa_fiche_seule():
    text = _reply("Que voir au Cap Skirring en Casamance ?")
    assert "Cap Skirring" in text and _region("Kolda")["regional_dossier"]["identity"] not in text


def test_quand_l_ia_marche_la_question_lui_reste():
    assert quick_answer({"message": "Que faire en Casamance ?", "language": "fr"}, {}) is None


def test_une_sous_region_nommee_ne_donne_qu_elle():
    """Relecture de la PR #759 : « Basse-Casamance » renvoyait aussi Kolda et Sédhiou."""
    identities = {name: _region(name)["regional_dossier"]["identity"] for name in ("Ziguinchor", "Sédhiou", "Kolda")}
    for question, kept in (("Que visiter en Basse-Casamance ?", "Ziguinchor"),
                           ("Que faire en moyenne Casamance ?", "Sédhiou"),
                           ("Parle-moi de la Haute Casamance", "Kolda")):
        text = _reply(question)
        assert identities[kept] in text
        assert all(identity not in text for name, identity in identities.items() if name != kept)
        assert "trois régions" not in text
