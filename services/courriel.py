"""Copie par e-mail des demandes de partenaires et des avis.

Redis (offre gratuite de Render) ne garde rien après un arrêt : sans copie, une demande peut être perdue. Éteint tant
que SMTP_HOST, SMTP_USER et SMTP_PASSWORD ne sont pas réglés dans Render. Les messages arrivent à CONTACT_EMAIL.
"""

from __future__ import annotations

import logging
import os
import smtplib
import ssl
from email.message import EmailMessage

logger = logging.getLogger(__name__)
PORT = 465  # connexion chiffrée dès le début
DELAI_SECONDES = 8


def send(subject: str, text: str) -> bool:
    """Vrai si le serveur d'e-mail a accepté le message. Ne lève jamais d'erreur et ne journalise aucun contenu."""
    host, user, password, to = (os.getenv(name, "").strip() for name in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "CONTACT_EMAIL"))
    if not (host and user and password and to):
        return False
    try:
        message = EmailMessage()
        message["From"], message["To"], message["Subject"] = user, to, subject
        message.set_content(text)
        with smtplib.SMTP_SSL(host, PORT, timeout=DELAI_SECONDES, context=ssl.create_default_context()) as server:
            server.login(user, password)
            server.send_message(message)
        return True
    except Exception as exc:  # noqa: BLE001 - la demande reste gardée par Redis ou en mémoire
        logger.warning("courriel_echec type=%s", type(exc).__name__)
        return False
