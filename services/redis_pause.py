"""Redis en panne : après un échec de connexion, ne plus l'appeler pendant quelques secondes.

Le site sait se passer de Redis (limites et compteurs en mémoire), mais chaque appel attendait l'échec du réseau :
1 à 2 s en production le 1er janvier 2027, sept fois de suite pour une demande de voix. Ici, un seul appel attend ;
les suivants échouent aussitôt et chaque module prend son repli habituel. Après la pause, un seul appel réessaie.
"""

from __future__ import annotations

import time
from threading import Lock

import redis
from redis.connection import parse_url

PAUSE_SECONDES = 10


def _maintenant() -> float:
    return time.monotonic()


class _Pause:
    """État partagé par les fils d'un processus."""

    def __init__(self):
        self._lock = Lock()
        self._jusqu_a = 0.0  # 0 : Redis répond

    def essai_permis(self) -> bool:
        with self._lock:
            if not self._jusqu_a:
                return True
            if _maintenant() < self._jusqu_a:
                return False
            # Ce fil réessaie ; les autres gardent leur repli en attendant son résultat.
            self._jusqu_a = _maintenant() + PAUSE_SECONDES
            return True

    def echec(self) -> None:
        with self._lock:
            self._jusqu_a = _maintenant() + PAUSE_SECONDES

    def succes(self) -> None:
        with self._lock:
            self._jusqu_a = 0.0


def connection_class(url: str):
    """Classe de connexion à donner à `redis.from_url` : celle que l'adresse demande (redis, rediss, unix) + la pause."""
    base = parse_url(url).get("connection_class", redis.Connection)

    class ConnexionAvecPause(base):
        pause = _Pause()

        def connect(self):
            if self.is_connected:  # déjà ouverte : elle sert normalement, même pendant une pause
                return super().connect()
            if not self.pause.essai_permis():
                raise redis.ConnectionError("Redis en panne : nouvel essai dans quelques secondes")
            try:
                super().connect()
            except Exception:
                self.pause.echec()
                raise
            self.pause.succes()

    return ConnexionAvecPause
