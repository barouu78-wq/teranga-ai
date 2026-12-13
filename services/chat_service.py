"""Chat response orchestration extracted from the Flask application."""

import time
from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor

from .backup_ai import backup_enabled, claude_events, claude_is_primary, claude_model, claude_response
from .latency import note_model
from .model_params import clean_model_name, openai_complex_model, openai_model
from .orchestrator import build_agent_plan, run_enrichments
from .truncation import mark_incomplete

# Images et carte dépendent d'appels réseau lents (Google, Wikimedia) : elles
# sont lancées en parallèle de la génération du texte au lieu de l'attendre.
_ENRICHMENT_EXECUTOR = ThreadPoolExecutor(max_workers=8, thread_name_prefix="teranga-enrich")
ENRICHMENT_TIMEOUT = 12.0


def build_chat_service(
    *,
    client,
    model,
    complex_model=None,
    logger,
    build_model_kwargs,
    reasoning_effort,
    search_context_size,
    preferred_domains,
    create_openai_response,
    clean_answer,
    extract_sources,
    fetch_topic_images,
    lookup_map,
    should_fetch_map,
    reasoning_override=None,
):
    # L'application transmet les variables d'environnement telles quelles : un nom vide ou
    # invalide retombe sur la valeur configurée, puis sur le défaut (voir model_params.py).
    model = clean_model_name(model, openai_model())
    complex_model = clean_model_name(complex_model, openai_complex_model())

    # Le plan est déterministe pour une requête : calculé une fois, puis réutilisé
    # par create_response, model_kwargs et les enrichissements.
    plans = OrderedDict()

    def agent_plan(payload):
        key = id(payload)
        hit = plans.get(key)
        if hit is not None and hit[0] is payload:
            return hit[1]
        plan = build_agent_plan(
            payload,
            model=model,
            complex_model=complex_model,
        )
        plans[key] = (payload, plan)
        while len(plans) > 32:
            plans.popitem(last=False)
        return plan

    def model_kwargs(payload, stream):
        plan = agent_plan(payload)
        return build_model_kwargs(
            payload,
            model=plan.model,
            reasoning_effort=reasoning_effort,
            search_context_size=search_context_size,
            preferred_domains=preferred_domains,
            stream=stream,
            reasoning_override=reasoning_override,
        )

    def claude_kwargs(payload):
        kwargs = {
            "system": payload.get("instructions", ""),
            # Réponses courtes (V5) : l'essentiel en 5 à 8 lignes ; « Plus de détails » développe dans cette limite.
            "max_tokens": 1500,
            "timeout": 60.0,
            "web": bool(payload.get("use_web")),
        }
        if piece_pour_claude(payload):
            kwargs["attachment"] = piece_pour_claude(payload)
        return kwargs

    def piece_pour_claude(payload):
        """Bloc d'une photo ou d'un PDF joint : seul Claude le lit ici (un Word est déjà du texte dans la question)."""
        return (payload.get("fichier") or {}).get("bloc")

    def claude_stream(payload):
        """Flux Claude ; si Claude échoue ou finit sans rien écrire, OpenAI prend le relais."""
        wrote = False
        try:
            for event in claude_events(payload.get("input_text") or payload.get("message", ""), **claude_kwargs(payload)):
                if event.type == "response.output_text.delta":
                    if not wrote and not (event.delta or "").strip():
                        continue
                    wrote = True
                elif event.type in ("response.completed", "response.incomplete"):
                    texte_final = getattr(getattr(event, "response", None), "output_text", "")
                    if wrote or (texte_final or "").strip() or piece_pour_claude(payload):
                        yield event
                        return
                    break
                yield event
            # Un flux peut aussi se fermer sans événement final.
            if wrote or piece_pour_claude(payload):
                return
            if hasattr(logger, "warning"):
                logger.warning("chat_claude_primary_empty")
        except Exception:
            if wrote or piece_pour_claude(payload):
                raise  # une photo ou un PDF n'est jamais envoyé sans lui à une autre IA, qui répondrait sans l'avoir vu
            if hasattr(logger, "exception"):
                logger.exception("chat_claude_primary_failed")
        # Hors du bloc ci-dessus : une erreur d'OpenAI n'est pas prise pour une erreur de Claude, et OpenAI n'est
        # jamais appelé deux fois (relecture Codex de la PR #687).
        payload["chat_openai_relay"] = True
        yield from openai_response(payload, True)

    def fichier_sans_fournisseur(payload):
        return bool(piece_pour_claude(payload)) and not backup_enabled()

    def create_response(payload, stream):
        if fichier_sans_fournisseur(payload):
            raise RuntimeError("fichier joint sans Claude configuré")
        if claude_is_primary() or piece_pour_claude(payload):
            note_model(payload, claude_model())  # pour la ligne de latence ; openai_response le remplace si OpenAI prend le relais
            if hasattr(logger, "info"):
                logger.info("chat_ai_provider claude")
            if stream:
                return claude_stream(payload)
            try:
                response = claude_response(payload.get("input_text") or payload.get("message", ""), **claude_kwargs(payload))
                if str(getattr(response, "output_text", "") or "").strip() or piece_pour_claude(payload):
                    return response
                # Réponse vide : OpenAI prend le relais, comme pour une erreur.
                if hasattr(logger, "warning"):
                    logger.warning("chat_claude_primary_empty")
            except Exception:
                if piece_pour_claude(payload):
                    raise
                if hasattr(logger, "exception"):
                    logger.exception("chat_claude_primary_failed")
        return openai_response(payload, stream)

    def openai_response(payload, stream):
        plan = agent_plan(payload)
        note_model(payload, plan.model)  # pour la ligne de latence
        # Secours = l'autre modèle configuré (et non des noms en dur).
        fallback_model = model if plan.model == complex_model else complex_model
        if hasattr(logger, "info"):
            logger.info(
                "chat_agent_plan model=%s steps=%s planner=%s deep_reasoning=%s web=%s images=%s map=%s",
                plan.model,
                ",".join(plan.steps),
                plan.planner,
                plan.deep_reasoning,
                plan.use_web,
                plan.use_images,
                plan.use_map,
            )
        return create_openai_response(
            client,
            payload,
            build_kwargs=model_kwargs,
            model=plan.model,
            logger=logger,
            stream=stream,
            fallback_models=tuple(m for m in (fallback_model,) if m and m != plan.model),
        )

    def complete_enrichments(payload):
        started_at = time.perf_counter()
        plan = agent_plan(payload)
        result = run_enrichments(
            plan,
            message=payload.get("message", ""),
            contextual_query=payload.get("contextual_query") or payload.get("message", ""),
            fetch_images=fetch_topic_images,
            lookup_map=lookup_map,
            should_fetch_map=should_fetch_map,
            logger=logger,
        )
        if hasattr(logger, "info"):
            logger.info("chat_enrichment_ms %.2f", (time.perf_counter() - started_at) * 1000)
        return result

    def start_enrichments(payload):
        """Les réponses sans image ni carte ne doivent pas attendre une place dans la file."""
        try:
            plan = agent_plan(payload)
            if (plan.use_images or plan.use_map) and not fichier_sans_fournisseur(payload):
                return _ENRICHMENT_EXECUTOR.submit(complete_enrichments, payload)
        except Exception:
            # La préparation des images et de la carte est facultative, comme leur récupération.
            if hasattr(logger, "exception"):
                logger.exception("chat_enrichment_failed")
        empty = Future()
        empty.set_result((None, None))
        return empty

    def enrichment_result(future):
        try:
            return future.result(timeout=ENRICHMENT_TIMEOUT)
        except TimeoutError:
            # Seule une recherche encore en attente peut être annulée.
            future.cancel()
            if hasattr(logger, "warning"):
                logger.warning("chat_enrichment_timeout")
            return None, None
        except Exception:
            if hasattr(logger, "exception"):
                logger.exception("chat_enrichment_failed")
            return None, None

    def complete_reply(payload):
        enrichments = start_enrichments(payload)
        try:
            response = create_response(payload, stream=False)
            # Coupée par la limite de longueur : la route ne la met pas en cache et ajoute la mention « Réponse coupée ».
            mark_incomplete(payload, response)
            text = clean_answer(getattr(response, "output_text", "") or "")
        except Exception:
            enrichments.cancel()
            raise
        image, map_result = enrichment_result(enrichments)
        return (
            text,
            extract_sources(response),
            image,
            map_result,
        )

    return {
        "model_kwargs": model_kwargs,
        "create_response": create_response,
        "complete_reply": complete_reply,
        "complete_enrichments": complete_enrichments,
        "start_enrichments": start_enrichments,
        "enrichment_result": enrichment_result,
    }
