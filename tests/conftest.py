"""Pytest configuration for repository-local imports."""

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


import socket

import pytest

import os
from urllib.parse import urlsplit

_real_connect = socket.socket.connect
# Un proxy HTTP local (environnement cloud) servirait de porte de sortie : bloqué aussi.
_PROXIES = set()
for _name in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy", "ALL_PROXY", "all_proxy"):
    _url = urlsplit(os.environ.get(_name, ""))
    if _url.hostname and _url.port:
        _PROXIES.add((_url.hostname, _url.port))


def _guarded_connect(sock, address, *args, **kwargs):
    host = address[0] if isinstance(address, tuple) and address else address
    port = address[1] if isinstance(address, tuple) and len(address) > 1 else None
    if host not in ("127.0.0.1", "::1", "localhost") or (host, port) in _PROXIES:
        raise RuntimeError(f"Accès réseau interdit pendant les tests : {address!r}. Simule l'appel externe.")
    return _real_connect(sock, address, *args, **kwargs)


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    """Un test qui atteint Internet réussit ou échoue selon la machine : on l'interdit."""
    monkeypatch.setattr(socket.socket, "connect", _guarded_connect)


@pytest.fixture(autouse=True)
def _fresh_ai_budget():
    """Le plafond d'appels IA du jour compte par processus en test : chaque test repart de zéro."""
    module = sys.modules.get("app")
    budget = getattr(module, "AI_BUDGET", None) if module else None
    if budget is not None:
        budget.reset()
    # Places de requêtes longues : une réponse en flux jamais lue par un test ne doit pas en priver le suivant.
    slots = getattr(module, "LONG_SLOTS", None) if module else None
    if slots is not None:
        slots.reset()
    yield


@pytest.fixture(autouse=True)
def _fresh_rate_limits():
    """Compteurs des limites de débit et des abus (BoundedStore d'app.py) : vides au début de chaque test.

    Tous les tests parlent depuis la même adresse : sans remise à zéro, un test recevait un 429 « Trop de demandes »
    selon les tests passés avant lui (constaté le 20 décembre 2026 sur la PR #791). Les limites restent testées : un test
    qui les vérifie fait lui-même ses demandes, à partir de zéro.
    """
    from services.rate_limit import BoundedStore

    module = sys.modules.get("app")
    if module is not None:
        for value in list(vars(module).values()):
            if isinstance(value, BoundedStore):
                value.clear()
    yield


@pytest.fixture(autouse=True)
def _fresh_answer_cache():
    """Le cache de réponses ne doit jamais faire dépendre un test d'un autre."""
    module = sys.modules.get("app")
    cache = getattr(module, "ANSWER_CACHE", None) if module else None
    if cache is not None:
        cache._memory.clear()
    yield
    if cache is not None:
        cache._memory.clear()


@pytest.fixture
def sans_galeries(monkeypatch):
    """Pour les tests de la recherche de photos, qui prennent souvent Dakar ou Gorée en exemple : ces lieux ont une
    galerie préparée (data/galeries.json) qui la remplace. La recherche répond toujours pour les autres."""
    from services.place_photos import GALERIES

    for group in GALERIES:
        monkeypatch.setitem(GALERIES, group, {})
