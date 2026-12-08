"""Expressions régulières en temps linéaire (alertes CodeQL « polynomial-redos » #7, #8, #9, #10, #29, #32 et
« incomplete-url-substring-sanitization » #12, décembre 2026).

Mesure avant correction (2 000 caractères, la limite d'un message) : environ 100 ms pour le sujet d'une galerie
photo, 50 à 80 ms pour la voix ; le temps quadruplait à chaque doublement de la longueur. Les textes piégés
ci-dessous font 25 fois la limite : l'ancien code y passait plusieurs dizaines de secondes, le nouveau moins
d'une seconde, même sur une machine de CI lente.
"""

import os
import time

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from routes.tts import clean_for_speech  # noqa: E402
from services.coverage_log import looks_like_bot  # noqa: E402
from services.image_topics import _short_place_name  # noqa: E402

LONG = 50_000


def _rapide(fonction, texte, limite=1.0):
    debut = time.perf_counter()
    fonction(texte)
    duree = time.perf_counter() - debut
    assert duree < limite, f"{duree:.2f} s pour {len(texte)} caractères"


@pytest.mark.parametrize("texte, attendu", [
    ("## Gorée\n- Musée\n- Maison des Esclaves", "Gorée Musée Maison des Esclaves"),
    ("1. Arriver\n2) Visiter\n12. Repartir", "Arriver Visiter Repartir"),
    ("Voir [Wikipédia](https://fr.wikipedia.org/wiki/Gor%C3%A9e).", "Voir Wikipédia."),
    ("Site : https://teranga-ai.fr/cv et www.senegal.sn fin", "Site : et fin"),
    ("Texte **gras**, _italique_ et ~barré~", "Texte gras, italique et barré"),
    ("Température : -5 °C, 3,5 km", "Température : -5 °C, 3,5 km"),
])
def test_texte_pour_la_voix_sans_markdown(texte, attendu):
    assert clean_for_speech(texte) == attendu


@pytest.mark.parametrize("piege", [
    "\n" * LONG,
    "\n" + " " * LONG,
    "[" + "[\\" * (LONG // 2),
    "[\\](www." + "[(\\](www." * (LONG // 10),
    "- " * (LONG // 2),
])
def test_texte_pour_la_voix_rapide_meme_piege(piege):
    _rapide(clean_for_speech, piege)


@pytest.mark.parametrize("agent, robot", [
    ("Mozilla/5.0 (compatible; Googlebot/2.1)", True),
    ("Mozilla/5.0 (compatible; AhrefsBot/7.0)", True),
    ("SemrushBot/7~bl", True),
    ("curl/8.23.0", True),
    ("", True),
    ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) Safari/604.1", False),
    ("Mozilla/5.0 (Linux; Android 10; K) Chrome/131.0.0.0 Mobile Safari/537.36", False),
    ("Bottle/1.0", False),  # « bot » au début d'un mot plus long n'est pas un robot
])
def test_robots_reconnus(agent, robot):
    assert looks_like_bot(agent) is robot


def test_robots_reconnus_rapidement_meme_avec_un_agent_piege():
    _rapide(looks_like_bot, "Mozilla " + "a" * LONG + "!")


@pytest.mark.parametrize("requete, sujet", [
    ("Saly Sénégal", "Saly"),
    ("Saly  senegal", "Saly"),
    ("Île de Gorée Sénégal", "Île de Gorée"),
    ("Sénégal", "Sénégal"),  # seul, le mot reste le sujet
    ("Dakar", "Dakar"),
])
def test_sujet_de_galerie_sans_senegal(requete, sujet):
    from routes.chat import photo_subject

    assert photo_subject(requete) == sujet


def test_sujet_de_galerie_rapide_meme_piege():
    from routes.chat import photo_subject

    _rapide(photo_subject, " " * LONG + "x")


@pytest.mark.parametrize("nom, court", [
    ("Île de Gorée", "Gorée"),
    ("Parc national de la Langue de Barbarie", "Langue de Barbarie"),
    ("Île  de   Gorée", "Gorée"),
    ("Delta du Saloum", "Saloum"),
    ("Lac Rose", ""),
])
def test_nom_court_des_lieux(nom, court):
    assert _short_place_name(nom) == court


def test_nom_court_rapide_meme_piege():
    _rapide(_short_place_name, "  " * LONG + "x")
    _rapide(_short_place_name, " de" * (LONG // 3) + "x")


def test_sources_openai_exclues_mais_pas_les_domaines_qui_finissent_pareil():
    from services.responses import extract_sources

    citations = [{"type": "url_citation", "url": url, "title": "Source"} for url in (
        "https://openai.com/a", "https://help.openai.com/b", "https://notopenai.com/c")]
    assert [source["url"] for source in extract_sources(citations)] == ["https://notopenai.com/c"]
