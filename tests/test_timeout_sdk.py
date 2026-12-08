"""Délais des clients OpenAI : le type vient du SDK, pas de httpx (PR Dependabot #749, 7 décembre 2026).

openai 3.63 / anthropic 2.17 passent de httpx à httpx2 et refusent un httpx.Timeout : le site ne démarrait plus
(« Invalid timeout … got httpx.Timeout »). openai.Timeout suit toujours la bibliothèque réseau du SDK installé.
"""

import os

import openai

os.environ.setdefault("OPENAI_API_KEY", "test-key")


def test_le_client_du_chat_a_un_delai_du_type_du_sdk():
    import app

    assert isinstance(app.client.timeout, openai.Timeout)
    assert app.client.timeout.read == 50.0 and app.client.timeout.connect == 10.0


def test_la_voix_utilise_un_delai_du_type_du_sdk():
    from routes import tts

    assert isinstance(tts.TTS_TIMEOUT, openai.Timeout)
