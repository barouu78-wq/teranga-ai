"""Claude (Anthropic) : IA de secours, ou IA principale si AI_PRINCIPALE=claude.

Tout est inactif tant que ANTHROPIC_API_KEY n'est pas défini sur l'hébergeur.
- Secours : quand OpenAI ne répond pas, Claude donne quand même une réponse écrite.
- Principale : AI_PRINCIPALE=claude fait passer le chat et le planificateur par
  Claude (avec sa recherche web) ; OpenAI devient alors le secours.
La voix reste toujours sur OpenAI.

Les flux Claude sont traduits en événements au format de l'API Responses
d'OpenAI (`response.output_text.delta`, `response.completed`…) : les routes
existantes les lisent sans savoir quelle IA a répondu.
"""

from __future__ import annotations

import os
import threading
from types import SimpleNamespace
from typing import Any, Iterator

# Chargé au démarrage de chaque processus Gunicorn, pas à la première question : l'import seul prend 1,7 s
# (plus sur Render) et retardait le premier mot du chat de 4 à 9 s après chaque mise en ligne (journaux du
# 15 au 18 novembre 2026, tests/test_claude_demarrage.py).
import anthropic

from .truncation import is_cut_by_length, with_cut_notice

DEFAULT_MODEL = "claude-opus-5-5"
# Re-exécute côté serveur une demande refusée par prudence sur le modèle recommandé.
FALLBACK_BETA = "server-side-fallback-2026-07-01"
# Une seule recherche web : chacune ajoute plusieurs secondes, et 3 au plus menaient à ~8,5 s par réponse
# (journaux de latence de Render, 3 au 8 décembre 2026).
# « direct » : Claude lit les résultats lui-même. Par défaut, cette version lui fait d'abord écrire et lancer un programme
# qui les trie, et rien ne s'affichait pendant 9 à 14 s (journaux du 27 au 31 décembre 2026). En échange, les résultats
# entiers comptent dans le texte lu par l'IA : coût et vitesse à comparer sur le site (docs/MESURE-LATENCE.md).
WEB_SEARCH_TOOL = {"type": "web_search_20260209", "name": "web_search", "max_uses": 1, "allowed_callers": ["direct"]}
MAX_CONTINUATIONS = 2

_client_lock = threading.Lock()
_clients: dict[str, Any] = {}


def backup_enabled() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY", "").strip())


def claude_is_primary() -> bool:
    """Vrai si AI_PRINCIPALE=claude et que la clé Anthropic est en place."""
    return os.getenv("AI_PRINCIPALE", "openai").strip().lower() == "claude" and backup_enabled()


def claude_model() -> str:
    return os.getenv("ANTHROPIC_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def _client():
    key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    with _client_lock:
        client = _clients.get(key)
        if client is None:
            # Pas de nouvelle tentative : le secours OpenAI prend le relais plus vite.
            client = anthropic.Anthropic(api_key=key, max_retries=0)
            _clients.clear()
            _clients[key] = client
        return client


def _sources(content) -> list[dict]:
    """Pages citées par la recherche web de Claude (titre + adresse), sans doublon."""
    found, seen = [], set()
    for block in content or []:
        for citation in getattr(block, "citations", None) or []:
            url = str(getattr(citation, "url", "") or "")
            if url.startswith(("http://", "https://")) and url not in seen:
                seen.add(url)
                found.append({"url": url, "title": str(getattr(citation, "title", "") or "")})
    return found[:5]


def _text(content) -> str:
    return "".join(getattr(b, "text", "") or "" for b in content or [] if getattr(b, "type", "") == "text")


def claude_events(
    prompt: str,
    *,
    system: str = "",
    max_tokens: int = 4000,
    timeout: float = 60.0,
    web: bool = False,
    effort: str = "low",
    client: Any = None,
    attachment: dict | None = None,
) -> Iterator[SimpleNamespace]:
    """Flux Claude au format des événements OpenAI Responses.

    Lève une exception si Claude échoue ou refuse sans rien écrire : l'appelant
    passe alors au secours.
    """
    client = client or _client()
    # Fichier joint (services/fichiers.py) : son bloc `image` ou `document` passe avant le texte de la question.
    content: Any = [attachment, {"type": "text", "text": str(prompt)}] if attachment else str(prompt)
    messages: list[dict] = [{"role": "user", "content": content}]
    params: dict[str, Any] = {
        "model": claude_model(),
        "max_tokens": int(max_tokens),
        "output_config": {"effort": effort},
        "betas": [FALLBACK_BETA],
        "fallbacks": "default",
        "timeout": timeout,
    }
    if system:
        params["system"] = str(system)
    if web:
        params["tools"] = [WEB_SEARCH_TOOL]
    parts: list[str] = []
    sources: list[dict] = []
    stop_reason = None
    usage = {"input_tokens": 0, "output_tokens": 0}
    for _ in range(MAX_CONTINUATIONS + 1):
        with client.beta.messages.stream(messages=messages, **params) as stream:
            for event in stream:
                kind = getattr(event, "type", "")
                if kind == "content_block_start":
                    block = getattr(event, "content_block", None)
                    if getattr(block, "type", "") == "server_tool_use" and getattr(block, "name", "") == "web_search":
                        # Même nom que l'API Responses : la route affiche « Je cherche des informations à jour… ».
                        yield SimpleNamespace(type="response.web_search_call.in_progress")
                elif kind == "content_block_delta" and getattr(event.delta, "type", "") == "text_delta":
                    text = event.delta.text
                    if text:
                        parts.append(text)
                        yield SimpleNamespace(type="response.output_text.delta", delta=text)
            message = stream.get_final_message()
        stop_reason = getattr(message, "stop_reason", None)
        for name in usage:
            usage[name] += int(getattr(getattr(message, "usage", None), name, 0) or 0)
        sources = (sources + [s for s in _sources(message.content) if s not in sources])[:5]
        if stop_reason != "pause_turn":
            break
        # La recherche web a atteint sa limite d'étapes : on relance pour finir la réponse.
        messages = messages + [{"role": "assistant", "content": message.content}]
    if stop_reason == "refusal" and not parts:
        raise RuntimeError("Claude refusal")
    text = "".join(parts)
    # « pause_turn » encore là après les relances : la recherche web n'a pas laissé finir la réponse. Incomplète, elle
    # n'est jamais mise en cache (sinon servie toute la journée à la même question : audit du 27 novembre 2026).
    kind = "response.incomplete" if stop_reason in ("max_tokens", "pause_turn") else "response.completed"
    status = "incomplete" if kind == "response.incomplete" else "completed"
    yield SimpleNamespace(type=kind, response=SimpleNamespace(output_text=text, sources=sources, usage=SimpleNamespace(**usage), status=status))


def claude_response(prompt: str, **kwargs) -> SimpleNamespace:
    """Réponse complète (objet avec output_text et sources), comme responses.create."""
    final = SimpleNamespace(output_text="", sources=[], usage=None)
    for event in claude_events(prompt, **kwargs):
        if event.type in ("response.completed", "response.incomplete"):
            final = event.response
    return final


def backup_complete(
    prompt: str,
    *,
    system: str = "",
    max_tokens: int = 2000,
    timeout: float = 60.0,
    client: Any = None,
    language: str | None = None,
) -> str:
    """Texte de la réponse de Claude, ou "" si Claude n'est pas configuré.

    Avec `language` (chat), si Claude s'arrête à la limite de longueur, la mention « Réponse coupée » est ajoutée
    dans cette langue. Sans `language` (planificateur : le texte est du JSON), le texte est rendu tel quel."""
    if not backup_enabled() or not str(prompt or "").strip():
        return ""
    final = claude_response(prompt, system=system, max_tokens=max_tokens, timeout=timeout, client=client)
    text = final.output_text.strip()
    return with_cut_notice(text, language) if language and is_cut_by_length(final) else text
