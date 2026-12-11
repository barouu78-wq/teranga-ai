"""Adresse IP partagée (NAT des opérateurs mobiles, wifi d'hôtel) : un visiteur trop pressé ne bloque pas les autres.

Chaque visiteur garde ses propres limites (par cookie d'identité) ; l'adresse commune a des limites plus larges
(SHARED_IP_FACTOR) et n'est bloquée pour tous qu'après un score d'abus bien plus élevé. Un client sans cookie
(robot, script) garde la limite stricte par adresse.
"""

import os

os.environ.setdefault("OPENAI_API_KEY", "test-key")

import app as app_module  # noqa: E402
import fake_speech  # noqa: E402

B = "https://teranga-ai.fr"


def _visitor(ip, identity=None):
    client = app_module.app.test_client()
    token = client.get("/csrf", base_url=B).get_json()["token"]
    client.set_cookie("teranga_csrf", token, domain="teranga-ai.fr")
    if identity:
        client.set_cookie("teranga_client", identity, domain="teranga-ai.fr")
    headers = {"X-CSRF-Token": token, "Origin": B}

    def tts():
        return client.post("/tts", json={"text": "Bonjour"}, base_url=B, headers=headers,
                           environ_base={"REMOTE_ADDR": ip}).status_code

    return tts


def test_one_visitor_over_the_limit_does_not_block_the_others_on_the_same_ip(monkeypatch):
    fake_speech.install(monkeypatch, app_module.client, [])
    ip = "203.0.113.150"
    pressed = _visitor(ip, "visiteur-presse-" + "a" * 16)
    codes = [pressed() for _ in range(app_module.TTS_RATE_LIMIT + app_module.ABUSE_SCORE_THRESHOLD + 1)]
    # Le visiteur pressé reste limité, et même bloqué quelques minutes.
    assert codes.count(200) == app_module.TTS_RATE_LIMIT and codes[-1] == 429
    assert app_module.abuse_blocked(app_module._abuse_key(ip, "visiteur-presse-" + "a" * 16))
    # Ses voisins sur la même adresse passent encore.
    for n in range(3):
        assert _visitor(ip, f"voisin-{n}-" + "b" * 20)() == 200


def test_clients_without_cookie_keep_the_strict_ip_limit(monkeypatch):
    calls = []
    fake_speech.install(monkeypatch, app_module.client, calls)
    ip = "203.0.113.151"
    codes = []
    for _ in range(app_module.TTS_RATE_LIMIT + 3):
        # Un nouveau client à chaque requête : jamais de cookie d'identité.
        codes.append(_visitor(ip)())
    assert codes.count(200) == app_module.TTS_RATE_LIMIT and codes[-1] == 429


def test_cookie_rotation_is_still_capped_per_ip(monkeypatch):
    fake_speech.install(monkeypatch, app_module.client, [])
    ip = "203.0.113.152"
    codes = [_visitor(ip, f"rotation-{n:04d}-" + "c" * 16)() for n in range(app_module.TTS_RATE_LIMIT * app_module.SHARED_IP_FACTOR + 3)]
    assert codes.count(200) <= app_module.TTS_RATE_LIMIT * app_module.SHARED_IP_FACTOR and codes[-1] == 429
