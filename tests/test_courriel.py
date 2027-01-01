"""Demandes de partenaires et avis : une copie par e-mail, car Redis (offre gratuite) ne garde rien après un arrêt.

Le 1er janvier 2027, Redis est resté suspendu chez Render : les demandes reçues avant étaient perdues, celles reçues
pendant la panne restaient en mémoire, et le visiteur lisait quand même « Votre demande est bien reçue ».
Aucun envoi réel : le serveur d'e-mail est simulé.
"""

import os
import smtplib

os.environ.setdefault("OPENAI_API_KEY", "test-key")

import pytest  # noqa: E402

import app as app_module  # noqa: E402
from services import courriel  # noqa: E402
from services.partner_requests import PartnerRequests  # noqa: E402

B = "https://teranga-ai.fr"
DEMANDE = {"name": "Campement Test", "kind": "hotel", "city": "Kafountine", "contact": "77 000 00 00", "message": "Bonjour"}


class RedisEnPanne:
    def pipeline(self, transaction=False):
        raise ConnectionError

    def lrange(self, *a):
        raise ConnectionError


@pytest.fixture
def boite(monkeypatch):
    """Boîte d'envoi simulée, avec les réglages posés."""
    for nom, valeur in (("SMTP_HOST", "smtp.exemple.test"), ("SMTP_USER", "site@exemple.test"),
                        ("SMTP_PASSWORD", "mot-de-passe-de-test"), ("CONTACT_EMAIL", "equipe@exemple.test")):
        monkeypatch.setenv(nom, valeur)
    envois = []

    class Serveur:
        def __init__(self, host, port, timeout, context):
            assert (host, port) == ("smtp.exemple.test", 465) and timeout <= 10 and context.check_hostname

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def login(self, user, password):
            assert user == "site@exemple.test"

        def send_message(self, message):
            envois.append(message)

    monkeypatch.setattr(smtplib, "SMTP_SSL", Serveur)
    return envois


def _envoyer(chemin, corps, ip):
    client = app_module.app.test_client()
    token = client.get("/csrf", base_url=B).get_json()["token"]
    client.set_cookie("teranga_csrf", token, domain="teranga-ai.fr")
    return client.post(chemin, json=corps, base_url=B, environ_base={"REMOTE_ADDR": ip},
                       headers={"X-CSRF-Token": token, "Origin": B})


def test_une_demande_et_un_avis_partent_aussi_par_e_mail(boite):
    assert _envoyer("/api/partner-request", DEMANDE, "203.0.113.131").status_code == 200
    assert _envoyer("/api/avis", {"kind": "bug", "message": "Le micro ne marche pas"}, "203.0.113.132").status_code == 200
    demande, avis = boite
    assert demande["To"] == "equipe@exemple.test" and demande["Subject"] == "Teranga AI · demande de partenariat"
    texte = demande.get_content()
    assert "Nom : Campement Test" in texte and "Contact : 77 000 00 00" in texte and "Ville : Kafountine" in texte
    assert avis["Subject"] == "Teranga AI · avis" and "Le micro ne marche pas" in avis.get_content()


def test_sans_reglage_rien_ne_part_et_le_formulaire_marche(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.setattr(smtplib, "SMTP_SSL", lambda *a, **k: pytest.fail("aucun envoi sans réglage"))
    assert courriel.send("x", "y") is False
    assert _envoyer("/api/partner-request", DEMANDE, "203.0.113.133").status_code == 200


def test_redis_en_panne_sans_e_mail_le_visiteur_le_sait(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    assert PartnerRequests(RedisEnPanne()).add(dict(DEMANDE)) is False
    monkeypatch.setattr(app_module.AVIS, "redis", RedisEnPanne())
    monkeypatch.setenv("CONTACT_EMAIL", "equipe@exemple.test")
    reponse = _envoyer("/api/avis", {"kind": "bug", "message": "Le micro ne marche pas"}, "203.0.113.134")
    assert reponse.status_code == 503 and "equipe@exemple.test" in reponse.get_json()["error"]


def test_redis_en_panne_avec_e_mail_la_demande_est_recue(boite, monkeypatch):
    monkeypatch.setattr(app_module.AVIS, "redis", RedisEnPanne())
    assert _envoyer("/api/avis", {"kind": "bug", "message": "Le micro ne marche pas"}, "203.0.113.135").status_code == 200
    assert len(boite) == 1


def test_un_serveur_d_e_mail_en_panne_ne_casse_rien_et_ne_journalise_rien_de_prive(boite, monkeypatch, caplog):
    def panne(*a, **k):
        raise OSError("mot-de-passe-de-test 77 000 00 00")

    monkeypatch.setattr(smtplib, "SMTP_SSL", panne)
    assert _envoyer("/api/partner-request", DEMANDE, "203.0.113.136").status_code == 200
    assert "courriel_echec type=OSError" in caplog.text
    assert "mot-de-passe-de-test" not in caplog.text and "77 000 00 00" not in caplog.text


def test_la_politique_de_confidentialite_le_dit():
    client = app_module.app.test_client()
    assert client.get("/confidentialite").get_data(as_text=True).count("copie par e-mail") == 2
