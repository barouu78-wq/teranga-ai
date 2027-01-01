"""Chat route registration."""

import json
import re
import time

from flask import Response, jsonify, request, stream_with_context

from services.answer_cache import cache_key, replay_chunks
from services.external_research import attach_external_data
from services.fallback_answer import knowledge_fallback
from services.latency import PAYLOAD_KEY, LatencyTrace
from services.backup_ai import backup_complete, backup_enabled, claude_is_primary
from services.fichiers import FICHIER_ILLISIBLE
from services.monetization import affiliate_config, booking_links
from services.reply_choices import ux_with_reply_choices
from services.places import mentioned_places
from services.shared_answers import sign_answer
from services.trip_planner import HEARTBEAT, events_with_heartbeat
from services.truncation import cut_notice, is_cut_by_length, mark_incomplete, with_cut_notice
from services.web_policy import research_query
from services.visual_reply import VISUAL_RULE, VisualReply

# Silence maximal du flux du chat avant un signe de vie (le navigateur abandonne à 40 s : static/home.js).
CHAT_HEARTBEAT_SECONDS = 10.0


def photo_subject(search_query: str) -> str:
    """« Saly Sénégal » → « Saly » : « Sénégal » est une précision de recherche, pas le sujet des photos.

    Le dernier mot est comparé seul, sans « \\s+…$ » qui repartirait de chaque espace (alerte CodeQL #29)."""
    words = search_query.rsplit(None, 1)
    if len(words) == 2 and re.fullmatch(r"s[ée]n[ée]gal", words[1], flags=re.I):
        return words[0]
    return search_query


def register_chat_route(app, deps):
    require_json_post = deps["require_json_post"]
    client_ip = deps["client_ip"]
    abuse_key = deps["abuse_key"]
    abuse_blocked = deps["abuse_blocked"]
    allowed_request = deps["allowed_request"]
    record_abuse = deps["record_abuse"]
    request_log = deps["request_log"]
    chat_hourly_log = deps["chat_hourly_log"]
    RATE_LIMIT = deps["RATE_LIMIT"]
    RATE_WINDOW = deps["RATE_WINDOW"]
    CHAT_HOURLY_LIMIT = deps["CHAT_HOURLY_LIMIT"]
    web_request_log = deps["web_request_log"]
    WEB_RATE_LIMIT = deps["WEB_RATE_LIMIT"]
    WEB_RATE_WINDOW = deps["WEB_RATE_WINDOW"]
    parse_chat_payload = deps["parse_chat_payload"]
    complete_reply = deps["complete_reply"]
    create_response = deps["create_response"]
    run_chat_enrichments = deps.get("run_chat_enrichments")
    start_chat_enrichments = deps.get("start_chat_enrichments")
    chat_enrichment_result = deps.get("chat_enrichment_result")
    extract_sources = deps["extract_sources"]
    event_delta = deps["event_delta"]
    clean_answer = deps["clean_answer"]
    fetch_topic_images = deps["fetch_topic_images"]
    public_error = deps["public_error"]
    share_secret = deps.get("share_secret", "")
    knowledge_places = deps.get("knowledge_places") or []
    knowledge_dishes = deps.get("knowledge_dishes") or []
    # Personnalités, dossiers d'histoire et phrases wolof/pulaar : aussi servis par le mode autonome.
    knowledge_people = deps.get("knowledge_people") or []
    knowledge_base = deps.get("knowledge_base") or {}
    places_by_id = {str(p.get("id")): p for p in knowledge_places if isinstance(p, dict) and p.get("id")}
    quick_answer = deps.get("quick_answer")  # réponses prêtes sans le modèle (services/quick_answers.py)
    coverage_log = deps.get("coverage_log")  # compteurs anonymes par thème (services/coverage_log.py)
    ai_budget = deps.get("ai_budget")  # plafond d'appels payants par jour (services/ai_budget.py)

    def knowledge_reply(payload):
        """Réponse de la base vérifiée, sans aucun appel payant ; None seulement si elle-même échoue."""
        try:
            return knowledge_fallback(
                payload.get("message", ""), knowledge_places, knowledge_dishes, payload.get("language", "fr"), always=True,
                context=payload.get("contextual_query", ""),  # une suite de conversation garde le sujet du fil
                people=knowledge_people, knowledge=knowledge_base,
            )
        except Exception:  # noqa: BLE001 - le secours ne doit jamais aggraver la panne
            logger.exception("chat_fallback")
            return None

    def fallback_for(payload):
        """Réponse de secours quand l'IA est en panne : Claude s'il est configuré (et
        qu'il n'est pas déjà l'IA principale), sinon la base de connaissances. Quand la base ne connaît pas
        la question, le message honnête « je préfère ne rien inventer » (avec les pages utiles du site) :
        une panne ne finit donc jamais en erreur sèche. None seulement si le secours lui-même échoue."""
        if (payload.get("fichier") or {}).get("bloc"):
            # Photo ou PDF que Claude n'a pas pu lire : le dire, plutôt qu'une réponse qui n'aurait pas vu le fichier.
            return FICHIER_ILLISIBLE.get(payload.get("language", "fr"), FICHIER_ILLISIBLE["fr"])
        if backup_enabled() and not claude_is_primary():
            try:
                reply = backup_complete(
                    payload.get("input_text") or payload.get("message", ""),
                    system=payload.get("instructions", ""),
                    max_tokens=1500,
                    timeout=45,
                    language=payload.get("language", "fr"),  # mention « Réponse coupée » si Claude atteint la limite
                )
                if reply:
                    logger.warning("chat_backup_ai_used")
                    return clean_answer(reply)
            except Exception:  # noqa: BLE001 - on passe au secours suivant
                logger.exception("chat_backup_ai")
        return knowledge_reply(payload)

    def empty_reply(payload, *, filtered=False):
        # Un arrêt explicite autre que la limite de longueur ne justifie pas un nouvel appel.
        if filtered or (payload.get("reply_incomplete") and not payload.get("reply_cut")):
            return "I can’t answer this request." if payload.get("language") == "en" else "Je ne peux pas répondre à cette demande."
        return fallback_for(payload) or "Je n'ai pas réussi à répondre. Réessaie."

    def places_with_booking(message, language):
        """Fiches citées ; la première porte ses liens « Réserver » (affiliés) s'ils sont configurés."""
        places = mentioned_places(message, knowledge_places)
        config = affiliate_config()
        if places and config:
            links = booking_links(places_by_id.get(places[0]["id"], places[0]), config, language)
            if links:
                places[0] = {**places[0], "book": [{"label": l["label"], "href": l["href"]} for l in links]}
        return places
    field = deps["field"]
    logger = deps.get("logger", app.logger)
    answer_cache = deps.get("answer_cache")
    cache_model = deps.get("cache_model", "")

    def chat_body(trace):
        """Corps de la route /chat. `trace` chronomètre les étapes (services/latency.py) : il ne change aucune réponse."""
        trace.mode = "json" if request.headers.get("X-Teranga-Mode", "").lower() == "json" else "flux"
        ip = client_ip()
        identity = abuse_key(ip)
        if abuse_blocked(ip) or abuse_blocked(identity):
            return jsonify({"error": "Trop de demandes rapprochées. Réessaie dans quelques minutes."}), 429, {"Retry-After": "120"}
        # Par adresse (plus large pour une adresse partagée, voir SHARED_IP_FACTOR) et par visiteur.
        if not allowed_request(ip, request_log[ip], RATE_LIMIT, RATE_WINDOW, "chat") or not allowed_request(identity, request_log[identity], RATE_LIMIT, RATE_WINDOW, "chat_identity_minute"):
            record_abuse(ip, "chat_rate", 2)
            record_abuse(identity, "chat_identity_rate", 1)
            return jsonify({"error": "Trop de demandes. Attends quelques secondes puis réessaie."}), 429, {"Retry-After": "8"}
        if not allowed_request(ip, chat_hourly_log[ip], CHAT_HOURLY_LIMIT, 3600, "chat_hour") or not allowed_request(identity, chat_hourly_log[identity], CHAT_HOURLY_LIMIT, 3600, "chat_identity"):
            record_abuse(ip, "chat_hourly", 3)
            record_abuse(identity, "chat_identity_hour", 1)
            return jsonify({"error": "Trop de demandes sur une courte période. Réessaie plus tard."}), 429, {"Retry-After": "300"}

        parse_started_at = time.perf_counter()
        with trace.stage("contexte"):
            payload, error = parse_chat_payload()
        logger.info("chat_payload_ms %.2f", (time.perf_counter() - parse_started_at) * 1000)
        if error:
            return error

        def first_word():
            """Juste avant d'envoyer le premier texte au client : fige le délai « premier mot » et le modèle appelé."""
            trace.first_word()
            trace.model = payload.get(PAYLOAD_KEY)

        # Réponse prête (numéros d'urgence vérifiés, conversion euro ↔ FCFA) : servie comme une réponse en
        # cache, sans le modèle ni la recherche web, avant toute ancienne réponse du modèle en cache.
        # Avec un fichier joint, la réponse dépend du fichier : ni réponse prête ni cache (dans un sens ou dans l'autre).
        has_file = bool(payload.get("fichier_nom"))
        ready = quick_answer(payload, request.get_json(silent=True)) if quick_answer is not None and not has_file else None
        if ready:
            payload["use_web"] = False
            # Journal des lacunes : une réponse prête est vérifiée ; elle couvre son thème, et seulement lui.
            payload["ready_answer"] = ready.get("theme") or ""

        if payload["use_web"]:
            # Même identité que plus haut (déjà vérifiée contre les abus).
            web_identity = identity
            if not allowed_request(web_identity, web_request_log[web_identity], WEB_RATE_LIMIT, WEB_RATE_WINDOW, "web"):
                record_abuse(web_identity, "web_rate", 2)
                return jsonify({"error": "Trop de recherches web rapprochées. Réessaie dans un instant."}), 429, {"Retry-After": "20"}

        if coverage_log is not None:
            try:  # comptage anonyme du sujet (jamais le texte) ; il ne doit jamais gêner la réponse
                coverage_log.record_chat(payload, request.headers.get("User-Agent", ""))
            except Exception:  # noqa: BLE001
                logger.warning("coverage_log_failed")

        photo_only = bool(payload.get("photo_only"))
        photo_query = str(payload.get("photo_query") or payload.get("message", ""))
        photo_page = int(payload.get("photo_page") or 0)
        if photo_only:
            language = payload.get("language", "fr")

            def photo_gallery():
                # « Plus de photos » : page suivante de la galerie, sans les photos déjà montrées.
                return fetch_topic_images(photo_query, page=photo_page) if photo_page else fetch_topic_images(photo_query)

            def photo_lead(image):
                # Le texte nomme le sujet réellement cherché et ne promet jamais
                # des photos absentes.
                subject = str(((image or [{}])[0] or {}).get("search_query") or "").strip()
                subject = photo_subject(subject)
                if language == "en":
                    if image and photo_page:
                        return f"Here are more photos for “{subject}”." if subject else "Here are more photos."
                    if image:
                        return f"Here are some photos for “{subject}”." if subject else "Here are some photos."
                    if photo_page:
                        return "I couldn't find any other reliable photos for this subject. Try another place, for example Saint-Louis, Lompoul or the Pink Lake."
                    return "I couldn't find a reliable photo for this request. Try naming a specific place, for example Gorée, Saint-Louis or Lompoul."
                if image and photo_page:
                    return f"Voici d'autres photos pour « {subject} »." if subject else "Voici d'autres photos."
                if image:
                    return f"Voici quelques photos pour « {subject} »." if subject else "Voici quelques photos."
                if photo_page:
                    return "Je n'ai pas trouvé d'autres photos fiables pour ce sujet. Essaie un autre lieu, par exemple Saint-Louis, Lompoul ou le lac Rose."
                return "Je n'ai pas trouvé de photo fiable pour cette demande. Essaie en précisant un lieu, par exemple Gorée, Saint-Louis ou Lompoul."

            if request.headers.get("X-Teranga-Mode", "").lower() == "json":
                try:
                    image = photo_gallery()
                    return jsonify({"reply": photo_lead(image), "sources": [], "image": image, "map": None})
                except Exception as exc:
                    logger.exception("Erreur photo-only /chat")
                    return jsonify({"error": public_error(exc, payload.get("language", "fr"))}), 503, {"Retry-After": "10"}

            def generate_photo_only():
                try:
                    image = photo_gallery()
                    trace.first_word()
                    yield json.dumps({"d": photo_lead(image)}, ensure_ascii=False) + "\n"
                    if image:
                        yield json.dumps({"img": image}, ensure_ascii=False) + "\n"
                    trace.ok()
                    yield json.dumps({"done": True}) + "\n"
                except Exception as exc:
                    logger.exception("Erreur stream photo-only /chat")
                    trace.status = "erreur"
                    yield json.dumps({"error": public_error(exc, payload.get("language", "fr"))}, ensure_ascii=False) + "\n"

            return Response(stream_with_context(generate_photo_only()), mimetype="application/x-ndjson", headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"})

        key = cache_key(payload, request.get_json(silent=True), model=cache_model() if callable(cache_model) else cache_model) if answer_cache is not None and not has_file else None
        cached = ready or (answer_cache.get(key) if key else None)
        trace.cache = bool(cached)
        trace.ready = bool(ready)
        if cached:
            logger.info("chat_cache_hit")
        elif ai_budget is not None and not ai_budget.take():
            # Plafond d'appels payants du jour atteint : la base vérifiée répond, sans IA ni recherche web.
            trace.status = "secours"
            language = payload.get("language", "fr")
            reply = knowledge_reply(payload)
            if not reply:
                return jsonify({"error": public_error(RuntimeError("plafond"), language)}), 503, {"Retry-After": str(ai_budget.retry_after())}
            places = places_with_booking(payload.get("message", ""), language)
            if request.headers.get("X-Teranga-Mode", "").lower() == "json":
                return jsonify({"reply": reply, "degraded": True, "places": places})

            def generate_capped():
                first_word()
                yield json.dumps({"d": reply}, ensure_ascii=False) + "\n"
                if places:
                    yield json.dumps({"places": places}, ensure_ascii=False) + "\n"
                yield json.dumps({"degraded": True, "done": True}) + "\n"

            return Response(stream_with_context(generate_capped()), mimetype="application/x-ndjson", headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"})

        # La recherche externe n'est déclenchée qu'en cas de cache manquant.
        # En cas d'indisponibilité, le chat conserve son comportement habituel.
        if not cached and payload.get("use_web"):
            external_research_context = deps.get("external_research_context")
            if callable(external_research_context):
                try:
                    with trace.stage("recherche"):
                        # Requête nettoyée : sujet du fil pour un suivi, sans e-mail ni téléphone, longueur bornée.
                        research = external_research_context(research_query(payload))
                    # Le contenu web est une donnée non fiable : bloc délimité dans l'entrée, jamais dans les instructions.
                    if isinstance(research, dict) and attach_external_data(payload, research.get("context")):
                        payload["external_sources"] = research.get("sources", [])
                        payload["use_web"] = False
                        logger.info("external_research_used provider=%s", research.get("provider", "unknown"))
                except Exception:  # noqa: BLE001 - la recherche externe est facultative
                    logger.warning("external_research_failed")
        trace.web = bool(payload.get("use_web"))  # outil de recherche web du fournisseur (inclus dans fournisseur_ms)


        if not cached and not has_file and not payload.get("external_sources") and not payload.get("planner"):
            payload["visual_enabled"] = True
            payload["instructions"] = (payload.get("instructions") or "") + "\n\n" + VISUAL_RULE
        visual = VisualReply(payload, logger)

        def merged_sources(sources):
            """Ajoute les sources externes sans dupliquer les URL."""
            merged = list(sources or [])
            seen = {
                str(item.get("url", "")).strip()
                for item in merged
                if isinstance(item, dict) and item.get("url")
            }
            for item in payload.get("external_sources", []) or []:
                if not isinstance(item, dict):
                    continue
                url = str(item.get("url", "")).strip()
                if url.startswith(("https://", "http://")) and url not in seen:
                    merged.append(item)
                    seen.add(url)
            return merged

        def finishing_events(reply, sources, image, maps):
            """Événements communs après le texte : sources, médias, suggestions, partage."""
            sources = merged_sources(sources)
            events = []
            if sources:
                events.append({"s": sources})
            if image:
                events.append({"img": image})
            if maps:
                events.append({"map": maps})
            if payload.get("trip_edit_proposal"):
                events.append({"itinerary_edit": payload["trip_edit_proposal"]})
            # Question finale à choix (« la plage ou la ville ? ») : ses options deviennent les boutons de suite.
            ux = ux_with_reply_choices(payload.get("ux_hints"), reply)
            if ux:
                events.append({"ux": ux})
            if payload.get("action_request"):
                events.append({"action": payload["action_request"]})
            # Lieux de la base cités dans la question : lien vers leur fiche /lieux.
            places = places_with_booking(payload.get("message", ""), payload.get("language", "fr"))
            if places:
                events.append({"places": places})
            share = sign_answer(share_secret, payload.get("message", ""), reply, sources, payload.get("language", "fr"))
            if share:
                events.append({"share": share})
            return events

        if request.headers.get("X-Teranga-Mode", "").lower() == "json":
            def json_secours(texte):
                trace.status = "secours"
                places = places_with_booking(payload.get("message", ""), payload.get("language", "fr"))
                return jsonify({"reply": texte, "degraded": True, "places": places})

            try:
                if cached:
                    reply, sources, image, maps = cached["reply"], cached.get("sources") or [], cached.get("image"), cached.get("map")
                else:
                    with trace.stage("fournisseur"):
                        reply, sources, image, maps = complete_reply(payload)
                    trace.model = payload.get(PAYLOAD_KEY)
                    reply, image = visual.resolve(reply, image)
                    sources = merged_sources(sources)
                    # Une réponse coupée (limite de longueur) ne doit pas être resservie à tout le monde.
                    if reply and answer_cache is not None and not payload.get("visual_requested") and not payload.get("reply_incomplete"):
                        answer_cache.set(key, reply=reply, sources=sources, image=image, maps=maps)
                    if reply and payload.get("reply_cut"):
                        # Arrêtée par la limite de longueur : le dire (après la mise en cache, qui l'a écartée).
                        reply = with_cut_notice(reply, payload.get("language", "fr"))
                sources = merged_sources(sources)
                if not reply:
                    return json_secours(empty_reply(payload))
                share = sign_answer(share_secret, payload.get("message", ""), reply, sources, payload.get("language", "fr"))
                return jsonify({"reply": reply, "share": share, "places": places_with_booking(payload.get("message", ""), payload.get("language", "fr")), "sources": sources, "image": image, "map": maps, "itinerary_edit": payload.get("trip_edit_proposal"), "ux": ux_with_reply_choices(payload.get("ux_hints"), reply), "action": payload.get("action_request")})
            except Exception as exc:
                logger.exception("Erreur JSON /chat")
                trace.model = payload.get(PAYLOAD_KEY)
                fallback = fallback_for(payload)
                if fallback:
                    logger.warning("chat_fallback_used mode=json")
                    return json_secours(fallback)
                return jsonify({"error": public_error(exc, payload.get("language", "fr"))}), 503, {"Retry-After": "10"}

        if cached:
            def generate_cached():
                reply = cached["reply"]
                for chunk in replay_chunks(reply):
                    trace.first_word()
                    yield json.dumps({"d": chunk}, ensure_ascii=False) + "\n"
                for event in finishing_events(reply, cached.get("sources") or [], cached.get("image"), cached.get("map")):
                    yield json.dumps(event, ensure_ascii=False) + "\n"
                trace.ok()
                yield json.dumps({"done": True}) + "\n"

            return Response(stream_with_context(generate_cached()), mimetype="application/x-ndjson", headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"})

        def generate():
            started_at = time.perf_counter()
            model_started_at = time.perf_counter()
            first_output_logged = False
            yielded = False
            searching_announced = False
            completed = False  # réponse terminée par le modèle (pas coupée, pas de secours)
            cut = False  # arrêtée par la limite de longueur : la mention « Réponse coupée » est ajoutée
            filtered = False
            sources = []
            answer_parts = []
            # Les enrichissements (images, carte) tournent pendant que le modèle écrit.
            enrichments = (
                start_chat_enrichments(payload)
                if start_chat_enrichments and chat_enrichment_result
                else None
            )
            try:
                trace.begin("fournisseur")

                def open_stream():
                    stream = create_response(payload, stream=True)
                    logger.info("chat_model_startup_ms %.2f", (time.perf_counter() - model_started_at) * 1000)
                    return stream

                # Signe de vie toutes les CHAT_HEARTBEAT_SECONDS pendant un silence (recherche web de Claude) : le
                # navigateur abandonne après 40 s sans octet, alors que la réponse arrivait (proposition 2, 29/11/2026).
                for event in events_with_heartbeat(open_stream, seconds=CHAT_HEARTBEAT_SECONDS):
                    if event is HEARTBEAT:
                        yield json.dumps({"st": "wait"}) + "\n"
                        continue
                    etype = getattr(event, "type", "") or ""
                    if etype == "response.failed":
                        failed = getattr(event, "response", None)
                        failure = field(failed, "error", None)
                        message = field(failure, "message", None) or field(failure, "code", None) or "La réponse IA a échoué."
                        raise RuntimeError(f"OpenAI response.failed: {message}")
                    if etype.startswith("response.web_search_call") and not yielded and not searching_announced:
                        # Le modèle cherche vraiment sur le web : la page le dit au lieu de trois points muets
                        # (jusqu'à 16 s avant le premier mot, journaux Render du 18 octobre 2026).
                        searching_announced = True
                        yield json.dumps({"st": "web"}) + "\n"
                    if "annotation" in etype or "web_search" in etype or "output_item" in etype or etype.endswith(".completed"):
                        extra = extract_sources(event)
                        if extra:
                            sources = extra
                    delta = event_delta(event)
                    if etype in ("response.completed", "response.incomplete"):
                        resp = getattr(event, "response", None)
                        completed = etype == "response.completed"
                        cut = not completed and is_cut_by_length(resp)
                        filtered = not completed and field(field(resp, "incomplete_details"), "reason") == "content_filter"
                        if resp is not None and (completed or cut):
                            sources = extract_sources(resp, event) or sources
                            # Une réponse peut arriver tout entière à la fin, même à la limite de longueur.
                            if not yielded:
                                full = clean_answer(getattr(resp, "output_text", "") or "")
                                if full:
                                    visual.pending = ""
                                delta = full
                    delta = visual.feed(delta)
                    # Les espaces entre deux mots comptent, un flux de blancs ne constitue pas une réponse.
                    if delta and (yielded or delta.strip()):
                        if not first_output_logged:
                            first_output_logged = True
                            logger.info("chat_ttfb_ms %.2f", (time.perf_counter() - started_at) * 1000)
                        yielded = True
                        answer_parts.append(delta)
                        first_word()
                        yield json.dumps({"d": delta}, ensure_ascii=False) + "\n"
                if not yielded:
                    if visual.pending.strip() and not filtered:
                        if enrichments is not None:
                            enrichments.cancel()
                        reply, sources, image, maps = visual.pending, [], None, None
                    elif filtered or payload.get("chat_openai_relay") or (payload.get("fichier") or {}).get("bloc"):
                        # Ne pas relancer un refus, refaire le relais ou renvoyer la même pièce.
                        if enrichments is not None:
                            enrichments.cancel()
                        reply, sources, image, maps = "", [], None, None
                    elif enrichments is not None:
                        # Les enrichissements déjà lancés servent encore : un seul appel texte en plus.
                        response = create_response(payload, stream=False)
                        reply = clean_answer(getattr(response, "output_text", "") or "")
                        sources = extract_sources(response) or sources
                        image, maps = chat_enrichment_result(enrichments)
                        mark_incomplete(payload, response)
                    else:
                        reply, sources, image, maps = complete_reply(payload)
                    reply, image = visual.resolve(reply, image)
                    completed = bool(reply) and not payload.get("reply_incomplete")
                    cut = bool(reply) and bool(payload.get("reply_cut"))
                    # Jamais de bulle vide : la base de connaissances, sinon un message clair.
                    if not reply:
                        trace.status = "secours"
                        reply = empty_reply(payload, filtered=filtered)
                    if cut:
                        reply = with_cut_notice(reply, payload.get("language", "fr"))
                    answer_parts.append(reply)
                    first_word()
                    yield json.dumps({"d": reply}, ensure_ascii=False) + "\n"
                else:
                    # Signal de photos écrit après quelques mots, ou crochet final gardé en attente.
                    rest, photos = visual.resolve(visual.pending, None)
                    if rest:
                        answer_parts.append(rest)
                        yield json.dumps({"d": rest}, ensure_ascii=False) + "\n"
                    if cut:
                        notice = "\n\n" + cut_notice(payload.get("language", "fr"))
                        answer_parts.append(notice)
                        yield json.dumps({"d": notice}, ensure_ascii=False) + "\n"
                    if payload.get("visual_requested"):
                        if enrichments is not None:
                            enrichments.cancel()
                        sources, image, maps = [], photos, None
                    elif enrichments is not None:
                        image, maps = chat_enrichment_result(enrichments)
                    elif run_chat_enrichments:
                        image, maps = run_chat_enrichments(payload)
                    else:
                        image = None
                        maps = None
                sources = merged_sources(sources)
                final_reply = clean_answer("".join(answer_parts))
                for extra_event in finishing_events(final_reply, sources, image, maps):
                    yield json.dumps(extra_event, ensure_ascii=False) + "\n"
                # Une réponse coupée (limite de longueur) ou de secours ne doit pas être resservie 12 h à tout le monde.
                if answer_cache is not None and key and completed and not payload.get("visual_requested"):
                    answer_cache.set(key, reply=final_reply, sources=sources, image=image, maps=maps)
                trace.ok()
                yield json.dumps({"done": True}) + "\n"
            except GeneratorExit:
                # Le navigateur a fermé le flux avant la fin de la réponse.
                if enrichments is not None:
                    enrichments.cancel()
                raise
            except Exception as exc:
                if enrichments is not None:
                    enrichments.cancel()
                logger.exception("Erreur stream /chat")
                trace.end("fournisseur")
                trace.model = payload.get(PAYLOAD_KEY)
                # Rien n'a encore été affiché : répondre avec la base plutôt qu'une erreur.
                fallback = None if yielded else fallback_for(payload)
                if fallback:
                    logger.warning("chat_fallback_used mode=stream")
                    trace.status = "secours"
                    first_word()
                    yield json.dumps({"d": fallback}, ensure_ascii=False) + "\n"
                    places = places_with_booking(payload.get("message", ""), payload.get("language", "fr"))
                    if places:
                        yield json.dumps({"places": places}, ensure_ascii=False) + "\n"
                    yield json.dumps({"degraded": True, "done": True}) + "\n"
                    return
                trace.status = "erreur"
                yield json.dumps({"error": public_error(exc, payload.get("language", "fr"))}, ensure_ascii=False) + "\n"

        return Response(stream_with_context(generate()), mimetype="application/x-ndjson", headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"})

    @app.post("/chat")
    @require_json_post
    def chat():
        # Une ligne de journal « latence » par requête (étapes, premier mot, cache) : des nombres, jamais de texte.
        return LatencyTrace("chat").run(app, chat_body)
