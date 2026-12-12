"""Réglages Gunicorn du site, lus automatiquement (`./gunicorn.conf.py`) quel que soit l'hébergeur.

Pourquoi un fichier : sur Render, la commande de démarrage saisie dans le tableau de bord
(`gunicorn app:app`) remplace le `Procfile` et `render.yaml`. Gunicorn tournait donc avec ses valeurs
par défaut : un seul processus « sync » et un délai de 30 s. Une génération longue (planificateur de
voyage, réponse de l'IA) était alors coupée par `WORKER TIMEOUT`, et une seule requête lente bloquait
tous les visiteurs. Ce fichier applique les mêmes valeurs que `Procfile`, `render.yaml` et `Dockerfile`.

Les options passées en ligne de commande (`--workers`, `--timeout`…) l'emportent sur ce fichier.
"""
import os

from gunicorn.glogging import Logger


def _entier(nom, defaut, minimum=1, maximum=16):
    """Lit un entier dans l'environnement ; une valeur absente, invalide ou hors bornes donne le défaut."""
    try:
        valeur = int(os.environ.get(nom, ""))
    except ValueError:
        return defaut
    return valeur if minimum <= valeur <= maximum else defaut


# 2 processus × 4 fils : une réponse en cours de génération ne bloque plus les autres visiteurs.
# Avec plus d'un fil, Gunicorn choisit lui-même le mode « gthread ».
workers = _entier("GUNICORN_WORKERS", 2)
threads = _entier("GUNICORN_THREADS", 4)

# Une réponse de l'IA ou un plan de voyage peut durer plus de 30 s (le défaut de Gunicorn).
timeout = 120
keepalive = 30

# Mémoire bornée : métriques Render du 6 au 12 décembre 2026, une instance passe d'environ 210 Mo à 380–410 Mo
# (limite 512 Mo) en une journée et ne redescend qu'au déploiement suivant, même avec MALLOC_ARENA_MAX=2.
# Un processus est remplacé après max_requests requêtes (les contrôles /health de Render, toutes les 5 s, en
# font déjà ~8 600 par processus et par jour : un renouvellement toutes les ~5 h). Le jitter évite de
# remplacer les deux processus en même temps ; l'autre continue de servir pendant le remplacement.
max_requests = _entier("GUNICORN_MAX_REQUESTS", 2000, minimum=100, maximum=100000)
max_requests_jitter = max_requests // 10
# Un processus remplacé (ou arrêté) attend graceful_timeout ses requêtes en cours : autant que timeout, pour
# qu'un plan de voyage ou une réponse longue ne soit pas coupé au milieu d'un renouvellement.
graceful_timeout = timeout


class _JournalSansControleDeSante(Logger):
    """Journal d'accès sans les contrôles de santé réussis de Render.

    Depuis le 23 novembre 2026, Render appelle /health toutes les 5 s : une ligne à chaque fois noyait les
    vraies requêtes. Un contrôle en échec (code autre que 200) reste écrit, pour comprendre un redémarrage.
    """

    def access(self, resp, req, environ, request_time):
        if (environ.get("PATH_INFO") == "/health" and environ.get("HTTP_USER_AGENT", "").startswith("Render/")
                and getattr(resp, "status_code", None) == 200):
            return
        super().access(resp, req, environ, request_time)


logger_class = _JournalSansControleDeSante
