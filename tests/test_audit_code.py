"""Régressions de l'audit de code : chaque test décrit une entrée réelle qui donnait un résultat faux."""

import os

os.environ.setdefault("OPENAI_API_KEY", "test-key")

import app as app_module  # noqa: E402
from services import youth_projects  # noqa: E402
from services.error_pages import redirect_target  # noqa: E402
from services.text import clean_answer  # noqa: E402
from services.youth_opportunities import find_youth_opportunities  # noqa: E402
from services.youth_projects import build_project_brief  # noqa: E402


def test_clean_answer_keeps_multiplication_signs():
    calcul = "Calcul : 2 adultes * 3 nuits * 45 000 FCFA = 270 000 FCFA"
    assert clean_answer(calcul) == calcul
    # Le vrai italique est toujours retiré, y compris collé à la ponctuation.
    assert clean_answer("Un *très* beau lieu, *vraiment*.") == "Un très beau lieu, vraiment."
    # Les puces en « * » deviennent des « • ».
    assert clean_answer("* Plage\n* Marché") == "• Plage\n• Marché"


def test_clean_answer_keeps_underscores_inside_identifiers():
    # Identifiants, adresses e-mail et noms de fichier contiennent des « _ » qui ne sont pas de l'italique.
    assert clean_answer("Instagram : @teranga_ai_sn") == "Instagram : @teranga_ai_sn"
    assert clean_answer("Écris à jean_pierre_diop@exemple.sn") == "Écris à jean_pierre_diop@exemple.sn"
    assert clean_answer("Fichier ma_liste_courses.pdf") == "Fichier ma_liste_courses.pdf"
    # Le vrai italique en « _ » est toujours retiré.
    assert clean_answer("Un mot _souligné_ ici (_aussi_).") == "Un mot souligné ici (aussi)."


def test_unknown_address_with_a_line_break_is_a_404_not_a_server_error():
    client = app_module.app.test_client()
    # Sondes d'injection d'en-tête (« %0d%0a ») : la majuscule pousse le site à chercher la
    # version en minuscules, qui existe, puis à rediriger vers une adresse contenant le saut de ligne.
    for path in ("/LIEUX/goree%0d%0aX-Test:1", "/Static/a%0Ab", "/Lieux/a%0Db"):
        response = client.get(path, base_url="https://teranga-ai.fr")
        assert response.status_code in (301, 404), (path, response.status_code)
        assert "\n" not in response.headers.get("Location", "") and "\r" not in response.headers.get("Location", "")


def test_project_goal_uses_french_thousands_separators():
    brief = build_project_brief(idea="Vendre du jus de bissap", budget_fcfa="500 000 FCFA", goal_fcfa="2 millions")
    assert "500 000 FCFA" in brief["next_action"]
    assert brief["tracking"]["objective"] == "Atteindre 2 000 000 FCFA."


def test_project_helpers_do_not_process_a_huge_text_field():
    # /api/projects/* n'ont pas de limite de débit et reçoivent jusqu'à 4 Mo : une chaîne géante
    # (budget, étape, ville…) ne doit pas être normalisée caractère par caractère (≈ 1 s de CPU).
    assert len(youth_projects._normalize("é" * 100_000)) <= 2000
    assert youth_projects._money_amount("12 500 FCFA " + "x" * 100_000) == 12500
    projet = {"stage": "x" * 100_000, "category": "y" * 100_000, "city": "z" * 100_000}
    assert youth_projects.advance_project_stage(projet)["stage"] == "validation"
    assert len(youth_projects.build_project_matches(projet)["city"]) <= 80


def test_nationwide_programs_are_listed_whatever_the_city():
    # BE YES est ouvert dans les 14 régions : un jeune de Dakar ou de Ziguinchor doit le voir.
    for city in ("", "Dakar", "Ziguinchor", "Sénégal"):
        titres = [item["title"] for item in find_youth_opportunities("business", city)]
        assert "BE YES" in titres, city


def test_redirect_target_never_returns_control_characters():
    assert redirect_target("/LIEUX/goree\r\nX", lambda p: True) == ""
    assert redirect_target("/Lieux/a\x00b", lambda p: True) == ""
    assert redirect_target("/LIEUX/goree", lambda p: True) == "/lieux/goree"
