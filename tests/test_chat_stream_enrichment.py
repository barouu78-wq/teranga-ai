import gc
import weakref
from concurrent.futures import Future, ThreadPoolExecutor
from threading import Event
from unittest.mock import Mock

import pytest

from services import chat_service
from services.chat_service import build_chat_service


def test_stream_enrichments_follow_agent_plan():
    calls = []

    def fetch_images(message):
        calls.append(("image", message))
        return "img"

    def lookup_map(query, enabled):
        calls.append(("map", query, enabled))
        return "map"

    service = build_chat_service(
        client=object(),
        model="gpt-5.6-luna",
        logger=object(),
        build_model_kwargs=lambda *args, **kwargs: {},
        reasoning_effort=lambda *args: "low",
        search_context_size=lambda *args: "low",
        preferred_domains=lambda *args: (),
        create_openai_response=lambda *args, **kwargs: object(),
        clean_answer=lambda value: value,
        extract_sources=lambda value: [],
        fetch_topic_images=fetch_images,
        lookup_map=lookup_map,
        should_fetch_map=lambda query: True,
    )

    payload = {
        "message": "Quelles photos de Dakar ?",
        "contextual_query": "Dakar",
        "intent_context": {"intent": "photos", "needs_images": True, "location": "dakar"},
    }
    image, maps = service["complete_enrichments"](payload)

    assert image == "img"
    assert maps is None
    assert calls == [("image", "Quelles photos de Dakar ?")]


def test_stream_enrichments_skip_unselected_tools():
    calls = []

    service = build_chat_service(
        client=object(),
        model="gpt-5.6-luna",
        logger=object(),
        build_model_kwargs=lambda *args, **kwargs: {},
        reasoning_effort=lambda *args: "low",
        search_context_size=lambda *args: "low",
        preferred_domains=lambda *args: (),
        create_openai_response=lambda *args, **kwargs: object(),
        clean_answer=lambda value: value,
        extract_sources=lambda value: [],
        fetch_topic_images=lambda message: calls.append("image"),
        lookup_map=lambda query, enabled: calls.append("map"),
        should_fetch_map=lambda query: True,
    )

    payload = {
        "message": "Explique-moi la culture sénégalaise.",
        "intent_context": {"intent": "culture", "needs_images": False, "location": None},
    }
    image, maps = service["complete_enrichments"](payload)

    assert image is None
    assert maps is None
    assert calls == []


def _service(fetch_images, create_openai_response):
    return build_chat_service(
        client=object(),
        model="gpt-5.6-luna",
        logger=object(),
        build_model_kwargs=lambda *args, **kwargs: {},
        reasoning_effort=lambda *args: "low",
        search_context_size=lambda *args: "low",
        preferred_domains=lambda *args: (),
        create_openai_response=create_openai_response,
        clean_answer=lambda value: value,
        extract_sources=lambda value: [],
        fetch_topic_images=fetch_images,
        lookup_map=lambda query, enabled: None,
        should_fetch_map=lambda query: False,
    )


PHOTO_PAYLOAD = {
    "message": "Quelles photos de Dakar ?",
    "contextual_query": "Dakar",
    "intent_context": {"intent": "photos", "needs_images": True, "location": "dakar"},
}


def test_le_service_ne_retient_pas_la_piece_jointe_apres_la_requete():
    class BlocDocument(dict):
        pass

    service = _service(Mock(), Mock())
    bloc = BlocDocument(type="document")
    reference = weakref.ref(bloc)
    demande = {"message": "Résume ce PDF", "fichier": {"bloc": bloc}}
    assert service["start_enrichments"](demande).result() == (None, None)
    del demande, bloc
    gc.collect()
    assert reference() is None


def test_le_plan_est_calcule_une_fois_par_requete(monkeypatch):
    calcul = Mock(wraps=chat_service.build_agent_plan)
    monkeypatch.setattr(chat_service, "build_agent_plan", calcul)
    service = _service(Mock(), Mock())
    for _ in range(2):
        demande = {"message": "Bonjour"}
        service["start_enrichments"](demande)
        service["model_kwargs"](demande, stream=True)
    assert calcul.call_count == 2


def test_complete_reply_fetches_images_while_model_answers():
    import threading

    image_started = threading.Event()

    def fetch_images(message):
        image_started.set()
        return "img"

    class Response:
        output_text = "Réponse"

    def create_openai_response(*args, **kwargs):
        # The image lookup must already be running while the model works.
        assert image_started.wait(timeout=2)
        return Response()

    text, sources, image, maps = _service(fetch_images, create_openai_response)["complete_reply"](PHOTO_PAYLOAD)
    assert (text, image) == ("Réponse", "img")


def test_enrichment_failure_does_not_break_reply():
    def fetch_images(message):
        raise RuntimeError("image backend down")

    service = _service(fetch_images, lambda *a, **k: object())
    future = service["start_enrichments"](PHOTO_PAYLOAD)
    assert service["enrichment_result"](future) == (None, None)


def test_chat_route_starts_enrichments_before_streaming():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "routes" / "chat.py").read_text(encoding="utf-8")
    assert source.index("start_chat_enrichments(payload)") < source.index("create_response(payload, stream=True)")


def test_file_saturee_texte_immediat_et_recherche_expiree_annulee(monkeypatch):
    depart = [Event() for _ in range(8)]
    fin = Event()
    images = Mock()
    service = _service(images, Mock())

    def occuper_place(signal):
        signal.set()
        fin.wait(timeout=10)

    with ThreadPoolExecutor(max_workers=len(depart)) as pool:
        monkeypatch.setattr(chat_service, "_ENRICHMENT_EXECUTOR", pool)
        monkeypatch.setattr(chat_service, "ENRICHMENT_TIMEOUT", 0.01)
        try:
            for signal in depart:
                pool.submit(occuper_place, signal)
            assert all(signal.wait(timeout=3) for signal in depart)
            texte = service["start_enrichments"]({"message": "Bonjour"})
            assert texte.done() and texte.result() == (None, None)
            photo = service["start_enrichments"](dict(PHOTO_PAYLOAD))
            assert not photo.done()
            assert service["enrichment_result"](photo) == (None, None)
            assert photo.cancelled()
        finally:
            fin.set()
    images.assert_not_called()


def test_echec_du_modele_annule_la_recherche_et_conserve_l_erreur(monkeypatch):
    attente = Future()
    monkeypatch.setattr(chat_service._ENRICHMENT_EXECUTOR, "submit", Mock(return_value=attente))
    monkeypatch.setattr(chat_service, "claude_is_primary", lambda: False)
    erreur = RuntimeError("panne simulée")
    service = _service(Mock(), Mock(side_effect=erreur))
    with pytest.raises(RuntimeError) as exc:
        service["complete_reply"](dict(PHOTO_PAYLOAD))
    assert exc.value is erreur
    assert attente.cancelled()


def test_fichier_sans_fournisseur_ne_lance_aucune_recherche(monkeypatch):
    soumettre = Mock()
    monkeypatch.setattr(chat_service._ENRICHMENT_EXECUTOR, "submit", soumettre)
    monkeypatch.setattr(chat_service, "backup_enabled", lambda: False)
    service = _service(Mock(), Mock())
    with pytest.raises(RuntimeError, match="fichier joint sans Claude"):
        service["complete_reply"]({**PHOTO_PAYLOAD, "fichier": {"bloc": {"type": "image"}}})
    soumettre.assert_not_called()


def test_recherche_deja_en_cours_ne_bloque_pas_le_texte(monkeypatch):
    monkeypatch.setattr(chat_service, "ENRICHMENT_TIMEOUT", 0)
    recherche = Future()
    assert recherche.set_running_or_notify_cancel()
    assert _service(Mock(), Mock())["enrichment_result"](recherche) == (None, None)
    assert recherche.running()
    recherche.set_result(("img", None))


def test_echec_du_plan_des_images_preserve_le_texte_de_claude(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(chat_service, "build_agent_plan", Mock(side_effect=RuntimeError("plan indisponible")))
    monkeypatch.setattr(chat_service, "claude_is_primary", lambda: True)
    monkeypatch.setattr(chat_service, "claude_response", Mock(return_value=SimpleNamespace(output_text="Réponse")))
    service = _service(Mock(), Mock())
    assert service["complete_reply"](dict(PHOTO_PAYLOAD)) == ("Réponse", [], None, None)
