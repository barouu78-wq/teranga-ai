"""Deux chemins de la production que les tests n'exécutaient pas (audit du 25 novembre 2026).

1. Claude est l'IA principale en production (AI_PRINCIPALE=claude). Hors flux (nouvelle tentative quand le flux n'a
   rien donné, chat sans flux), create_response appelle claude_response, puis OpenAI si Claude échoue : jamais testé.
2. Les clics partenaires (/go/…) sont comptés dans Redis en production ; les tests ne passaient que par la mémoire.
   Ces chiffres s'affichent sur /stats-partenaires, montrée aux partenaires.
"""

import datetime as dt
import logging
import os
from types import SimpleNamespace

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from services import chat_service as chat_service_module  # noqa: E402
from services.click_stats import ClickStats  # noqa: E402


# --- 1. Claude principal, hors flux -------------------------------------------------------------------------------

def _service(openai_calls):
    def openai_stub(client, payload, **kw):
        openai_calls.append(kw.get("stream"))
        if kw.get("stream"):
            return iter([SimpleNamespace(type="response.output_text.delta", delta="Réponse OpenAI de relais.")])
        return SimpleNamespace(output_text="Réponse OpenAI de relais.", sources=[])

    return chat_service_module.build_chat_service(
        client=None, model="m", logger=logging.getLogger("test"), build_model_kwargs=lambda *a, **k: {},
        reasoning_effort=None, search_context_size=None, preferred_domains=None,
        create_openai_response=openai_stub, clean_answer=lambda t: t, extract_sources=lambda *a: [],
        fetch_topic_images=None, lookup_map=None, should_fetch_map=None,
    )


@pytest.fixture
def claude_principal(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("AI_PRINCIPALE", "claude")


def test_hors_flux_claude_principal_repond(monkeypatch, claude_principal):
    monkeypatch.setattr(chat_service_module, "claude_response",
                        lambda prompt, **kw: SimpleNamespace(output_text="Réponse de Claude.", sources=[]))
    calls = []
    response = _service(calls)["create_response"]({"message": "Q", "input_text": "Q"}, False)
    assert response.output_text == "Réponse de Claude." and calls == []


def test_hors_flux_claude_en_panne_openai_prend_le_relais(monkeypatch, claude_principal):
    def panne(prompt, **kw):
        raise RuntimeError("Claude overloaded")

    monkeypatch.setattr(chat_service_module, "claude_response", panne)
    calls = []
    response = _service(calls)["create_response"]({"message": "Q", "input_text": "Q"}, False)
    assert response.output_text == "Réponse OpenAI de relais." and calls == [False]


def test_hors_flux_une_photo_n_est_jamais_envoyee_a_openai(monkeypatch, claude_principal):
    def panne(prompt, **kw):
        raise RuntimeError("Claude overloaded")

    monkeypatch.setattr(chat_service_module, "claude_response", panne)
    calls = []
    with pytest.raises(RuntimeError):
        _service(calls)["create_response"]({"message": "Q", "input_text": "Q", "fichier": {"bloc": {"type": "image"}}},
                                           False)
    assert calls == []  # OpenAI répondrait sans avoir vu la photo


def _fin(kind, texte=""):
    return SimpleNamespace(type=kind, response=SimpleNamespace(output_text=texte, sources=[], status="completed"))


@pytest.mark.parametrize("fin", ["response.completed", "response.incomplete"])
def test_flux_claude_vide_openai_prend_le_relais(monkeypatch, claude_principal, fin):
    """Audit du 27 novembre 2026 : Claude finit sans texte (limite atteinte pendant la recherche) ; OpenAI répond au
    lieu d'un second appel payé à Claude suivi de « IA indisponible »."""
    monkeypatch.setattr(chat_service_module, "claude_events", lambda prompt, **kw: iter([_fin(fin)]))
    calls = []
    service = _service(calls)
    events = list(service["create_response"]({"message": "Q", "input_text": "Q"}, True))
    assert calls == [True]  # OpenAI en flux
    assert not [e for e in events if getattr(e, "type", "") == fin]  # la fin vide de Claude n'est pas transmise


def test_flux_une_panne_d_openai_en_relais_n_est_pas_prise_pour_claude(monkeypatch, claude_principal):
    """Relecture Codex de la PR #687 : si OpenAI échoue pendant le relais, son erreur remonte ; OpenAI n'est pas
    rappelé une seconde fois (requête payée en double, texte en double)."""
    monkeypatch.setattr(chat_service_module, "claude_events", lambda prompt, **kw: iter([_fin("response.completed")]))
    appels = []

    def openai_en_panne(client, payload, **kw):
        appels.append(kw.get("stream"))

        def flux():
            yield SimpleNamespace(type="response.output_text.delta", delta="Début")
            raise RuntimeError("OpenAI coupé")
        return flux()

    service = chat_service_module.build_chat_service(
        client=None, model="m", logger=logging.getLogger("test"), build_model_kwargs=lambda *a, **k: {},
        reasoning_effort=None, search_context_size=None, preferred_domains=None,
        create_openai_response=openai_en_panne, clean_answer=lambda t: t, extract_sources=lambda *a: [],
        fetch_topic_images=None, lookup_map=None, should_fetch_map=None,
    )
    with pytest.raises(RuntimeError, match="OpenAI coupé"):
        list(service["create_response"]({"message": "Q", "input_text": "Q"}, True))
    assert appels == [True]


def test_flux_claude_qui_ecrit_n_appelle_pas_openai(monkeypatch, claude_principal):
    delta = SimpleNamespace(type="response.output_text.delta", delta="Salam")
    monkeypatch.setattr(chat_service_module, "claude_events",
                        lambda prompt, **kw: iter([delta, _fin("response.completed", "Salam")]))
    calls = []
    events = list(_service(calls)["create_response"]({"message": "Q", "input_text": "Q"}, True))
    assert calls == [] and events[-1].type == "response.completed"


@pytest.mark.parametrize("fin", [[], [_fin("response.completed")]])
def test_flux_blanc_passe_une_seule_fois_a_openai(monkeypatch, claude_principal, fin):
    blanc = SimpleNamespace(type="response.output_text.delta", delta=" \n")
    monkeypatch.setattr(chat_service_module, "claude_events", lambda *a, **k: iter([blanc, *fin]))
    calls = []
    events = list(_service(calls)["create_response"]({"message": "Question"}, True))
    assert calls == [True]
    assert [e.delta for e in events] == ["Réponse OpenAI de relais."]


def test_texte_final_de_claude_sans_fragments_evite_un_relais(monkeypatch, claude_principal):
    fin = _fin("response.completed", "Réponse déjà disponible.")
    monkeypatch.setattr(chat_service_module, "claude_events", lambda *a, **k: iter([fin]))
    calls = []
    assert list(_service(calls)["create_response"]({"message": "Question"}, True)) == [fin]
    assert calls == []


def test_flux_photo_et_claude_vide_ne_part_pas_a_openai(monkeypatch, claude_principal):
    monkeypatch.setattr(chat_service_module, "claude_events", lambda prompt, **kw: iter([_fin("response.completed")]))
    calls = []
    payload = {"message": "Q", "input_text": "Q", "fichier": {"bloc": {"type": "image"}}}
    list(_service(calls)["create_response"](payload, True))
    assert calls == []


def test_hors_flux_claude_vide_openai_prend_le_relais(monkeypatch, claude_principal):
    monkeypatch.setattr(chat_service_module, "claude_response",
                        lambda prompt, **kw: SimpleNamespace(output_text="  ", sources=[]))
    calls = []
    response = _service(calls)["create_response"]({"message": "Q", "input_text": "Q"}, False)
    assert response.output_text == "Réponse OpenAI de relais." and calls == [False]


def test_claude_interrompu_par_la_recherche_est_incomplet():
    """« pause_turn » encore là après les relances : réponse incomplète, donc jamais mise en cache."""
    from services.backup_ai import claude_events

    class Flux:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def __iter__(self):
            yield SimpleNamespace(type="content_block_delta", delta=SimpleNamespace(type="text_delta", text="Je cherche"))

        def get_final_message(self):
            return SimpleNamespace(stop_reason="pause_turn", usage=None, content=[])

    client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(stream=lambda **kw: Flux())))
    fin = list(claude_events("q", client=client))[-1]
    assert fin.type == "response.incomplete" and fin.response.status == "incomplete"


# --- 2. Clics partenaires dans Redis ------------------------------------------------------------------------------

class FauxRedis:
    """Juste ce que ClickStats utilise : hachages, durée de vie et pipeline."""

    def __init__(self):
        self.hashes, self.ttl, self.panne = {}, {}, False

    def _verifier(self):
        if self.panne:
            raise ConnectionError("Redis injoignable")

    def hincrby(self, key, field, n):
        self._verifier()
        h = self.hashes.setdefault(key, {})
        h[field] = h.get(field, 0) + n

    def expire(self, key, seconds):
        self._verifier()
        self.ttl[key] = seconds

    def hexists(self, key, field):
        self._verifier()
        return field in self.hashes.get(key, {})

    def hlen(self, key):
        self._verifier()
        return len(self.hashes.get(key, {}))

    def hgetall(self, key):
        self._verifier()
        # Comme en production (app.py : decode_responses=True) : clés et valeurs en texte.
        return {k: str(v) for k, v in self.hashes.get(key, {}).items()}

    def pipeline(self, transaction=False):
        redis, ops = self, []

        class Pipe:
            def hincrby(self, *a):
                ops.append(("hincrby", a))

            def expire(self, *a):
                ops.append(("expire", a))

            def execute(self):
                for name, args in ops:
                    getattr(redis, name)(*args)

        return Pipe()


JOUR = dt.date(2026, 11, 25)


def test_les_clics_sont_comptes_dans_redis_et_relus():
    redis = FauxRedis()
    stats = ClickStats(redis_client=redis)
    for _ in range(3):
        stats.record("booking", "lieux", day=JOUR)
    stats.record("gyg", "accueil", day=JOUR)
    assert redis.hashes["teranga:clicks:2026-11"] == {"booking|lieux": 3, "gyg|accueil": 1}
    assert redis.ttl["teranga:clicks:2026-11"] > 365 * 24 * 3600  # l'historique survit un an
    assert stats.month_counts("2026-11") == {"booking|lieux": 3, "gyg|accueil": 1}
    assert stats._memory == {}  # rien en mémoire quand Redis répond


def test_au_dela_de_la_limite_une_nouvelle_origine_compte_autre():
    redis = FauxRedis()
    stats = ClickStats(redis_client=redis)
    stats.record("widget", "hotel-a", day=JOUR, max_fields=2)
    stats.record("widget", "hotel-b", day=JOUR, max_fields=2)
    stats.record("widget", "invente-par-un-script", day=JOUR, max_fields=2)
    stats.record("widget", "hotel-a", day=JOUR, max_fields=2)  # origine déjà connue : toujours comptée
    assert redis.hashes["teranga:clicks:2026-11"] == {"widget|hotel-a": 2, "widget|hotel-b": 1, "widget|autre": 1}


def test_redis_en_panne_les_clics_ne_sont_pas_perdus():
    redis = FauxRedis()
    stats = ClickStats(redis_client=redis)
    stats.record("booking", "lieux", day=JOUR)
    redis.panne = True
    stats.record("booking", "lieux", day=JOUR)  # compté en mémoire pendant la panne
    redis.panne = False
    assert stats.month_counts("2026-11") == {"booking|lieux": 2}
