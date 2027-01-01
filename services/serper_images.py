"""Essai Google Images via Serper. Seuls des titres publics prédéfinis quittent le serveur."""
import json
import os
import re
from http.client import HTTPSConnection
from urllib.parse import quote, unquote, urlencode, urlsplit

from .images import image_proxy_url, usable_wiki_image, wikimedia_user_agent
from .photo_search import PLACE_ALIASES, fold_place_text, term_position

_counter = None
_catalog = {}
_BUDGET = "teranga:serper:pilote:v1"
_MAX = 50


def configure(redis_client, knowledge):
    global _counter, _catalog
    names = [name for aliases in PLACE_ALIASES.values() for name in aliases]
    for group in ("places", "regions", "dishes"):
        for item in knowledge.get(group) or []:
            if isinstance(item, dict):
                names.extend([item.get("name"), *(item.get("image_queries") or [])])
    _catalog = {fold_place_text(name): name for name in names if isinstance(name, str) and name.strip()}
    _counter = redis_client


def _json(host, path, body=None, headers=None):
    conn = HTTPSConnection(host, timeout=2)
    try:
        conn.request("POST" if body else "GET", path, body=body, headers=headers or {})
        response = conn.getresponse()
        if response.status != 200:
            return {}
        raw = response.read(500001)
        return json.loads(raw) if len(raw) <= 500000 else {}
    finally:
        conn.close()


def _titles(results):
    titles = []
    for item in results.get("images", [])[:10]:
        link = urlsplit(item.get("link") or "")
        if link.scheme != "https" or link.netloc != "commons.wikimedia.org":
            continue
        path = unquote(link.path)
        if re.fullmatch(r"/wiki/File:[^/|#\x00-\x1f]{1,220}\.(?:jpe?g|png|webp)", path, re.I):
            titles.append(path[6:].replace("_", " "))
    return list(dict.fromkeys(titles))


def _verified(titles, subject):
    if not titles:
        return []
    params = urlencode({"action": "query", "format": "json", "titles": "|".join(titles),
                        "prop": "imageinfo", "iiprop": "url|mime|extmetadata", "iiurlwidth": 960,
                        "iiextmetadatafilter": "LicenseShortName|Artist"})
    data = _json("commons.wikimedia.org", "/w/api.php?" + params,
                 headers={"User-Agent": wikimedia_user_agent()})
    pages = {p["title"]: p for p in data.get("query", {}).get("pages", {}).values()}
    out = []
    for title in titles:
        info = (pages.get(title, {}).get("imageinfo") or [{}])[0]
        if info.get("mime") not in {"image/jpeg", "image/png", "image/webp"}:
            continue
        if term_position(title[5:], subject) is None:
            continue
        meta = info.get("extmetadata", {})
        license_name = meta.get("LicenseShortName", {}).get("value", "")
        if not re.fullmatch(r"Public domain|CC0(?: 1\.0)?|CC BY(?:-SA)? [1-4]\.0", license_name):
            continue
        author = re.sub("<[^>]+>", "", meta.get("Artist", {}).get("value", "")).strip()
        if license_name.startswith("CC BY") and not author:
            continue
        url = usable_wiki_image(info.get("thumburl") or info.get("url"))
        if url:
            out.append({"url": url, "display_url": image_proxy_url(url), "alt": title[5:],
                        "credit": " · ".join(filter(None, [author, license_name, "Wikimedia Commons"])),
                        "artist": author, "license": license_name, "search_query": subject,
                        "page_url": "https://commons.wikimedia.org/wiki/" + quote(title, safe=":")})
    return out


def enabled():
    return bool(_counter is not None and os.getenv("SERPER_IMAGES_ENABLED") == "1"
                and os.getenv("SERPER_API_KEY", "").strip())


def search(title):
    """Un appel réservé avant envoi, y compris si le fournisseur échoue. Pas de relance."""
    key = os.getenv("SERPER_API_KEY", "").strip()
    subject = _catalog.get(fold_place_text(title))
    if subject:
        subject = re.sub(r"\s+\(?s[ée]n[ée]gal\)?$", "", subject, flags=re.I)
    if not key or not subject or _counter is None or os.getenv("SERPER_IMAGES_ENABLED") != "1":
        return []
    try:
        cache = "teranga:images:commons:v1:" + subject
        hit = _counter.get(cache)
        if hit:
            return json.loads(hit)
        if _counter.incr(_BUDGET) > _MAX:
            return []
        body = json.dumps({"q": subject + " Sénégal site:commons.wikimedia.org/wiki/File:",
                           "gl": "sn", "hl": "fr", "num": 10}).encode()
        found = _json("google.serper.dev", "/images", body,
                      {"X-API-KEY": key, "Content-Type": "application/json"})
        photos = _verified(_titles(found), subject)
        _counter.setex(cache, 3600 if photos else 300, json.dumps(photos))
        return photos
    except Exception:
        # Pas de trace contenant les en-têtes ou le texte. La galerie habituelle prend le relais.
        return []
