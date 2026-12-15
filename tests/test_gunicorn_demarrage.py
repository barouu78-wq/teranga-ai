"""Démarrer le vrai serveur du Procfile sur la boucle locale, sans fournisseur d'IA."""
import json
import re
import shlex
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def _commande(descripteur):
    ligne = (RACINE / "Procfile").read_text(encoding="utf-8").strip()
    # Lire les valeurs par défaut du Procfile sans exécuter de commande shell.
    options = shlex.split(re.sub(r"\$\{GUNICORN_\w+:-(\d+)\}", r"\1", ligne))
    assert options[:3] == ["web:", "gunicorn", "wsgi:app"]
    # Garder le port réservé jusqu'au démarrage, sans écouter sur le réseau.
    options[options.index("--bind") + 1] = f"fd://{descripteur}"
    return [sys.executable, "-m", "gunicorn", *options[2:]]


@pytest.mark.skipif(sys.platform == "win32", reason="Gunicorn requiert un système Unix")
def test_gunicorn_sert_les_pages_en_parallele():
    with socket.socket() as ecoute:
        ecoute.bind(("127.0.0.1", 0))
        ecoute.listen()
        adresse = ecoute.getsockname()

        def verifier(chemin):
            with closing(HTTPConnection(*adresse, timeout=30)) as client:
                client.request("GET", chemin)
                reponse = client.getresponse()
                contenu = reponse.read()
                assert reponse.status == 200, (chemin, reponse.status)
                if chemin == "/health":
                    assert json.loads(contenu)["status"] == "ok"
                else:
                    assert reponse.headers.get_content_type() == "text/html"
                    assert b"<title" in contenu.lower()

        fd = ecoute.fileno()
        env = {"OPENAI_API_KEY": "test-key", "PYTHON_DOTENV_DISABLED": "1", "TERANGA_ENV": "test"}
        with subprocess.Popen(_commande(fd), cwd=RACINE, env=env, pass_fds=(fd,)) as serveur:
            ecoute.close()
            try:
                chemins = ["/health", "/", "/lieux"]
                for chemin in chemins:
                    verifier(chemin)
                with ThreadPoolExecutor(max_workers=8) as pool:
                    list(pool.map(verifier, chemins * 4))
                assert serveur.poll() is None
            finally:
                serveur.terminate()
                try:
                    serveur.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    serveur.kill()
                    raise
