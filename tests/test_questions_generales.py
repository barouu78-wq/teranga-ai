"""Questions générales, recherche et changement de sujet, sans appel aux fournisseurs."""
import pytest

import app as serveur
from services.quick_answers import quick_answer
from services.web_policy import research_query


def demande(*tours, langue="fr", **extra):
    historique = []
    for tour in tours[:-1]:
        historique.extend([{"role": "user", "content": tour}, {"role": "assistant", "content": "Réponse."}])
    historique.append({"role": "user", "content": tours[-1]})
    corps = dict(message=tours[-1], history=historique, language=langue, **extra)
    with serveur.app.test_request_context("/chat", method="POST", json=corps):
        payload, erreur = serveur.parse_chat_payload()
    assert erreur is None
    return payload


@pytest.mark.parametrize("texte,langue", [
    ("Pourquoi le ciel est-il bleu ?", "fr"),
    ("Résous 2x + 3 = 11", "fr"),
    ("Quelle est la capitale du Japon ?", "fr"),
    ("Écris un poème pour ma sœur", "fr"),
    ("What is a black hole?", "en"),
    ("Rédige un courriel de remerciement", "fr"),
    ("Explique-moi la photosynthèse", "wo"),
    ("Explique la photosynthèse à un enfant", "fr"),
    ("Écris une fonction Python pour trier une liste", "fr"),
])
def test_questions_sans_ancrage_local(texte, langue):
    p = demande(texte, langue=langue)
    assert texte in p["input_text"]
    assert "assistant généraliste" in p["instructions"]
    assert "BASE DE CONNAISSANCES NATIONALE" not in p["instructions"]
    assert "ansd.sn" not in p["instructions"]
    assert not p["planner"] and not p["photo_only"] and not p["use_web"]
    assert quick_answer(p, {}) is None


def test_changement_de_sujet_et_relance_sans_resurgence_de_dakar():
    premier = "Planifie un séjour de 3 jours à Dakar avec 150000 FCFA"
    suivant = "Explique-moi la photosynthèse"
    for tours in [(premier, suivant), (premier, suivant, "Et pourquoi ?")]:
        p = demande(*tours, audience="tourist")
        assert premier in p["input_text"]
        assert not p["planner"]
        assert not p["intent_context"]["location"]
        assert not p["context"]["place"]
        assert "150000" not in p["instructions"]
        assert "BASE DE CONNAISSANCES NATIONALE" not in p["instructions"]


def test_recherche_internationale_et_retour_au_senegal():
    q = "Qui est le président actuel du Brésil ?"
    p = demande("Météo à Dakar", q)
    assert p["use_web"]
    assert research_query(p) == q
    assert not p["intent_context"]["preferred_sources"]
    local = demande(q, "Quel est le prix du ferry pour Ziguinchor ?")
    assert "Brésil" not in research_query(local)
    assert "BASE DE CONNAISSANCES NATIONALE" in local["instructions"]
    assert "transports.gouv.sn" in local["instructions"]


def test_meteo_etrangere_apres_dakar_ne_reprend_pas_les_previsions_locales(monkeypatch):
    def non_locale(*args, **kwargs):
        pytest.fail("Aucune prévision de Dakar attendue")
    monkeypatch.setattr(serveur, "live_weather_context", non_locale)
    for suite in [(), ("Et demain ?",)]:
        p = demande("Météo à Dakar", "Quel temps fait-il à Paris ?", *suite)
        assert p["use_web"]
        requete = research_query(p).lower()
        assert "paris" in requete and "dakar" not in requete and "sénégal" not in requete


def test_programmation_et_photo_ne_declenchent_pas_une_galerie():
    p = demande("Écris un programme Python pour redimensionner une image")
    assert not p["photo_only"] and not p["planner"] and not p["use_web"]
    assert demande("Montre-moi les photos de Gorée")["photo_only"]


def test_reperes_locaux_et_comparaisons_restent_accessibles():
    for texte in ("Quelle est la capitale du Sénégal ?", "Comment préparer le yassa ?",
                  "Compare Dakar et Paris", "Comment dit-on merci en wolof ?"):
        assert "BASE DE CONNAISSANCES NATIONALE" in demande(texte)["instructions"]
    assert "Île de Gorée" in demande("Que voir à Gorée ?", "Et pour y aller ?")["instructions"]


def test_presentation_signale_les_autres_sujets():
    p = demande("Que peux-tu faire ?")
    assert "mathématiques" in quick_answer(p, {})["reply"]


@pytest.mark.parametrize("texte", [
    "Comment compresser une photo sans perdre en qualité ?",
    "How do I resize an image?",
    "Comment prendre une photo d'un coucher de soleil ?",
    "Raconte-moi une histoire pour mes enfants",
    "Combien font 17 x 13 ?",
    "Comment faire des crêpes ?",
    "Que sais-tu sur les trous noirs ?",
    "Can you help me learn English?",
])
def test_questions_ouvertes_et_creation_de_texte(texte):
    p = demande(texte)
    assert not p["photo_only"] and not p["intent_context"]["needs_images"]
    assert not p["use_web"]
    assert "MODE GUIDE LOCAL" not in p["instructions"]
    assert "BASE DE CONNAISSANCES NATIONALE" not in p["instructions"]


@pytest.mark.parametrize("texte", [
    "Quels sont les derniers résultats de la Ligue des champions ?",
    "Donne-moi les dernières actualités sur l'IA",
    "quelle météo à madrid demain ?",
    "What time is it in London?",
])
def test_faits_changeants_sans_ajouter_un_pays(texte):
    p = demande(texte)
    assert p["use_web"]
    assert research_query(p) == texte


def test_lieu_de_banlieue_et_demande_implicite():
    p = demande("Où acheter des livres à Guédiawaye ?")
    assert "BASE DE CONNAISSANCES NATIONALE" in p["instructions"]
    p = demande("Quel est le prix du ferry ?")
    assert "transports.gouv.sn" in p["instructions"]


def test_changement_de_sujet_vers_une_urgence_locale():
    p = demande("Explique la photosynthèse", "Numéro des pompiers ?")
    assert "Sapeurs-pompiers 18" in p["instructions"]


def test_quota_epuise_ne_donne_pas_les_formalites_senegalaises_pour_un_autre_pays(monkeypatch):
    from services.fallback_answer import no_ready_answer
    from tests.test_fallback_answer import _client_post

    monkeypatch.setattr(serveur.AI_BUDGET, "take", lambda: False)
    question = "Faut-il un visa pour le Canada ?"
    reponse = _client_post(question, json_mode=True, ip="203.0.113.177").get_json()
    assert reponse["degraded"]
    assert reponse["reply"] == no_ready_answer(question)
