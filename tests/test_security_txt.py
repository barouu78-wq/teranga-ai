"""Fichier security.txt (RFC 9116) : où signaler une faille de sécurité.

Journaux Render du 10 décembre 2026 : /.well-known/security.txt et /security.txt demandés par des robots de
sécurité (disclosure.observer), réponse 404. Le contact est l'adresse publique des mentions légales, donnée par
le propriétaire le 23 novembre 2026.
"""

import os
from datetime import datetime, timedelta, timezone

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from app import app  # noqa: E402

B = "https://teranga-ai.fr"


def _get(path):
    return app.test_client().get(path, base_url=B)


def test_security_txt_donne_contact_et_expiration_valides():
    response = _get("/.well-known/security.txt")
    assert response.status_code == 200
    assert response.mimetype == "text/plain"
    lignes = dict(ligne.split(": ", 1) for ligne in response.get_data(as_text=True).splitlines() if ": " in ligne)
    assert lignes["Contact"] == "mailto:terangaais@gmail.com"
    assert lignes["Canonical"] == "https://teranga-ai.fr/.well-known/security.txt"
    assert lignes["Preferred-Languages"] == "fr, en"
    # RFC 9116 : Expires obligatoire, au format ISO 8601, à moins d'un an.
    expire = datetime.fromisoformat(lignes["Expires"].replace("Z", "+00:00"))
    maintenant = datetime.now(timezone.utc)
    assert maintenant < expire < maintenant + timedelta(days=365)


def test_ancienne_adresse_racine_redirigee():
    response = _get("/security.txt")
    assert response.status_code == 301
    assert response.headers["Location"].endswith("/.well-known/security.txt")
