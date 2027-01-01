"""Redis en panne : une seule attente, puis le site n'appelle plus Redis pendant quelques secondes.

Le 1er janvier 2027, Redis était suspendu chez Render : chaque appel attendait 1 à 2 s avant d'échouer, et une demande
de voix en faisait sept (9 à 15 s avant le premier son, pour 1 à 2 s chez le fournisseur).
"""

import socket
import threading
from pathlib import Path

import pytest
import redis

from services import redis_pause


@pytest.fixture
def horloge(monkeypatch):
    temps = {"t": 1000.0}
    monkeypatch.setattr(redis_pause, "_maintenant", lambda: temps["t"])
    return temps


def _client(url="redis://127.0.0.1:1"):
    return redis.from_url(url, decode_responses=True, socket_connect_timeout=2, socket_timeout=2,
                          connection_class=redis_pause.connection_class(url))


def _compter_les_essais(monkeypatch):
    essais = []

    def connect(self, address):
        essais.append(address)
        raise ConnectionRefusedError(111, "Connection refused")

    monkeypatch.setattr(socket.socket, "connect", connect)
    return essais


def test_apres_un_echec_les_appels_suivants_n_attendent_plus_le_reseau(monkeypatch, horloge):
    essais = _compter_les_essais(monkeypatch)
    client = _client()
    for _ in range(7):  # une demande de voix : 2 blocages, 4 limites, 1 plafond
        with pytest.raises(redis.ConnectionError):
            client.incr("x")
    assert len(essais) == 1


def test_le_site_reessaie_apres_la_pause(monkeypatch, horloge):
    essais = _compter_les_essais(monkeypatch)
    client = _client()
    for avance in (0, redis_pause.PAUSE_SECONDES - 1, 2):
        horloge["t"] += avance
        with pytest.raises(redis.ConnectionError):
            client.incr("x")
    assert len(essais) == 2


@pytest.fixture
def serveur_redis():
    """Un petit serveur qui répond « +OK » à la connexion et « :1 » aux commandes."""
    ecoute = socket.create_server(("127.0.0.1", 0))

    def parler(conn):
        with conn:
            while data := conn.recv(4096):
                # Une réponse par commande reçue (les commandes RESP commencent par « * »).
                conn.sendall(b"".join(b":1\r\n" if b"INCR" in bloc else b"+OK\r\n" for bloc in data.split(b"*")[1:]))

    def accepter():
        while True:
            try:
                conn, _ = ecoute.accept()
            except OSError:
                return
            threading.Thread(target=parler, args=(conn,), daemon=True).start()

    threading.Thread(target=accepter, daemon=True).start()
    yield ecoute.getsockname()[1]
    ecoute.close()


def test_redis_revenu_est_repris_et_la_pause_s_annule(monkeypatch, horloge, serveur_redis):
    client = _client(f"redis://127.0.0.1:{serveur_redis}?protocol=2")
    vrai = socket.socket.connect
    _compter_les_essais(monkeypatch)
    with pytest.raises(redis.ConnectionError):
        client.incr("x")
    monkeypatch.setattr(socket.socket, "connect", vrai)
    with pytest.raises(redis.ConnectionError):  # encore en pause
        client.incr("x")
    horloge["t"] += redis_pause.PAUSE_SECONDES
    assert client.incr("x") == 1
    client.connection_pool.disconnect()
    assert client.incr("x") == 1  # une nouvelle connexion s'ouvre aussitôt : plus de pause


def test_une_connexion_deja_ouverte_reste_utilisee_pendant_la_pause(monkeypatch, horloge, serveur_redis):
    client = _client(f"redis://127.0.0.1:{serveur_redis}?protocol=2")
    assert client.incr("x") == 1
    client.connection_pool.connection_class.pause.echec()
    assert client.incr("x") == 1


def test_l_adresse_choisit_la_bonne_connexion():
    assert issubclass(redis_pause.connection_class("rediss://h:6379"), redis.SSLConnection)
    assert issubclass(redis_pause.connection_class("unix:///tmp/r.sock"), redis.UnixDomainSocketConnection)
    assert not issubclass(redis_pause.connection_class("redis://h:6379"), redis.SSLConnection)


def test_le_site_utilise_cette_connexion():
    source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
    assert "connection_class=redis_pause.connection_class(REDIS_URL)" in source
