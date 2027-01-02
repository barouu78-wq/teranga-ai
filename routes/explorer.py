"""Explorer routes and image lookup endpoints."""

import hashlib
import json
import re
import threading
import time
from collections import OrderedDict
from urllib.parse import unquote

from flask import Response, jsonify, request

from services.explorer import render_explorer_page
from services.images import THUMB_STEPS, _normalize, smaller_thumb
from services.place_photos import curated_images, gallery, without_excluded

IMAGE_CACHE_TTL = 6 * 60 * 60
EMPTY_CACHE_TTL = 15 * 60
ERROR_CACHE_TTL = 60
# Dernières photos trouvées d'un lieu de la base, resservies seulement quand Wikimedia est en panne ou saturé.
RESERVE_TTL = 30 * 24 * 60 * 60
IMAGE_CACHE_MAX = 512
# v4 : ne pas resservir les photos écartées le 31 décembre 2026 (réserve gardée 30 jours).
_REDIS_PREFIX = "teranga:explorer-img:v4:"


def article_titles(title, region_names=()):
    """Titres d'articles Wikipédia à essayer pour un lieu : nom complet, puis nom court.

    « Île de Saint-Louis » → ["Île de Saint-Louis", "Saint-Louis"] ; le nom court
    est ignoré s'il désigne une région entière (« Corniche de Dakar » ≠ Dakar).
    """
    from services.image_topics import _short_place_name

    name = str(title or "").split("/")[0].strip()[:120]
    if not name:
        return []
    titles = [name]
    short = _short_place_name(name)
    if short and short.casefold() not in {r.casefold() for r in region_names}:
        titles.append(short)
    return titles


def source_article_titles(place, region_names=()):
    """Articles de Wikipédia cités dans les sources du lieu et qui portent son nom ou un de ses autres noms.

    « Vieux Rufisque » → « Rufisque ». Un article voisin (« Baaba Maal » pour Podor) ou une région entière est écarté.
    """
    def words(value):
        return " " + " ".join(re.findall(r"[a-z0-9]+", _normalize(value))) + " "

    names = [words(n) for n in [place.get("name"), *(place.get("aliases") or [])] if len(str(n or "")) >= 4]
    regions = {words(r) for r in region_names}
    titles = []
    for source in place.get("sources") or []:
        _, found, page = str(source).partition("://fr.wikipedia.org/wiki/")
        title = unquote(page.split("#")[0].split("?")[0]).replace("_", " ").strip()[:120]
        if found and words(title) not in regions and any(n in words(title) for n in names):
            titles.append(title)
    return titles


def register_explorer_routes(app, knowledge, fetch_commons_images, image_proxy_url, rate_guard=None, fetch_article_images=None, redis_client=None):
    region_names = [str(r.get("name", "")) for r in knowledge.get("regions", []) if isinstance(r, dict)]
    places_by_name = {
        str(p.get("name", "")).casefold(): p for p in knowledge.get("places", []) if isinstance(p, dict) and p.get("name")
    }
    # Redis partage les galeries entre les workers et les conserve après un déploiement.
    cache = OrderedDict()
    cache_lock = threading.Lock()

    def _redis_key(key):
        return _REDIS_PREFIX + hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]

    def cached_images(query):
        key = query.casefold()
        now = time.time()
        with cache_lock:
            hit = cache.get(key)
            if hit and now < hit[0]:
                cache.move_to_end(key)
                return [dict(item) for item in hit[1]]
        if redis_client is not None:
            try:
                raw = redis_client.get(_redis_key(key))
                if raw:
                    images = json.loads(raw)
                    if isinstance(images, list):
                        images = [dict(item) for item in images if isinstance(item, dict)]
                        # Copie locale : les visites suivantes évitent un aller-retour Redis.
                        try:
                            ttl = int(redis_client.ttl(_redis_key(key)))
                        except Exception:
                            # Sans durée fiable, servir la réponse sans prolonger la panne en mémoire.
                            return images
                        if ttl <= 0:
                            return images
                        with cache_lock:
                            cache[key] = (now + ttl, [dict(item) for item in images])
                            cache.move_to_end(key)
                            while len(cache) > IMAGE_CACHE_MAX:
                                cache.popitem(last=False)
                        return images
            except Exception:
                app.logger.warning("explorer-image redis get failed")
        return None

    def store_images(query, images, ttl):
        key = query.casefold()
        with cache_lock:
            cache[key] = (time.time() + ttl, [dict(item) for item in images])
            cache.move_to_end(key)
            while len(cache) > IMAGE_CACHE_MAX:
                cache.popitem(last=False)
        if redis_client is not None:
            try:
                redis_client.setex(_redis_key(key), ttl, json.dumps(images, ensure_ascii=False))
            except Exception:
                app.logger.warning("explorer-image redis set failed")

    def _reserve_key(query, title):
        """Clé de la réserve d'un lieu, vide si la recherche n'est pas une de celles prévues pour ce lieu.

        Sans ce contrôle, « query=chats&title=Thiès » rangerait des photos de chats pour Thiès pendant un mois.
        """
        place = places_by_name.get(title.casefold())
        if redis_client is None or not place or query not in [place["name"], *(place.get("image_queries") or [])]:
            return ""
        return _REDIS_PREFIX + "reserve:" + hashlib.sha256(title.casefold().encode("utf-8")).hexdigest()[:32]

    def keep_reserve(query, title, images):
        key = _reserve_key(query, title)
        if key:
            try:
                redis_client.setex(key, RESERVE_TTL, json.dumps(images, ensure_ascii=False))
            except Exception:
                app.logger.warning("explorer-image redis reserve failed")

    def reserve_images(query, title):
        key = _reserve_key(query, title)
        try:
            images = json.loads((redis_client.get(key) if key else None) or "[]")
        except Exception:
            app.logger.warning("explorer-image redis reserve failed")
            return []
        return [dict(item) for item in images if isinstance(item, dict)] if isinstance(images, list) else []

    def find_images(query, title):
        failed = False
        place = places_by_name.get(str(title or "").casefold())
        place_id = place.get("id") if place else None

        def _try(source, fn, term):
            nonlocal failed
            try:
                return without_excluded(place_id, fn(term, limit=4) or [])
            except Exception as exc:
                failed = True
                app.logger.warning("explorer-image %s: %s %s", source, type(exc).__name__, getattr(exc, "code", ""))
                return []

        # 1. Photos de l'article Wikipédia du lieu (nom complet, nom court, puis article cité dans ses sources).
        if title and fetch_article_images:
            articles = article_titles(title, region_names) + (source_article_titles(place, region_names) if place else [])
            for article in dict.fromkeys(articles):
                images = _try("article", fetch_article_images, article)
                if images:
                    return images, IMAGE_CACHE_TTL
        # 2. Recherche Commons : la requête demandée, puis les autres requêtes
        #    prévues pour ce lieu dans la base, puis « <nom> Sénégal ».
        queries = [query]
        if place:
            queries += [str(q) for q in place.get("image_queries") or [] if q]
            queries.append(str(place.get("name", "")).split("/")[0].strip() + " Sénégal")
        for commons_query in list(dict.fromkeys(q for q in queries if q.strip()))[:4]:
            images = _try("commons", fetch_commons_images, commons_query)
            if images:
                for item in images:
                    item["display_url"] = image_proxy_url(item.get("url", ""))
                return images, IMAGE_CACHE_TTL
        if failed:
            # Laisser souffler la source sans conclure que le lieu est sans photo.
            return [], ERROR_CACHE_TTL
        app.logger.info("explorer-image none query=%r title=%r", query, title)
        return [], EMPTY_CACHE_TTL

    def sized(images):
        """Vignettes plus étroites quand la page le demande (?w=500 : cartes de l'accueil) ; le cache garde la grande."""
        try:
            width = int(request.args.get("w", ""))
        except ValueError:
            return images
        if width not in THUMB_STEPS:
            return images
        out = []
        for item in images:
            item = dict(item)
            small = smaller_thumb(item.get("url", ""), width)
            if small != item.get("url"):
                item["url"] = small
                if str(item.get("display_url", "")).startswith("/image-proxy"):
                    item["display_url"] = image_proxy_url(small)
            out.append(item)
        return out

    @app.get("/explorer-image")
    def explorer_image():
        query = request.args.get("query", "").strip()[:180]
        title = request.args.get("title", "").strip()[:120]
        if not query:
            return jsonify({"images": []})
        # Photos décidées pour ce lieu : ni recherche, ni cache, ni limite de débit à consommer.
        curated = curated_images(places_by_name.get(title.casefold(), {}).get("id"))
        if curated is not None:
            for item in curated:
                item["display_url"] = item.get("display_url") or image_proxy_url(item["url"])
            return jsonify({"images": sized(curated)})
        cache_name = f"{query}|{title}"
        images = cached_images(cache_name)
        if images is not None:
            return jsonify({"images": sized(images)})
        if rate_guard is not None:
            blocked = rate_guard("explorer_image")
            if blocked is not None:
                return blocked
        images, ttl = find_images(query, title)
        if images:
            keep_reserve(query, title, images)
        elif ttl == ERROR_CACHE_TTL:
            images = reserve_images(query, title)
            if images:
                ttl = EMPTY_CACHE_TTL  # Wikimedia souffle un quart d'heure, puis on réessaie.
        # Une ou deux photos choisies pour ce lieu : elles passent devant celles de la recherche.
        chosen = gallery(places_by_name.get(title.casefold(), {}).get("id"))
        images = [dict(item, display_url=image_proxy_url(item["url"])) for item in chosen] + images
        store_images(cache_name, images, ttl)
        return jsonify({"images": sized(images)})

    @app.get("/explorer")
    def explorer():
        html = render_explorer_page(
            knowledge.get("places", []),
            knowledge.get("regions", []),
            request.args.get("region", ""),
        )
        return Response(html, mimetype="text/html")
