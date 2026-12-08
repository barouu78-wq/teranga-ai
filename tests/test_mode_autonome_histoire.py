"""Mode autonome (IA en panne) : personnalités, dossiers d'histoire et phrases wolof/pulaar de la base.

Mesure du 8 décembre 2026 sur les 159 questions des bancs d'essai : sans IA payante, le chat ne savait rien
répondre à 12 questions en français (Lat Dior, Cheikh Anta Diop, royaume du Cayor, « merci en wolof »…),
alors que ces fiches sont dans la base et données à l'IA. Elles sont maintenant reprises telles quelles.
"""

import os

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

import app as app_module  # noqa: E402
from services.fallback_answer import MAX_DOSSIER_CHARS, MAX_PEOPLE, knowledge_fallback  # noqa: E402

KNOWLEDGE = app_module.SENEGAL_KNOWLEDGE
PEOPLE = app_module.SENEGAL_PEOPLE
PLACES = KNOWLEDGE["places"]
DISHES = KNOWLEDGE["dishes"]


def _reply(question, lang="fr"):
    return knowledge_fallback(question, PLACES, DISHES, lang, people=PEOPLE, knowledge=KNOWLEDGE)


def _fiche(name):
    person = next(p for p in PEOPLE if p["name"] == name)
    return person["text"].split("\n", 1)[0].strip()


@pytest.mark.parametrize("question, name", [
    ("Qui est Lat Dior ?", "Lat Dior Ngoné Latyr Diop"),
    ("Qui était Cheikh Anta Diop ?", "Cheikh Anta Diop"),
    ("Parle-moi de Senghor", "Léopold Sédar Senghor"),
    ("Aline Sitoe Diatta, c'est qui ?", "Aline Sitoe Diatta"),
])
def test_personnalite_nommee_fiche_reprise_telle_quelle(question, name):
    text = _reply(question)
    assert text.startswith("L'assistant IA est momentanément indisponible")
    assert "Personnalités" in text and _fiche(name) in text


def test_personnalite_en_anglais_signale_un_texte_en_francais():
    text = _reply("Who was Cheikh Anta Diop?", "en")
    assert "Notable people (text in French)" in text and _fiche("Cheikh Anta Diop") in text


@pytest.mark.parametrize("question", ["Qui est El Hadji ?", "La famille Diop", "How tall is it?"])
def test_un_mot_partage_ou_courant_ne_designe_personne(question):
    """« El Hadji » et « Diop » appartiennent à plusieurs noms ; « tall » est un mot anglais courant."""
    assert "Personnalités" not in (_reply(question) or "") and "Notable people" not in (_reply(question) or "")


def test_au_plus_deux_personnalites():
    text = _reply("Senghor, Wade et Macky Sall : qui a fait quoi ?")
    # Une fiche commence par « • Nom (période) : » ; une autre fiche peut citer le nom dans son texte.
    fiches = [name for name in ("Léopold Sédar Senghor", "Abdoulaye Wade", "Macky Sall") if f"• {name} (" in text]
    assert len(fiches) == MAX_PEOPLE


def test_dossier_d_histoire_du_cayor():
    text = _reply("Histoire du royaume du Cayor")
    dossier = next(d for d in KNOWLEDGE["history_dossiers"] if d["title"].startswith("Royaume du Cayor"))
    assert f"Histoire — {dossier['title']}" in text
    assert dossier["sections"][0] in text  # partie entière, sans rien changer


def test_dossier_long_coupe_entre_deux_parties_jamais_au_milieu():
    dossier = next(d for d in KNOWLEDGE["history_dossiers"] if d["title"].startswith("Fouta-Toro"))
    text = _reply("Raconte l'histoire du Fouta-Toro")
    kept = [section for section in dossier["sections"] if section in text]
    assert kept == dossier["sections"][:len(kept)] and 0 < len(kept) < len(dossier["sections"])
    assert sum(len(section) for section in kept[1:]) <= MAX_DOSSIER_CHARS


def _dossier(prefix):
    return next(d for d in KNOWLEDGE["history_dossiers"] if d["title"].startswith(prefix))


def test_le_fouta_d_aujourd_hui_n_est_pas_remplace_par_l_histoire_du_royaume():
    """Relecture de la PR #754 : « fouta » est un mot-clé des deux dossiers ; le premier seul (le royaume) était repris."""
    today = _dossier("Le Fouta aujourd'hui")
    text = _reply("Le Fouta aujourd'hui, c'est comment ?")
    assert f"Histoire — {today['title']}" in text and today["sections"][0] in text


def test_le_dossier_qui_cite_le_plus_de_mots_cles_l_emporte():
    royaume, today = _dossier("Fouta-Toro"), _dossier("Le Fouta aujourd'hui")
    text = _reply("Qui étaient les almamys du Fouta ?")  # « almamys » + « fouta » contre « fouta » seul
    assert f"Histoire — {royaume['title']}" in text and today["title"] not in text


def test_deux_dossiers_a_egalite_partagent_la_limite():
    text = _reply("Parle-moi du Fouta")
    kept = [s for d in KNOWLEDGE["history_dossiers"] for s in d["sections"] if s in text]
    assert _dossier("Fouta-Toro")["title"] in text and _dossier("Le Fouta aujourd'hui")["title"] in text
    assert sum(len(s) for s in kept) <= MAX_DOSSIER_CHARS + max(len(d["sections"][0]) for d in KNOWLEDGE["history_dossiers"])


def test_phrases_wolof_quand_la_question_nomme_le_wolof():
    text = _reply("Comment dire merci en wolof ?")
    assert "Phrases utiles en wolof" in text and "Jërëjëf = Merci" in text


def test_phrases_wolof_traduites_en_anglais():
    text = _reply("How do I say thank you in Wolof?", "en")
    assert "Useful Wolof phrases" in text and "Jërëjëf = Thank you" in text


def test_phrases_pulaar():
    phrase = KNOWLEDGE["pulaar_phrases"][0]
    assert f"{phrase['pu']} = {phrase['fr']}" in _reply("Quelques mots en pulaar ?")


def test_sans_ces_donnees_le_comportement_reste_celui_d_avant():
    """Appel sans people ni knowledge (anciens appelants) : rien ne change."""
    assert knowledge_fallback("Qui est Lat Dior ?", PLACES, DISHES) is None


def test_le_chat_en_panne_repond_sur_lat_dior(monkeypatch):
    from test_fallback_answer import _post

    data = _post(monkeypatch, "Qui est Lat Dior ? panne json", json_mode=True).get_json()
    assert data["degraded"] is True
    assert _fiche("Lat Dior Ngoné Latyr Diop") in data["reply"]
