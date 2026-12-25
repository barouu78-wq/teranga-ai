from planner_source import with_planner_script
from home_source import served_home
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENAI_API_KEY", "test-key")
os.environ.setdefault("OPENAI_MODEL", "gpt-5.6-luna")

# Garantit que l'application à la racine du dépôt est importable quel que soit le mode pytest.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import env_bool
from app import SENEGAL_KNOWLEDGE, app, fetch_commons_image, fetch_topic_images, image_proxy_url, lookup_map, model_kwargs, public_error, should_use_web


def test_env_bool_accepts_common_true_values(monkeypatch):
    for value in ("1", "true", "TRUE", "yes", "on"):
        monkeypatch.setenv("TEST_BOOL", value)
        assert env_bool("TEST_BOOL", False) is True


def test_env_bool_accepts_common_false_values(monkeypatch):
    for value in ("0", "false", "FALSE", "no", "off", ""):
        monkeypatch.setenv("TEST_BOOL", value)
        assert env_bool("TEST_BOOL", True) is False


def test_env_bool_uses_default_for_unknown_values(monkeypatch):
    monkeypatch.setenv("TEST_BOOL", "maybe")
    assert env_bool("TEST_BOOL", True) is True
    assert env_bool("TEST_BOOL", False) is False


def test_senegal_knowledge_is_multisource():
    scope = SENEGAL_KNOWLEDGE["knowledge_scope"]
    domains = scope["domains"]
    assert "weather_climate" in domains
    assert "health" in domains
    assert "mobility" in domains
    assert "economy" in domains
    assert "culture_history" in domains
    assert "daily_life" in domains
    source_names = {source["name"] for source in SENEGAL_KNOWLEDGE["source_registry"]}
    assert {"ANSD", "ANACIM", "Ministère de la Santé et de l’Hygiène publique", "UNESCO"} <= source_names


def test_senegal_knowledge_covers_all_fourteen_regions():
    assert len(SENEGAL_KNOWLEDGE["regions"]) == 14
    assert len({region["name"] for region in SENEGAL_KNOWLEDGE["regions"]}) == 14


def test_responses_include_request_id_header():
    client = app.test_client()
    first = client.get("/health")
    second = client.get("/health")
    assert first.status_code == 200
    assert second.status_code == 200
    first_id = first.headers.get("X-Request-ID")
    second_id = second.headers.get("X-Request-ID")
    assert first_id
    assert second_id
    assert len(first_id) == 16
    assert len(second_id) == 16
    assert first_id != second_id


def test_health():
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    assert "model" not in data
    assert "api_key_configured" not in data


def test_current_price_question_uses_web():
    assert should_use_web("Quel est le prix actuel du TER ?") is True


def test_verify_question_uses_web():
    assert should_use_web("Vérifie les horaires actuels") is True


def test_map_for_senegal_city():
    result = lookup_map("Je vais à Ziguinchor")
    assert result is not None
    assert "Ziguinchor" in result["label"]


def test_health_does_not_expose_configuration_details():
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert "api_key_configured" not in data
    assert "model" not in data


def test_image_redirect_target_is_restricted():
    import app as app_module

    assert app_module._allowed_image_url("https://upload.wikimedia.org/wikipedia/commons/a/a0/test.jpg")
    assert app_module._allowed_image_url("https://thumb.wikimedia.org/wikipedia/commons/a/a0/test.jpg")
    assert not app_module._allowed_image_url("http://upload.wikimedia.org/wikipedia/commons/a/a0/test.jpg")
    assert not app_module._allowed_image_url("https://example.com/test.jpg")
    assert not app_module._allowed_image_url("https://upload.wikimedia.org@evil.example/test.jpg")
    assert not app_module._allowed_image_url("https://upload.wikimedia.org:8443/test.jpg")


def test_referer_origin_is_exact():
    import app as app_module

    original_origins = set(app_module.ALLOWED_ORIGINS)
    try:
        app_module.ALLOWED_ORIGINS.clear()
        app_module.ALLOWED_ORIGINS.add("https://teranga-ai-1.onrender.com")
        with app_module.app.test_request_context(
            "/chat",
            headers={"Referer": "https://teranga-ai-1.onrender.com.evil.example/path"},
        ):
            assert app_module.origin_allowed() is False
    finally:
        app_module.ALLOWED_ORIGINS.clear()
        app_module.ALLOWED_ORIGINS.update(original_origins)


def test_seo_pages_and_sitemap():
    client = app.test_client()
    for path in (
        "/senegal",
        "/meteo-dakar",
        "/visiter-goree",
        "/restaurants-dakar",
        "/specialites-senegal",
        "/regions-senegal",
    ):
        response = client.get(path)
        assert response.status_code == 200
        assert "Teranga AI" in response.get_data(as_text=True)
    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    assert "/meteo-dakar" in sitemap
    assert "/regions-senegal" in sitemap


def test_security_headers():
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in response.headers["Content-Security-Policy"]


def test_chat_requires_csrf_and_json():
    client = app.test_client()
    response = client.post("/chat", data="{}", content_type="text/plain")
    assert response.status_code == 415

    csrf = client.get("/csrf")
    assert csrf.status_code == 200
    assert csrf.get_json()["token"]  # un vrai jeton existe, mais on envoie un faux
    response = client.post(
        "/chat",
        json={"message": "Bonjour", "history": [], "language": "fr"},
        headers={"X-CSRF-Token": "invalid"},
    )
    assert response.status_code == 403


def test_chat_rate_limit_contract_exposes_retry_after():
    from routes.chat import register_chat_route

    source = Path(ROOT / "routes" / "chat.py").read_text(encoding="utf-8")
    assert 'return jsonify({"error": "Trop de demandes rapprochées. Réessaie dans quelques minutes."}), 429, {"Retry-After": "120"}' in source
    assert 'return jsonify({"error": "Trop de demandes. Attends quelques secondes puis réessaie."}), 429, {"Retry-After": "8"}' in source
    assert 'return jsonify({"error": "Trop de demandes sur une courte période. Réessaie plus tard."}), 429, {"Retry-After": "300"}' in source
    assert 'return jsonify({"error": "Trop de recherches web rapprochées. Réessaie dans un instant."}), 429, {"Retry-After": "20"}' in source
    assert register_chat_route is not None


def test_map_lookup_normalizes_accents_and_case():
    from services.maps import lookup_map

    result = lookup_map("Où est l'aéroport AIBD ?")
    assert result and "google.com/maps" in result["url"]

    result = lookup_map("OU EST L AEROPORT AIBD ?")
    assert result and "google.com/maps" in result["url"]


def test_home_tts_retry_after_is_wired():
    html = served_home(app.test_client())

    assert "error.retryAfter=res.headers.get('Retry-After')||''" in html
    assert "error.status=res.status" in html


def test_home_exchange_rate_retry_after_is_wired():
    html = served_home(app.test_client())

    assert "res.status===429" in html
    assert "res.headers.get('Retry-After')" in html
    assert "Trop de demandes · réessaie dans " in html


def test_home_retry_after_countdown_is_wired():
    html = served_home(app.test_client())

    assert "Retry-After" in html
    assert "retryAfter" in html
    assert "retry.textContent=T[lang].retry+' · '+waitSeconds+'s'" in html
    assert "setInterval" in html


def test_health_does_not_expose_secret():
    client = app.test_client()
    body = client.get("/health").get_data(as_text=True)
    assert os.environ["OPENAI_API_KEY"] not in body
    assert "SECRET_KEY" not in body


def test_public_error_classifies_auth_and_bad_request():
    assert "momentanément indisponible" in public_error(Exception("401 invalid api key"))
    assert "requête IA" in public_error(Exception("BadRequestError invalid parameter"))


def test_public_error_classifies_model_error():
    assert "modèle IA" in public_error(Exception("model gpt-x not available"))


def test_commons_image_lookup_returns_real_wikimedia_url(monkeypatch):
    import app as app_module
    import io
    import json

    payload = {
        "query": {
            "pages": {
                "1": {
                    "title": "File:Dakar.jpg",
                    "imageinfo": [{
                        "thumburl": "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d1/Dakar.jpg/900px-Dakar.jpg",
                        "url": "https://upload.wikimedia.org/wikipedia/commons/d/d1/Dakar.jpg",
                        "extmetadata": {"ImageDescription": {"value": "Vue de Dakar"}},
                    }],
                }
            }
        }
    }

    class FakeResponse(io.BytesIO):
        def __enter__(self):
            return self
        def __exit__(self, *args):
            self.close()

    monkeypatch.setattr(
        app_module,
        "urlopen",
        lambda *args, **kwargs: FakeResponse(json.dumps(payload).encode("utf-8")),
    )
    result = fetch_commons_image("Dakar")
    assert result["url"].startswith("https://upload.wikimedia.org/")
    assert result["credit"] == "Wikimédia Commons"
    assert result["alt"] == "Vue de Dakar"


def test_photo_request_prefers_wikipedia_and_returns_multiple(monkeypatch):
    import app as app_module

    from services import image_topics

    monkeypatch.setattr(image_topics, "_TOPIC_IMAGE_CACHE", {})
    article_calls = []

    def fake_article(title, limit=4):
        article_calls.append((title, limit))
        return [
            {"url": f"https://upload.wikimedia.org/{i}.jpg", "alt": f"Dakar {i}", "credit": "Wikimédia Commons"}
            for i in range(8)
        ]

    monkeypatch.setattr(app_module, "fetch_article_images", fake_article)
    monkeypatch.setattr(app_module, "fetch_commons_images", lambda *args, **kwargs: [])
    monkeypatch.setattr(app_module, "fetch_city_image", lambda title: None)
    monkeypatch.setattr(app_module, "topic_wikipedia_titles", lambda message, limit=4: [])

    images = app_module.fetch_topic_images("Montre-moi des photos de Dakar")
    assert len(images) == 8
    assert article_calls == [("Dakar", 8)]
    assert all(item["credit"] == "Wikimédia Commons" for item in images)


def test_photo_request_routes_to_wikimedia_image(monkeypatch):
    import app as app_module
    from services import image_topics

    # Atteindre le dernier recours sans réutiliser une réponse de Dakar du test précédent.
    monkeypatch.setattr(image_topics, "_TOPIC_IMAGE_CACHE", {})
    monkeypatch.setattr(app_module, "fetch_article_images", lambda title, limit=4: [])

    calls = []

    def fake_fetch(title):
        calls.append(title)
        return {
            "url": "https://upload.wikimedia.org/wikipedia/commons/d/d1/Dakar.jpg",
            "alt": "Vue de Dakar",
            "credit": "Wikimédia Commons",
        }

    monkeypatch.setattr(app_module, "fetch_commons_images", lambda title, limit=2: [])
    monkeypatch.setattr(app_module, "fetch_city_image", fake_fetch)
    monkeypatch.setattr(app_module, "topic_wikipedia_titles", lambda message, limit=4: [])

    images = fetch_topic_images("Montre-moi des photos de Dakar")
    assert images
    assert images[0]["url"].startswith("https://upload.wikimedia.org/")
    assert "Dakar" in calls[0]


def test_photo_request_prioritizes_exact_place_commons_search(monkeypatch):
    import app as app_module

    calls = []

    def fake_commons(title, limit=4):
        calls.append((title, limit))
        if "Gorée" in title:
            return [{
                "url": "https://upload.wikimedia.org/wikipedia/commons/a/a1/Goree.jpg",
                "alt": "Île de Gorée",
                "credit": "Wikimédia Commons",
            }]
        return []

    monkeypatch.setattr(app_module, "fetch_commons_images", fake_commons)
    monkeypatch.setattr(app_module, "topic_wikipedia_titles", lambda message, limit=4: [])
    monkeypatch.setattr(app_module, "knowledge_image_titles", lambda message, limit=4: ["Dakar"])

    images = fetch_topic_images("Montre-moi des photos de Gorée")
    assert images
    assert "Gorée" in calls[0][0]
    assert calls[0][1] == 4
    assert images[0]["display_url"].startswith("/image-proxy?url=")


def test_photo_request_handles_goree_typo_without_falling_back_to_dakar(monkeypatch):
    import app as app_module

    calls = []

    def fake_commons(title, limit=4):
        calls.append(title)
        return [{
            "url": "https://upload.wikimedia.org/wikipedia/commons/a/a1/Goree.jpg",
            "alt": "Île de Gorée",
            "credit": "Wikimédia Commons",
        }] if "Gorée" in title else []

    monkeypatch.setattr(app_module, "fetch_commons_images", fake_commons)
    monkeypatch.setattr(
        app_module,
        "knowledge_image_titles",
        lambda message, limit=4: (_ for _ in ()).throw(AssertionError("fallback Dakar should not be used")),
    )
    monkeypatch.setattr(app_module, "topic_wikipedia_titles", lambda message, limit=4: [])

    images = app_module.fetch_topic_images("Montre-moi les photo de gore")
    assert images
    assert all("Gorée" in title for title in calls)
    assert not any("Dakar" in title for title in calls)


def test_commons_images_include_same_origin_proxy(monkeypatch):
    import app as app_module
    import io
    import json

    payload = {
        "query": {
            "pages": {
                "1": {
                    "title": "File:Gorée.jpg",
                    "imageinfo": [{
                        "thumburl": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a1/Goree.jpg/960px-Goree.jpg",
                        "url": "https://upload.wikimedia.org/wikipedia/commons/a/a1/Goree.jpg",
                        "mime": "image/jpeg",
                        "thumbmime": "image/jpeg",
                        "extmetadata": {},
                    }],
                }
            }
        }
    }

    class FakeResponse(io.BytesIO):
        def __enter__(self):
            return self
        def __exit__(self, *args):
            self.close()

    monkeypatch.setattr(
        app_module,
        "urlopen",
        lambda *args, **kwargs: FakeResponse(json.dumps(payload).encode("utf-8")),
    )
    images = app_module.fetch_commons_images("Île de Gorée Sénégal", limit=1)
    assert images
    assert images[0]["display_url"].startswith("/image-proxy?url=")





def test_tts_short_rate_limit_exposes_retry_after():
    from routes.tts import register_tts_route
    source = __import__("pathlib").Path(ROOT / "routes" / "tts.py").read_text(encoding="utf-8")
    assert 'return jsonify({"error": "Trop de demandes vocales. Réessaie dans un instant."}), 429, {"Retry-After": "8"}' in source
    assert register_tts_route is not None

def test_public_error_redacts_provider_credentials():
    from services.errors import public_error

    message = public_error(RuntimeError("401 bearer abcdefghijklmnop sk-proj-1234567890?api_key=secret123"))
    assert "abcdefghijklmnop" not in message
    assert "sk-proj" not in message
    assert "secret123" not in message
    assert "momentanément indisponible" in message


def test_public_error_keeps_model_failure_generic():
    from services.errors import public_error

    message = public_error(RuntimeError("model gpt-5.6-luna is not available at https://internal.example/trace/123"))
    assert "internal.example" not in message
    assert "Le modèle IA configuré" in message

def test_openai_response_falls_back_only_on_model_unavailability():
    from services.openai_response import create_response
    calls = []
    class Client:
        class Responses:
            @staticmethod
            def create(**kwargs):
                calls.append(kwargs.copy())
                if len(calls) == 1:
                    raise RuntimeError("model gpt-5.6-luna not available")
                return {"model": kwargs["model"]}
        responses = Responses()
    result = create_response(Client(), {"message": "Bonjour"}, build_kwargs=lambda p, s: {"model": "gpt-5.6-luna"}, model="gpt-5.6-luna", logger=type("L", (), {"warning": staticmethod(lambda *a: None)})(), stream=False, fallback_models=("gpt-5.6-sol",))
    assert result["model"] == "gpt-5.6-sol"
    assert [x["model"] for x in calls] == ["gpt-5.6-luna", "gpt-5.6-sol"]


def test_openai_response_does_not_fallback_on_non_model_error():
    from services.openai_response import create_response
    calls = []
    class Client:
        class Responses:
            @staticmethod
            def create(**kwargs):
                calls.append(kwargs.copy())
                raise RuntimeError("rate limit exceeded")
        responses = Responses()
    try:
        create_response(Client(), {"message": "Bonjour"}, build_kwargs=lambda p, s: {"model": "gpt-5.6-luna"}, model="gpt-5.6-luna", logger=type("L", (), {"warning": staticmethod(lambda *a: None)})(), stream=False, fallback_models=("gpt-5.6-sol",))
    except RuntimeError as exc:
        assert "rate limit" in str(exc)
    else:
        raise AssertionError("non-model errors must not trigger fallback")
    assert len(calls) == 1

def test_model_uses_configured_low_reasoning_for_fast_chat():
    payload = {
        "instructions": "test",
        "input_text": "Bonjour",
        "use_web": False,
        "message": "Bonjour",
    }
    kwargs = model_kwargs(payload, stream=True)
    assert kwargs["reasoning"] == {"effort": "low"}


def test_image_proxy_allows_wikimedia_and_blocks_other_hosts(monkeypatch):
    import app as app_module
    import io

    class FakeResponse(io.BytesIO):
        def __init__(self):
            super().__init__(b"fake-image")
            self.headers = {"Content-Type": "image/jpeg"}
        def get_content_type(self):
            return self.headers["Content-Type"]
        def __enter__(self):
            return self
        def __exit__(self, *args):
            self.close()

    monkeypatch.setattr(app_module._SAFE_IMAGE_OPENER, "open", lambda *args, **kwargs: FakeResponse())
    client = app.test_client()

    good = client.get("/image-proxy?url=https%3A%2F%2Fupload.wikimedia.org%2Fwikipedia%2Fcommons%2Fd%2Fd1%2FDakar.jpg")
    assert good.status_code == 200
    assert good.content_type == "image/jpeg"
    assert good.data == b"fake-image"

    bad = client.get("/image-proxy?url=https%3A%2F%2Fevil.example%2Fimage.jpg")
    assert bad.status_code == 400


def test_image_proxy_url_is_same_origin():
    assert image_proxy_url("https://upload.wikimedia.org/wikipedia/commons/d/d1/Dakar.jpg").startswith("/image-proxy?url=")


def test_photo_request_continues_after_wikimedia_lookup_error(monkeypatch):
    import app as app_module
    from services import image_topics

    # Atteindre le dernier recours sans réutiliser une réponse de Dakar du test précédent.
    monkeypatch.setattr(image_topics, "_TOPIC_IMAGE_CACHE", {})
    monkeypatch.setattr(app_module, "fetch_article_images", lambda title, limit=4: [])

    calls = []

    def fake_fetch(title):
        calls.append(title)
        if title == "Dakar":
            raise RuntimeError("Commons indisponible")
        return {
            "url": "https://upload.wikimedia.org/wikipedia/commons/d/d1/Dakar.jpg",
            "alt": "Vue de Dakar",
            "credit": "Wikimédia Commons",
        }

    monkeypatch.setattr(app_module, "fetch_commons_images", lambda title, limit=2: [])
    monkeypatch.setattr(app_module, "knowledge_image_titles", lambda message, limit=4: ["Dakar", "Gorée"])
    monkeypatch.setattr(app_module, "topic_wikipedia_titles", lambda message, limit=4: [])
    monkeypatch.setattr(app_module, "fetch_city_image", fake_fetch)

    images = app_module.fetch_topic_images("Montre-moi des photos de Dakar")
    assert images
    assert calls == ["Dakar", "Gorée"]
    assert images[0]["credit"] == "Wikimédia Commons"


def test_image_proxy_rejects_google_thumbnail_hosts():
    client = app.test_client()
    response = client.get(
        "/image-proxy?url=https%3A%2F%2Fencrypted-tbn0.gstatic.com%2Fimages%3Fq%3Dtest"
    )
    assert response.status_code == 400


def test_international_travel_seo_pages_cover_all_localized_routes():
    client = app.test_client()
    from services.international_seo import LANGS, TOPICS

    assert len(LANGS) == 5
    assert len(TOPICS) == 12

    from services.international_seo import FR_EQUIVALENTS

    for lang in LANGS:
        for topic in TOPICS:
            response = client.get(f"/{lang}/{topic}")
            if lang == "fr" and topic in FR_EQUIVALENTS:
                # Doublon d'une page française (/fr/goree-island → /visiter-goree) : redirection 301.
                assert response.status_code == 301
                continue
            assert response.status_code == 200
            body = response.get_data(as_text=True)
            assert '<link rel="canonical"' in body
            assert 'hreflang="x-default"' in body
            assert "Practical focus" in body or "Enfoque práctico" in body or "Praktischer Fokus" in body or "Focus pratico" in body or "Focus pratique" in body

    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    assert sitemap.count("<loc>") >= 1 + len(TOPICS) * len(LANGS)
    assert "/en/senegal-travel-guide" in sitemap
    assert "/fr/senegal-trip-planner" in sitemap


def test_visual_requests_trigger_web_search_first():
    assert should_use_web("Montre-moi des photos de Gorée") is True
    assert should_use_web("À quoi ressemble ce lieu ?") is True


def test_system_prompt_donne_l_essentiel_puis_les_details_sur_demande():
    """V5 « réponses courtes » : l'essentiel en 5 à 8 lignes, même pour un guide ; le détail seulement sur demande
    (bouton « Plus de détails » du chat, qui envoie cette question)."""
    import app as app_module
    prompt = app_module.SYSTEM_PROMPT
    assert "5 à 8 lignes au plus" in prompt
    assert "même pour une démarche ou un guide" in prompt
    assert "Quand l'utilisateur demande plus de détails" in prompt
    assert "vise environ 2 à 5 phrases" not in prompt


def test_system_prompt_conversation_naturelle():
    """Conversation facile : réponses courtes aux relances, pas de commentaire sur la recherche faite ou non (« Je n'ai pas
    fait de nouvelle recherche… », vu en production le 8 décembre 2026), pas de mise en garde répétée, et une question
    finale à choix courts, que le chat transforme en boutons (services/reply_choices.py)."""
    import app as app_module
    prompt = app_module.SYSTEM_PROMPT
    assert "réponds comme dans une vraie conversation : 2 à 4 phrases" in prompt
    assert "ne dis pas si tu as fait ou non une recherche" in prompt
    assert "Ne répète pas une mise en garde déjà donnée" in prompt
    assert "au plus trois choix courts" in prompt
    # L'honnêteté reste : ne jamais prétendre avoir vérifié une source.
    assert "Ne prétends jamais avoir vérifié une source" in prompt


def test_visual_system_rule_requires_web_before_requesting_user_photo():
    import app as app_module
    assert "tente d'abord une recherche web" in app_module.SYSTEM_PROMPT
    assert "Ne demande une photo à l'utilisateur qu'après cette recherche" in app_module.SYSTEM_PROMPT


def test_responses_include_response_time_header():
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    value = response.headers.get("X-Response-Time-ms")
    assert value
    assert float(value) >= 0


def test_stt_uses_centralized_csrf_validation(monkeypatch):
    import io
    import app as app_module
    from types import SimpleNamespace

    monkeypatch.setattr(
        app_module.client.audio.transcriptions,
        "create",
        lambda **kwargs: SimpleNamespace(text="bonjour"),
    )
    client = app.test_client()
    csrf = client.get("/csrf")
    token = csrf.get_json()["token"]
    response = client.post(
        "/stt",
        data={"audio": (io.BytesIO(b"fake-audio"), "voice.webm"), "language": "fr"},
        headers={
            "Origin": app_module.SITE_URL,
            "X-CSRF-Token": token,
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    assert response.get_json()["text"] == "bonjour"


def test_system_prompt_uses_structured_knowledge_without_embedded_catalogue():
    import app as app_module

    assert "base structurée" in app_module.SYSTEM_PROMPT
    assert "Figures historiques" not in app_module.SYSTEM_PROMPT
    assert "14 régions" not in app_module.SYSTEM_PROMPT
    assert len(app_module.SYSTEM_PROMPT) < 7000
    assert app_module.SENEGAL_PEOPLE


def test_system_routes_expose_expected_contracts():
    client = app.test_client()

    health = client.get("/health")
    assert health.status_code == 200
    assert health.get_json() == {"status": "ok", "service": "teranga-ai", "redis": "disabled"}

    manifest = client.get("/manifest.webmanifest")
    assert manifest.status_code == 200
    assert manifest.content_type.startswith("application/manifest+json")
    assert manifest.get_json()["start_url"] == "/"


def test_explorer_image_requires_a_query():
    client = app.test_client()
    response = client.get("/explorer-image")
    assert response.status_code == 200
    assert response.get_json() == {"images": []}


def test_explorer_page_renders():
    client = app.test_client()
    response = client.get("/explorer")
    assert response.status_code == 200
    assert response.content_type.startswith("text/html")
    assert "Teranga AI" in response.get_data(as_text=True)


def test_indexnow_key_is_served():
    client = app.test_client()
    key = "8078ffb659c643b58bddddca48be0627"

    response = client.get(f"/{key}.txt")

    assert response.status_code == 200
    assert response.get_data(as_text=True) == key
    assert response.content_type.startswith("text/plain")


def test_public_seo_pages_expose_native_share_control():
    from services.seo import render_seo_page
    body = render_seo_page("dakar", "https://example.com").get_data(as_text=True)
    assert 'id="share-page"' in body
    assert "/static/share-page.js?v=" in body
    script = open("static/share-page.js", encoding="utf-8").read()
    assert "navigator.share" in script
    assert "navigator.clipboard.writeText(url)" in script


def test_localized_pages_share_button_has_translated_feedback():
    from services.international_seo import TOPICS, render_international_page
    topic = next(iter(TOPICS))
    body = render_international_page("en", topic, "https://example.com").get_data(as_text=True)
    assert 'data-copied="Link copied"' in body
    assert "/static/share-page.js?v=" in body
    # L'ancien script en ligne référençait une variable JS « lang » inexistante.
    assert "[lang]" not in body


def test_regional_seo_page_and_sitemap():
    client = app.test_client()
    response = client.get("/regions/dakar")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Région Dakar" in body
    assert 'rel="canonical"' in body
    assert "/regions/dakar" in body
    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    assert "/regions/dakar" in sitemap


def test_trip_planner_carries_explicit_audience_into_prompt():
    from services.trip_planner import _prompt

    data = {
        "lang": "fr",
        "arrival": "2026-10-01",
        "departure": "2026-10-04",
        "adults": 2,
        "children": 0,
        "interests": ["Culture & histoire"],
        "budget": "Confort",
        "pace": "Équilibré",
        "regions": ["Dakar"],
        "audience": "diaspora",
        "context_place": "Gorée",
        "surprise": False,
    }
    prompt = _prompt(data)
    assert "User profile: diaspora" in prompt
    assert "explicit preference" in prompt


def test_trip_planner_page_reads_and_shares_audience_profile():
    client = app.test_client()
    response = client.get("/trip-planner?lang=fr&audience=diaspora")
    assert response.status_code == 200
    body = with_planner_script(response.get_data(as_text=True))
    assert "teranga-audience" in body
    assert "audienceQuery" in body
    assert "audience:audience" in body


def test_home_chat_includes_adjust_planner_action():
    from app import app

    html = served_home(app.test_client())

    assert "Ajuster dans le Planner" in html
    assert "teranga-trip-context" in html


def test_home_consumes_planner_chat_prefill():
    from app import app

    html = served_home(app.test_client())

    assert "teranga-chat-prefill" in html
    assert "input.value=prefill" in html


def test_home_keeps_trip_edit_state_without_legacy_detector():
    from app import app

    html = served_home(app.test_client())

    assert "teranga-trip-edit-proposal" in html
    assert "detectTripEditRequest(text)" not in html



def test_home_trip_edit_proposal_is_persisted_and_reviewable():
    from app import app

    html = served_home(app.test_client())

    assert "if(itineraryEdit&&itineraryEdit.requires_confirmation)" in html
    assert "SS.setItem('teranga-trip-edit-proposal',JSON.stringify(itineraryEdit))" in html
    assert 'window.location.href="/trip-planner?lang="+encodeURIComponent(lang)+"&audience="+encodeURIComponent(audience)' in html

def test_chat_payload_personalizes_all_audience_profiles():
    from services.chat_payload_service import build_chat_payload
    from services.chat_payload import normalize_chat_input

    def build(**kwargs):
        return build_chat_payload(
            kwargs.get("data"),
            sanitize=lambda value, limit: str(value or "")[:limit],
            normalize_chat_input=normalize_chat_input,
            max_message_length=2000,
            max_history_items=12,
            max_history_item_length=1400,
            safe_languages={"fr", "en", "wo", "ff"},
            infer_senegal_context=lambda history, message: {
                "has_place": False,
                "place": "",
                "query": message,
                "intents": [],
                "constraints": [],
            },
            build_intent_context=lambda message, history: {
                "preferred_sources": [],
                "intent": "general",
                "domain": "general",
            },
            should_use_planner=lambda context: False,
            build_planner_data=lambda context: {},
            should_use_web=lambda message, context: False,
            format_senegal_knowledge=lambda knowledge, query, people: "",
            senegal_knowledge={},
            senegal_people={},
            build_conversation=lambda history, message, **kwargs: message,
            max_history_chars=10000,
            system_prompt="BASE",
        )

    expected = {
        "tourist": "Profil actif : touriste.",
        "resident": "Profil actif : résident.",
        "diaspora": "Profil actif : diaspora.",
        "merchant": "Profil actif : commerçant.",
    }
    for audience, marker in expected.items():
        payload, error = build(data={"message": "Bonjour", "language": "fr", "audience": audience})
        assert error is None
        assert marker in payload["instructions"]


def test_chat_input_normalization_bounds_and_filters():
    from services.chat_payload import normalize_chat_input

    payload, error = normalize_chat_input(
        {
            "message": "x" * 2500,
            "language": "xx",
            "audience": "unknown",
            "history": [
                {"role": "user", "content": "u"} for _ in range(20)
            ] + [
                {"role": "system", "content": "must be rejected"},
                {"role": "tool", "content": "must be rejected"},
            ],
            "context_place": " Dakar ",
            "trip_context": "t" * 2000,
            "trip_edit_request": "e" * 700,
        },
        sanitize=lambda value, limit: str(value or "")[:limit],
        max_message_length=2000,
        max_history_items=12,
        max_history_item_length=1400,
        safe_languages={"fr", "en", "wo", "ff"},
    )

    assert error is None
    assert payload["message"] == "x" * 2000
    assert payload["language"] == "fr"
    assert payload["audience"] == "general"  # profil « Tout le Sénégal » par défaut (test_profil_tout_le_senegal.py)
    assert len(payload["history"]) == 12
    assert all(item["role"] == "user" for item in payload["history"])
    assert all(item["content"] == "u" for item in payload["history"])
    assert payload["context_place"] == "Dakar"
    assert len(payload["trip_context"]) == 1600
    assert len(payload["trip_edit_request"]) == 500


def test_chat_input_normalization_rejects_empty_message():
    from services.chat_payload import normalize_chat_input

    payload, error = normalize_chat_input(
        {"message": "   ", "language": "fr"},
        sanitize=lambda value, limit: str(value or "")[:limit],
        max_message_length=2000,
        max_history_items=12,
        max_history_item_length=1400,
        safe_languages={"fr", "en", "wo", "ff"},
    )

    assert payload is None
    assert error == "empty"


def test_explorer_image_gallery_has_direct_fallback():
    from app import app

    html = app.test_client().get("/explorer").get_data(as_text=True)
    assert '<script src="/static/explorer.js?v=' in html
    # Script de la page en fichier statique (CSP sans 'unsafe-inline').
    html = (Path(__file__).resolve().parents[1] / "static" / "explorer.js").read_text(encoding="utf-8")

    assert "dataset.directUrl" in html
    assert "fallbackUsed" in html
    assert "track.appendChild(img)" in html


def test_home_has_narrow_mobile_layout_rules():
    from app import app

    html = served_home(app.test_client())

    assert "@media(max-width:520px)" in html
    # WhatsApp et « Copier le lien » côte à côte depuis l'accueil allégé du 9 décembre 2026 (avant : empilés).
    assert ".spread{display:grid;grid-template-columns:1fr 1fr;gap:8px}" in html


def test_trip_planner_has_mobile_action_layout():
    from app import app

    html = with_planner_script(app.test_client().get("/trip-planner?lang=fr").get_data(as_text=True))

    assert "@media(max-width:560px)" in html
    assert ".actions{flex-direction:column}" in html


def test_explorer_has_mobile_tap_targets():
    from app import app

    html = app.test_client().get("/explorer").get_data(as_text=True)

    # Liens d'action regroupés sous chaque carte, cibles tactiles >= 40px.
    assert ".place-actions a{display:inline-flex;align-items:center;min-height:40px" in html


def test_home_bounds_persisted_chat_history():
    from app import app

    html = served_home(app.test_client())

    assert "slice(0,item.role==='assistant'?8000:2000)" in html
    assert "safeHistory=history.slice(-12)" in html
    assert "restored=data.history.slice(-12)" in html
    assert html.count("content:historyContent(item)") >= 2
    assert "version:2" in html
    # Conversation neuve à chaque visite (5 nov. 2026) : gardée dans l'onglet seulement, 30 minutes au plus.
    assert "SS.setItem('teranga-history'" in html
    assert "LS.setItem('teranga-history'" not in html
    assert "CHAT_IDLE_MS=30*60*1000" in html
    assert "safeHistory" in html


def test_home_audience_buttons_bind_directly():
    from app import app

    html = served_home(app.test_client())

    assert "document.querySelectorAll('.audience-btn').forEach" in html
    assert "['general','tourist','resident','diaspora','merchant']" in html  # « Tout le Sénégal » en premier
    assert "diaspora:{" in html
    assert "resident:{" in html


def test_home_inline_javascript_parses_with_node(tmp_path):
    import re
    import shutil
    import subprocess

    body = served_home(app.test_client())
    scripts = re.findall(r"<script[^>]*>([\\s\\S]*?)</script>", body)
    assert scripts
    node = shutil.which("node")
    if not node:
        return
    path = tmp_path / "home.js"
    path.write_text("\n".join(scripts), encoding="utf-8")
    result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr

def test_trip_planner_validates_shared_plan_before_restore():
    from app import app

    html = with_planner_script(app.test_client().get("/trip-planner").get_data(as_text=True))

    assert "function validateSharedPlan(plan)" in html
    assert "plan.days.length>SHARE_MAX_DAYS" in html and "const SHARE_MAX_DAYS=91" in html
    assert "REGION_OPTIONS.includes(region)" in html
    assert "const sharedPlan=validateSharedPlan(payload.edited_plan);if(sharedPlan)" in html

def test_trip_planner_share_link_contains_edited_plan_and_copy_action():
    from app import app

    html = with_planner_script(app.test_client().get("/trip-planner").get_data(as_text=True))

    assert "edited_plan:sharePlan(currentPlan)" in html
    assert "const encoded=encodeTrip(payload)" in html
    assert "history.replaceState(null,'','/trip-planner?lang=" in html
    assert "navigator.clipboard.writeText(location.href)" in html
    assert "function decodeTrip(value)" in html

def test_production_startup_contract():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    render = (root / "render.yaml").read_text(encoding="utf-8")
    wsgi = (root / "wsgi.py").read_text(encoding="utf-8")
    requirements = (root / "requirements.txt").read_text(encoding="utf-8")

    assert "runtime: python" in render
    assert "buildCommand: pip install -r requirements.txt" in render
    assert "startCommand: gunicorn --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120 --graceful-timeout 120 wsgi:app" in render
    assert "healthCheckPath: /health" in render
    # La taille de la production (0,5 processeur, 512 Mo) : jamais une machine plus chère par erreur.
    assert "plan: 0.5c-512mb" in render
    assert "value: https://teranga-ai.fr" in render
    assert "key: ALLOWED_ORIGINS" in render
    assert "key: OPENAI_API_KEY" in render
    assert "key: SECRET_KEY" in render
    assert "from app import app" in wsgi
    assert "gunicorn==" in requirements  # versions figées : tests/test_versions_figees.py


def test_structured_memory_separates_temporary_constraints_from_preferences():
    from services.intelligence import build_structured_memory

    memory = build_structured_memory({
        "query": "Je préfère les plages calmes",
        "place": "saly",
        "budget": "150000 fcfa",
        "duration": "3 jours",
        "adults": 2,
        "children": 1,
        "constraints": ["budget=150000 fcfa", "durée=3 jours", "famille"],
    })

    assert memory["temporary"]["place"] == "saly"
    assert memory["temporary"]["budget"] == "150000 fcfa"
    assert memory["temporary"]["family"] is True
    assert memory["durable_candidates"] == ["les plages calmes"]
    assert memory["source"] == "recent_conversation"


def test_agent_plan_orders_fresh_verification_before_answer():
    from services.intelligence import build_agent_plan

    plan = build_agent_plan(
        {
            "place": "Dakar",
            "budget": "100000 fcfa",
            "duration": "2 jours",
            "adults": 2,
            "children": None,
            "constraints": ["budget=100000 fcfa", "durée=2 jours"],
        },
        {"domain": "travel", "needs_web_search": True},
    )

    assert plan["enabled"] is True
    assert plan["requires_fresh_verification"] is True
    assert [step["id"] for step in plan["steps"]][:2] == ["fresh_check", "place"]
    assert plan["steps"][-1]["id"] == "answer"


def test_senegal_domain_routes_business_and_employment_to_dynamic_sources():
    from services.senegal_knowledge import classify_domain, needs_fresh_web, source_domains

    assert classify_domain("Je veux créer une entreprise au Sénégal") == "economy"
    assert classify_domain("Je cherche un emploi à Dakar") == "economy"
    assert needs_fresh_web("business", "entreprise") is True
    assert "gov.sn" in source_domains("business")


def test_robots_blocks_api_and_proxy_endpoints():
    body = app.test_client().get("/robots.txt").get_data(as_text=True)
    for path in ("/chat", "/api/", "/image-proxy", "/explorer-image", "/realtime-call"):
        assert f"Disallow: {path}\n" in body
    assert "Disallow: /explorer\n" not in body
    assert "Sitemap: " in body


def test_indexnow_workflow_targets_canonical_domain():
    # Le domaine est passé du workflow au script qu'il lance (tests/test_indexnow_submit.py).
    workflow = (ROOT / ".github" / "workflows" / "indexnow-submit.yml").read_text(encoding="utf-8")
    script = (ROOT / "scripts" / "indexnow_submit.py").read_text(encoding="utf-8")
    assert "onrender.com" not in workflow + script
    assert '"host": "teranga-ai.fr"' in script


def test_every_seo_page_in_sitemap_is_served():
    from services.seo import SEO_PAGES

    client = app.test_client()
    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    for slug in SEO_PAGES:
        assert f"/{slug}<" in sitemap
        response = client.get(f"/{slug}")
        assert response.status_code == 200, slug
    assert "Teranga AI pour les entreprises" in client.get("/pour-les-entreprises").get_data(as_text=True)


def test_public_error_speaks_english_and_hides_technical_advice():
    from services.errors import public_error

    assert public_error(Exception("timed out"), "en").startswith("The answer took too long")
    assert "Vérifie le modèle" not in public_error(Exception("BadRequestError invalid parameter"))
    assert public_error(Exception("connection reset"), "wo").startswith("Le service IA")


def test_french_guides_are_written_with_accents():
    from services.seo import SEO_PAGES

    page = SEO_PAGES["visiter-goree"]
    assert page["h1"] == "Visiter l'île de Gorée"
    assert SEO_PAGES["senegal"]["h1"] == "Guide du Sénégal"
    # Les adresses des pages ne changent pas (liens et référencement).
    assert "visiter-goree" in SEO_PAGES and "meteo-dakar" in SEO_PAGES
