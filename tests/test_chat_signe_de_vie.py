"""Signes de vie du chat pendant un long silence de l'IA (proposition 2 du 28 novembre 2026).

Le navigateur abandonne après 40 s sans aucun octet (static/home.js), alors que Claude peut chercher plus longtemps
avant son premier mot : la réponse arrivait, mais l'utilisateur voyait une erreur. Le flux envoie maintenant
{"st": "wait"} à chaque silence de CHAT_HEARTBEAT_SECONDS ; le texte et la fin de la réponse ne changent pas.
Aucun appel réseau : le fournisseur est simulé, le délai réduit à 0,1 s.
"""

import json
import os
import time
from concurrent.futures import Future
from types import SimpleNamespace

os.environ.setdefault("OPENAI_API_KEY", "test-key")

import app as app_module  # noqa: E402
import routes.chat as chat_route  # noqa: E402

B = "https://teranga-ai.fr"
_N = [0]


def _ouvrir_flux(message):
    _N[0] += 1
    client = app_module.app.test_client()
    token = client.get("/csrf", base_url=B).get_json()["token"]
    client.set_cookie("teranga_csrf", token, domain="teranga-ai.fr")
    body = {"message": message, "history": [{"role": "user", "content": message}], "language": "fr", "audience": "tourist"}
    return client.post("/chat", json=body, headers={"X-CSRF-Token": token, "Origin": B}, base_url=B,
                       environ_base={"REMOTE_ADDR": f"198.51.100.{140 + _N[0]}"})


def _post(message):
    reponse = _ouvrir_flux(message)
    return [json.loads(line) for line in reponse.get_data(as_text=True).splitlines() if line.strip()]


def _fournisseur_lent(silence):
    def create_response(payload, stream=False):
        time.sleep(silence)  # Claude cherche, rien n'est encore écrit
        yield SimpleNamespace(type="response.output_text.delta", delta="Le TER relie Dakar à l'AIBD.")
        yield SimpleNamespace(type="response.completed",
                              response=SimpleNamespace(output_text="Le TER relie Dakar à l'AIBD.", sources=[], status="completed"))
    return create_response


def test_un_long_silence_envoie_des_signes_de_vie_puis_la_reponse(monkeypatch):
    monkeypatch.setattr(chat_route, "CHAT_HEARTBEAT_SECONDS", 0.1)
    monkeypatch.setitem(app_module._CHAT_SERVICE, "create_response", _fournisseur_lent(0.45))
    events = _post("Signe de vie : comment aller à l'AIBD en TER ? 1")
    attentes = [e for e in events if e.get("st") == "wait"]
    assert len(attentes) >= 2, events
    # Les signes de vie arrivent avant le premier mot, puis la réponse et la fin, inchangées.
    premier_mot = next(i for i, e in enumerate(events) if e.get("d"))
    assert all(events.index(e) < premier_mot for e in attentes)
    assert "".join(e.get("d", "") for e in events).startswith("Le TER relie Dakar à l'AIBD.")
    assert events[-1].get("done") is True


def test_sans_silence_aucun_signe_de_vie(monkeypatch):
    monkeypatch.setattr(chat_route, "CHAT_HEARTBEAT_SECONDS", 5)
    monkeypatch.setitem(app_module._CHAT_SERVICE, "create_response", _fournisseur_lent(0))
    events = _post("Signe de vie : le TER va-t-il à l'AIBD ? 2")
    assert not [e for e in events if e.get("st") == "wait"]
    assert events[-1].get("done") is True


def test_une_erreur_du_fournisseur_garde_le_secours(monkeypatch):
    recherche = Future()
    monkeypatch.setitem(app_module._CHAT_SERVICE, "start_enrichments", lambda payload: recherche)
    monkeypatch.setattr(chat_route, "CHAT_HEARTBEAT_SECONDS", 0.1)

    def panne(payload, stream=False):
        time.sleep(0.25)
        raise RuntimeError("503 upstream unavailable")
        yield  # générateur

    monkeypatch.setitem(app_module._CHAT_SERVICE, "create_response", panne)
    events = _post("Signe de vie : numéro des pompiers au Sénégal ? 3")
    assert [e for e in events if e.get("st") == "wait"]
    # Rien n'était écrit : la base vérifiée répond (secours), ou une erreur claire, jamais un flux muet.
    assert events[-1].get("done") is True or events[-1].get("error")
    assert recherche.cancelled()


def test_fermeture_du_flux_annule_la_recherche_en_attente(monkeypatch):
    recherche = Future()
    monkeypatch.setitem(app_module._CHAT_SERVICE, "start_enrichments", lambda payload: recherche)
    monkeypatch.setitem(app_module._CHAT_SERVICE, "create_response", _fournisseur_lent(0))
    reponse = _ouvrir_flux("Signe de vie : trajet vers l'AIBD depuis Dakar ? 4")
    try:
        assert json.loads(next(iter(reponse.response)))["d"]
        assert not recherche.done()
    finally:
        reponse.close()
    assert recherche.cancelled()
