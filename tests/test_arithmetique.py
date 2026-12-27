"""Une expression seule peut recevoir une réponse exacte, même quand le quota IA est épuisé."""
import json

import pytest

from services.quick_answers import quick_answer


@pytest.mark.parametrize("question,langue,resultat", [
    ("Combien font 17 x 13 ?", "fr", "221"),
    ("Calcule : 2 + 3 × 4", "fr", "14"),
    ("(2 + 3) * 4 =", "fr", "20"),
    ("0,1 + 0,2", "fr", "0,3"),
    ("-2 × (3 − 8)", "fr", "10"),
    ("30 ÷ 4 ÷ 2", "fr", "3,75"),
    ("10-3-2", "fr", "5"),
    ("8/2/2", "fr", "2"),
    ("12-4/10", "fr", "11,6"),
    ("10x2", "fr", "20"),
    ("1/3 + 1/6", "fr", "0,5"),
    ("10 / 3", "fr", "10/3"),
    ("What is 0.1 + 0.2?", "en", "0.3"),
    ("Calculate (10 - 12) / 5", "en", "-0.4"),
    ("25 000 + 5 000", "fr", "30000"),
    ("15 % de 250", "fr", "37,5"),
    ("12.5% of 80", "en", "10"),
])
def test_arithmetique(question, langue, resultat):
    reponse = quick_answer({"message": question, "language": langue},
                           {"history": [{"role": "user", "content": question}]})
    assert reponse and reponse["reply"].endswith(" = " + resultat)


@pytest.mark.parametrize("question", [
    "Explique pourquoi 3 + 4 = 7", "Calcule 4 + 8 et explique chaque étape", "2x + 3 = 11",
    "Quelle heure est-il ?", "25000 FCFA + 300 euros", "2026-12-20", "12/05/2026", "12:30", "1,250 + 2",
    "12/05/26", "0x10 + 1", "1 / 0 +", "(1 / 0", "1 / 0 + 1,250",
    "2x + 3", "3 +", "2(3+4)", "(2+3", "32..5+1", "2 3 + 4", "2e5 + 6", "2**999", "2; afficher(5)", "4 % 3",
    "(" * 100 + "1+2" + ")" * 100, "1+" * 90 + "1", "9" * 60 + "+2",
])
def test_la_demande_reste_au_modele_si_elle_est_ambigue_ou_depasse_les_limites(question):
    assert quick_answer({"message": question, "language": "fr"}, {}) is None


@pytest.mark.parametrize("question", [
    "77-123-45-67", "77-123-45-67 ?", "33-821-00-00", "77/123/45/67", "06-12-34-56-78",  # numéros de téléphone
    "2026-2027", "2026/2027", "2026 - 2027 ?", "1960-2000",  # années scolaires, périodes
    "24/7", "What is 24/7?", "7/7", "5/7 ?",  # disponibilité
    "9-18", "8-17", "18-25 ?", "4-4-2", "10-12",  # horaires, âges, schéma de jeu
])
def test_un_telephone_une_periode_ou_24_7_ne_sont_pas_des_calculs(question):
    assert quick_answer({"message": question, "language": "fr"}, {}) is None


@pytest.mark.parametrize("question,resultat", [
    ("Combien font 2027 - 1960 ?", "67"), ("2027-1960 =", "67"), ("1000 - 200 - 300", "500"),
    ("Calcule 5000-1200-300", "3500"), ("2026 + 1", "2027"), ("2026/2", "1013"),
    ("9 - 18", "-9"), ("Calcule 9-18", "-9"), ("9-18 =", "-9"), ("18-9", "9"), ("35/7", "5"),
])
def test_une_vraie_demande_de_calcul_reste_calculee(question, resultat):
    assert quick_answer({"message": question, "language": "fr"}, {})["reply"].endswith(" = " + resultat)


def test_division_par_zero():
    assert "division par zéro" in quick_answer({"message": "1 / (3 - 3)"}, {})["reply"].lower()


@pytest.mark.parametrize("json_mode", [False, True])
def test_calcul_direct_sans_quota(monkeypatch, json_mode):
    import app as serveur
    from tests.test_fallback_answer import _client_post

    def interdit():
        pytest.fail("un calcul direct ne consomme aucune unité IA")

    monkeypatch.setattr(serveur.AI_BUDGET, "take", interdit)
    response = _client_post("Combien font 17 × 13 ?", json_mode=json_mode, ip="203.0.113.184")
    assert response.status_code == 200
    if json_mode:
        texte = response.get_json()["reply"]
    else:
        texte = "".join(json.loads(line).get("d", "") for line in response.get_data(as_text=True).splitlines())
    assert texte.endswith(" = 221")


def test_aucune_reponse_rapide_pour_un_fichier_ou_une_conversation():
    assert quick_answer({"message": "2 + 2", "fichier_nom": "devoir.pdf"}, {}) is None
    historique = [{"role": "user", "content": "Traduis en espagnol toutes mes questions."}]
    assert quick_answer({"message": "2 + 2"}, {"history": historique}) is None
