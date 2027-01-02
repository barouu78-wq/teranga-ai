"""Topic image orchestration independent from Flask request handling."""

from __future__ import annotations

import re
import time
import unicodedata
from collections.abc import Callable, Mapping, Sequence

from . import serper_images
from .photo_search import photo_subjects, term_position
from .place_photos import COMPLETE, curated_images, gallery, without_excluded


# Clé : requête principale, titres cherchés, nombre de photos, page, fournisseurs.
_TOPIC_IMAGE_CACHE: dict[tuple, tuple[float, list[dict]]] = {}
_TOPIC_IMAGE_CACHE_TTL = 300.0
_TOPIC_IMAGE_CACHE_MAX = 128
# « Plus de photos » : trois suites au plus (32 photos), puis Teranga dit qu'il n'en a pas d'autres. La borne limite
# aussi les recherches qu'un historique fabriqué pourrait déclencher (chaque page recalcule les précédentes, en cache).
MAX_PHOTO_PAGE = 3


def _cached_topic_images(key: tuple) -> list[dict] | None:
    cached = _TOPIC_IMAGE_CACHE.get(key)
    if not cached:
        return None
    stored_at, photos = cached
    if time.monotonic() - stored_at >= _TOPIC_IMAGE_CACHE_TTL:
        _TOPIC_IMAGE_CACHE.pop(key, None)
        return None
    return [dict(photo) for photo in photos]


def _store_topic_images(key: tuple, photos: list[dict]) -> None:
    if len(_TOPIC_IMAGE_CACHE) >= _TOPIC_IMAGE_CACHE_MAX:
        oldest_key = min(list(_TOPIC_IMAGE_CACHE.items()), key=lambda entry: entry[1][0])[0]
        _TOPIC_IMAGE_CACHE.pop(oldest_key, None)
    _TOPIC_IMAGE_CACHE[key] = (time.monotonic(), [dict(photo) for photo in photos])


def _term_position(text: object, candidate: object, normalize: Callable[[object], str]) -> int | None:
    """Où le lieu est cité dans le message (graphies équivalentes : Goree/Gorée, St/Saint-Louis)."""
    return term_position(normalize(text), normalize(candidate).strip())


# Lieux cités comme repère ou exclus : « près de Mbour », « pas de Dakar », « depuis Dakar »…
# Ce ne sont pas les lieux dont on veut des photos.
_SECONDARY_MARKER = re.compile(
    r"(?<!\w)(?:pas|sans|non|hors|sauf|a part|autre que|plutot que|loin|pres|proche|a cote|autour|"
    r"depuis|a partir|au depart|a proximite|not|without|except|excluding|instead of|rather than|"
    r"near|around|next to|close to|far from)(?!\w)"
)
_CLAUSE_END = re.compile(r"[,;.!?]|(?<!\w)(?:mais|but|plutot|rather)(?!\w)")


def _plain_letters(text: str) -> str:
    """Minuscules sans accents, de même longueur que `text` (pour repérer des positions)."""
    out = []
    for char in text:
        base = "".join(c for c in unicodedata.normalize("NFD", char) if not unicodedata.combining(c)).lower()
        out.append(base if len(base) == 1 else char)
    return "".join(out)


def _focus_clause(message: object) -> str:
    """Message sans les lieux de repère ou exclus.

    « photos de Saly près de Mbour » → « photos de Saly » ;
    « photos de Dakar et pas de Saly » → « photos de Dakar et ».
    """
    raw = str(message or "")
    flat = _plain_letters(raw)
    kept, cursor = [], 0
    for marker in _SECONDARY_MARKER.finditer(flat):
        if marker.start() < cursor:
            continue
        end = _CLAUSE_END.search(flat, marker.end())
        kept.append(raw[cursor:marker.start()])
        cursor = end.start() if end else len(raw)
    kept.append(raw[cursor:])
    return " ".join("".join(kept).split())


# Espaces réduits à un seul avant la recherche, puis espace littéral : plus d'ambiguïté entre « \s+ » et « .+ »
# sur une suite d'espaces (alerte CodeQL « polynomial-redos » #7).
_SHORT_NAME = re.compile(r"^.*?\b(?:de|du|des|d') (?:la |l')?(.+)$", re.IGNORECASE)


def _short_place_name(name: str) -> str:
    """« Île de Gorée » → « Gorée » ; « Parc national de la Langue de Barbarie » → « Langue de Barbarie »."""
    match = _SHORT_NAME.match(" ".join(str(name or "").split()))
    short = match.group(1).strip() if match else ""
    return short if len(short) >= 4 else ""


def knowledge_image_titles(
    message: object,
    knowledge: Mapping[str, object],
    *,
    normalize: Callable[[object], str],
    limit: int = 4,
) -> list[str]:
    text_value = normalize(message)
    titles: list[str] = []

    def add(title) -> bool:
        """Ajoute un titre ; True quand la liste est pleine."""
        if title and str(title) not in titles:
            titles.append(str(title))
        return len(titles) >= limit

    def position(candidate):
        return _term_position(text_value, candidate, normalize)

    region_names = {
        normalize(region.get("name", ""))
        for region in knowledge.get("regions", []) or []
        if isinstance(region, Mapping)
    }

    # Le lieu précis passe avant sa région (« désert de Lompoul » avant « Louga »).
    # Le nom court (« Gorée » pour « Île de Gorée ») sert aussi à reconnaître le
    # lieu, mais seules ses requêtes d'images sont proposées.
    place_hits = []
    for order, place in enumerate(knowledge.get("places", []) or []):
        if not isinstance(place, Mapping):
            continue
        name = str(place.get("name", ""))
        candidates = [name, *(place.get("image_queries", []) or [])]
        short = _short_place_name(name)
        if short and normalize(short) in region_names:
            # « Corniche de Dakar » ne doit pas capter toute demande sur Dakar.
            short = ""
        found = [p for p in (position(c) for c in candidates) if p is not None]
        if not found and short and position(short) is not None:
            found = [position(short)]
            candidates = [short, *(c for c in candidates if c)]
        if found:
            place_hits.append((min(found), order, candidates))
    # Dans l'ordre de la phrase, pas dans celui du fichier de données.
    for _position, _order, candidates in sorted(place_hits, key=lambda hit: hit[:2]):
        for candidate in candidates:
            if add(candidate):
                return titles

    # Une région n'apporte que ce qui est cité : « Pikine » ne devient ni « Dakar » ni
    # « Gorée » parce que la région Dakar les range ensemble. Un lieu de la région est
    # précisé par « Sénégal », comme les requêtes d'images de la base. Un thème écrit
    # tout en minuscules dans la base (« plages », « savane », « mangroves ») n'est pas
    # un lieu : il reste une recherche libre, sans article Wikipédia du monde entier.
    region_hits = []
    for order, region in enumerate(knowledge.get("regions", []) or []):
        if not isinstance(region, Mapping):
            continue
        for candidate in [
            region.get("name", ""),
            *(region.get("places", []) or []),
            *(region.get("highlights", []) or []),
            *(region.get("image_queries", []) or []),
        ]:
            if not candidate or str(candidate) == str(candidate).lower():
                continue
            where = position(candidate)
            if where is None:
                continue
            bare = normalize(candidate) in region_names or "senegal" in normalize(candidate)
            region_hits.append((where, order, str(candidate) if bare else f"{candidate} Sénégal"))
    for _position, _order, title in sorted(region_hits, key=lambda hit: hit[:2]):
        if add(title):
            return titles
    return titles


# « photos : Parle-moi de la lutte », « Explique le sabar avec des images » → « lutte », « sabar ».
_WITH_PHOTOS = re.compile(r"[ ,](?:avec|with|et|and) (?:des |les |une |some |a )?(?:photos?|images?|pictures?)[ ?!.]*$", re.I)
_QUESTION_TURN = re.compile(
    r"^(?:photos ?: ?)?(?:parle[- ]moi|raconte(?:[- ]moi)?|explique(?:[- ]moi)?|d[ée]cris(?:[- ]moi)?|c['’]est quoi|qu['’]est[- ]ce que? ?(?:c['’]est)?|"
    r"qui est|tell me about|what is|what are|who is|explain|describe)\b[ ]?(?:(?:du|des|de|le|la|les|un|une|the|a) |d['’]|l['’])*", re.I)


def _build_primary_query(
    message: object,
    specific_titles: Sequence[str],
    discovered_titles: Sequence[str],
    normalize: Callable[[object], str],
) -> str:
    """Build an image query from the actual request instead of a generic Dakar fallback."""
    specific = next((str(title).strip() for title in specific_titles if str(title).strip()), "")
    if specific:
        return specific

    discovered = next((str(title).strip() for title in discovered_titles if str(title).strip()), "")
    if discovered:
        return discovered

    raw = _QUESTION_TURN.sub("", _WITH_PHOTOS.sub("", " ".join(str(message or "").split())))
    normalized = normalize(raw)
    if not normalized:
        return "Sénégal"

    # Keep the user's visual intent while removing conversational filler.
    filler = (
        "montre moi", "montre-moi", "montre", "affiche", "affiche moi",
        "affiche-moi", "fais voir", "je veux voir", "donne moi", "donne-moi",
        "des photos de", "des photos du", "des photos d", "photo de", "photos de",
        "photo du", "photos du", "photo d", "photos d",
    )
    filler = filler + (
        "une photo de", "une image de", "une photo du", "une image du", "des images du",
        "des photos", "des images de", "des images", "les photos de", "les photos",
        "photos", "photo", "images", "image", "stp", "s'il te plait", "svp",
    )
    # Pour les sujets hors catalogue, conserver les mots utiles et les accents.
    query = re.sub(
        r"^(?:(?:please\s+)?(?:show|send|give)\s+me\s+)?(?:some\s+|a\s+|more\s+)?"
        r"(?:pictures?|photographs?|photos?|images?|pics)\s+of\s+"
        r"|^(?:won ma\s+)?(?:nataal(?:u|i)?)(?:\s+(?:yu|bu))?\s+"
        r"|^(?:peux[- ]tu\s+)?(?:m['’]envoyer|envoyez[- ]moi|envoie[- ]moi|je voudrais|je veux)\s+"
        r"(?=(?:des |les |une? )?(?:photos?|images?)\b)",
        "", raw, flags=re.I,
    ).strip(" ?!.")
    query = re.sub(
        r"^(?:(?:une|des|les)\s+)?(?:photos?|images?)\s+d['’](?=\w)", "", query, flags=re.I,
    )
    # « montre moi des photos de plage » : on retire toutes les formules,
    # pas seulement la première (sinon « des photos de plage » partait à Google).
    changed = True
    while changed:
        changed = False
        for prefix in sorted(filler, key=len, reverse=True):
            if normalize(query).startswith(normalize(prefix) + " "):
                query = query[len(prefix):].strip(" :,-")
                changed = True
                break
    if not normalize(query):
        query = "Sénégal"
    if "senegal" not in normalize(query):
        query = f"{query} Sénégal"
    return query[:180]


# Recherches d'images en parallèle : la plus lente fixe la durée, pas la somme.
_PHOTO_POOL = None
PHOTO_SEARCH_BUDGET_SECONDS = 9.0
PHOTO_TOTAL_BUDGET_SECONDS = 10.5


def _run_parallel(jobs, logger, budget=None):
    """{(source, titre): résultat} ; une source en erreur ou trop lente est ignorée."""
    global _PHOTO_POOL
    if not jobs:
        return {}
    # Même un article seul doit respecter le délai pour laisser une chance à Commons.
    from concurrent.futures import ThreadPoolExecutor, wait

    if _PHOTO_POOL is None:
        _PHOTO_POOL = ThreadPoolExecutor(max_workers=8, thread_name_prefix="photos")
    futures = {_PHOTO_POOL.submit(call): (kind, title) for kind, title, call in jobs}
    done, _pending = wait(futures, timeout=PHOTO_SEARCH_BUDGET_SECONDS if budget is None else budget)
    results = {}
    for future in done:
        kind, title = futures[future]
        try:
            results[(kind, title)] = future.result()
        except Exception:
            logger.exception("Erreur recherche photos %s pour %s", kind, title)
    return results


def _specific_place_titles(
    text: object,
    knowledge: Mapping[str, object],
    normalize: Callable[[object], str],
) -> list[str]:
    """Requêtes d'images des lieux de la base cités dans `text`, dans l'ordre de la phrase."""
    text_value = normalize(text)
    hits = []
    goree_in_base = False
    places = [place for place in knowledge.get("places", []) or [] if isinstance(place, Mapping)]
    for order, place in enumerate(places):
        name = normalize(str(place.get("name", "")))
        aliases = [name]
        if name.startswith("ile de "):
            aliases.append(name[7:])
            if name == "ile de goree":
                aliases.append("gore")
        if name.startswith("île de "):
            aliases.append(name[7:])
        # Autres noms du lieu (« Pink Lake », « Goree Island »).
        aliases.extend(normalize(str(alias)) for alias in (place.get("aliases") or []) if str(alias).strip())
        found = [p for p in (_term_position(text_value, alias, normalize) for alias in aliases) if p is not None]
        if found:
            image_queries = [str(query) for query in (place.get("image_queries") or []) if query]
            # A recognized place must remain specific even when its optional
            # image_queries metadata is empty. This also handles short aliases
            # such as "gore" for Île de Gorée without falling back to Dakar.
            hits.append((min(found), order, image_queries or [str(place.get("name", "")).strip()]))
            goree_in_base = goree_in_base or term_position(place.get("name", ""), "goree") is not None

    # Keep a few high-value Senegal place aliases resilient even when
    # structured knowledge is incomplete. These are search hints, not a
    # replacement for the knowledge base: when the base already gave Gorée,
    # nothing is added.
    goree = [p for p in (_term_position(text_value, alias, normalize) for alias in ("gore", "goree")) if p is not None]
    if goree and not goree_in_base:
        hits.append((min(goree), len(places), ["Île de Gorée"]))

    # Dans l'ordre de la phrase, pas dans celui du fichier de données.
    return [title for _position, _order, queries in sorted(hits, key=lambda hit: hit[:2]) for title in queries]


def _place_galleries(text: object, knowledge: Mapping[str, object]) -> tuple[list[tuple[str, list[dict]]], bool]:
    """Galeries préparées des lieux nommés dans `text`, dans l'ordre de la phrase, et vrai si chaque lieu nommé a la sienne."""
    hits, all_covered = [], True
    for order, place in enumerate(knowledge.get("places", []) or []):
        if not isinstance(place, Mapping):
            continue
        name = str(place.get("name", ""))
        full = [part.strip() for part in name.split("/")] + [str(alias) for alias in place.get("aliases") or []]
        # « Parc national des oiseaux du Djoudj » → « oiseaux du Djoudj » → « Djoudj » ; « Corniche de Dakar » n'est pas « Dakar ».
        short = _short_place_name(name)
        shorter = [s for s in (short, _short_place_name(short)) if s and not gallery(title=s)]
        photos = gallery(str(place.get("id") or ""))
        found = [p for p in (term_position(text, n) for n in (full + shorter if photos else full) if n) if p is not None]
        if found and photos:
            hits.append((min(found), order, name.split("/")[0].strip(), photos))
        elif found:
            all_covered = False
    return [(name, photos) for _position, _order, name, photos in sorted(hits, key=lambda hit: hit[:2])], all_covered


def fetch_topic_images(
    message: object,
    knowledge: Mapping[str, object],
    *,
    normalize: Callable[[object], str],
    should_fetch_images: Callable[[object], bool],
    topic_wikipedia_titles: Callable[[object, int], Sequence[str]],
    knowledge_image_titles: Callable[[object, int], Sequence[str]] | None = None,
    fetch_commons_images: Callable[..., list[dict]],
    fetch_article_images: Callable[..., list[dict]] | None = None,
    fetch_city_image: Callable[[str], dict | None],
    image_proxy_url: Callable[[object], str],
    logger,
    max_photos: int = 8,
    page: int = 0,
) -> list[dict] | None:
    """Photos du sujet demandé. `page` : 0 pour la première galerie, 1 pour le premier « Plus de photos »…

    Une page suivante cherche plus loin dans les mêmes sources et écarte les photos des pages précédentes (en cache) :
    rien de nouveau donne None, jamais la même galerie.
    """
    if not should_fetch_images(message) or not 0 <= page <= MAX_PHOTO_PAGE:
        return None
    shown: set[str] = set()
    for earlier in range(page):
        previous = fetch_topic_images(
            message, knowledge, normalize=normalize, should_fetch_images=should_fetch_images,
            topic_wikipedia_titles=topic_wikipedia_titles, knowledge_image_titles=knowledge_image_titles,
            fetch_commons_images=fetch_commons_images,
            fetch_article_images=fetch_article_images, fetch_city_image=fetch_city_image,
            image_proxy_url=image_proxy_url, logger=logger, max_photos=max_photos, page=earlier,
        )
        shown.update(str(photo.get("url") or "") for photo in previous or [])
    # Chaque page va chercher plus loin : 8 photos par source pour la première, 16 pour la deuxième…
    pool = max_photos * (page + 1)

    def resolve(text):
        """(lieux précis de la base, sinon régions/sujets Wikipédia) cités dans `text`."""
        specific = _specific_place_titles(text, knowledge, normalize)
        if specific:
            return specific, []
        discovered = (
            knowledge_image_titles(text, 4)
            if knowledge_image_titles
            else globals()["knowledge_image_titles"](text, knowledge, normalize=normalize, limit=4)
        )
        return [], list(discovered) + list(topic_wikipedia_titles(text, 4))

    # Les lieux de repère ou exclus (« près de Mbour », « pas de Saly ») ne sont pas
    # ceux dont on veut des photos. Sans autre lieu cité, on garde le message entier.
    focus = _focus_clause(message)
    specific_titles, discovered_titles = resolve(focus)
    if not specific_titles and not discovered_titles and focus != " ".join(str(message or "").split()):
        specific_titles, discovered_titles = resolve(message)
        focus = " ".join(str(message or "").split())

    primary_title = _build_primary_query(message, specific_titles, discovered_titles, normalize)
    titles = list(specific_titles or discovered_titles or [primary_title])

    # Mêmes choix que les fiches (services/place_photos.py) : photos vérifiées d'un lieu, ou aucune si rien n'est vérifié.
    place_ids: dict[str, str] = {}
    for place in (knowledge.get("places", []) or []) if specific_titles else []:
        if isinstance(place, Mapping):
            for name in [place.get("name", ""), *(place.get("image_queries") or [])]:
                place_ids.setdefault(normalize(name), str(place.get("id") or ""))

    # Une galerie générale de la ville peut masquer le sujet précis demandé.
    subjects = photo_subjects(focus)
    if subjects and (specific_titles or discovered_titles):
        precise = [" ".join([title, *(s for s in subjects if s not in photo_subjects(title))]) for title in titles]
        for title, full in zip(titles, precise):
            if normalize(title) in place_ids:
                place_ids.setdefault(normalize(full), place_ids[normalize(title)])
        titles = precise
        primary_title = titles[0]

    def place_id(title):
        return place_ids.get(normalize(title))

    def decided_images(title):
        """Photos déjà choisies. Un sujet précis (« les pirogues de… ») garde la recherche, sauf lieu sans photo vérifiée."""
        images = curated_images(place_id(title), with_gallery=False)
        return None if images and subjects and not images[0].get("illustration") else images

    photos: list[dict] = []
    seen_urls: set[str] = set(shown)

    # Cache by the actual visual request (query and places searched) so different
    # requests never reuse another place's gallery.
    cache_key = (
        normalize(primary_title),
        tuple(normalize(title) for title in titles[:4]),
        max_photos,
        page,
        id(fetch_article_images),
        id(fetch_commons_images),
        id(fetch_city_image),
    )
    cached = _cached_topic_images(cache_key)
    if cached is not None:
        return cached

    def add(candidates, query):
        for photo in without_excluded(place_id(query), candidates or []):
            src = (photo or {}).get("url", "")
            if not src or src in seen_urls or len(photos) >= max_photos:
                continue
            photo["search_query"] = query
            photo["display_url"] = image_proxy_url(src)
            seen_urls.add(src)
            photos.append(photo)

    def finish():
        if photos:
            _store_topic_images(cache_key, photos)
            return [dict(photo) for photo in photos]
        return None

    # Galeries Flickr préparées (data/galeries.json) : celles des lieux nommés, sinon du sujet entier de la demande
    # (« Dakar », « pirogues », « Sénégal »). « La plage de Popenguine » n'en garde que les photos de plage.
    prepared, covered = _place_galleries(focus, knowledge)
    if not prepared and not specific_titles:
        bare = " ".join(w for w in primary_title.split() if not photo_subjects(w) and normalize(w) not in {"la", "le", "les", "the"})
        region = gallery(title=bare) if normalize(bare) not in ("", "senegal") else []
        prepared = [(primary_title, region or gallery(title=subjects[0] if subjects and not region and normalize(bare) in ("", "senegal") else primary_title))]
    chosen = [(name, [p for p in found if set(subjects) <= set(p.get("sujets") or [])]) for name, found in prepared]
    # « Saly et Mbour » : une photo de chaque lieu à tour de rôle.
    for rank in range(max((len(found) for _name, found in chosen), default=0)):
        for name, found in chosen:
            add(found[rank:rank + 1], name)
    # Une galerie courte passe devant la recherche ; une galerie complète la remplace, tant qu'elle a encore des photos.
    if photos and covered and all(len(found) >= COMPLETE for _name, found in chosen):
        return finish()

    decided = {title: decided_images(title) for title in titles}
    for title in titles:
        add(decided[title], title)
    titles = [title for title in titles if decided[title] is None]
    if not titles:
        return finish()

    # Étape 1, en parallèle pour les photos des articles Wikipédia des
    # lieux reconnus (choisies par des rédacteurs ; jamais pour une requête
    # libre comme « plage », dont l'article montrerait le monde entier).
    # Budget total (étapes 1 et 2) sous le délai d'attente du chat (12 s) : des
    # photos trouvées trop tard seraient perdues pour la réponse.
    deadline = time.monotonic() + PHOTO_TOTAL_BUDGET_SECONDS
    article_titles = [str(t or "").strip() for t in titles[:2]] if specific_titles or discovered_titles else []
    article_titles = [t for t in dict.fromkeys(article_titles) if t] if fetch_article_images and not subjects else []
    jobs = []
    for title in article_titles:
        jobs.append(("article", title, lambda title=title: fetch_article_images(title, limit=pool)))
    # Même délai que la recherche existante. Aucune page supplémentaire facturée.
    if (page == 0 and not subjects and (specific_titles or discovered_titles) and decided.get(primary_title) is None
            and serper_images.enabled()):
        jobs.append(("serper", primary_title, lambda: serper_images.search(primary_title)))
    results = _run_parallel(jobs, logger)
    add(results.get(("serper", primary_title)), primary_title)
    for title in article_titles:
        add(results.get(("article", title)), title)
    if len(photos) >= 4:
        return finish()

    # Étape 2 (seulement s'il manque des photos) : recherche Commons, en
    # parallèle sur les premiers titres.
    commons_titles = [t for t in dict.fromkeys(str(t or "").strip() for t in titles) if t][:4]
    remaining = deadline - time.monotonic()
    if remaining < 1:
        return finish()
    jobs = [("commons", t, lambda t=t: fetch_commons_images(t, limit=4 * (page + 1))) for t in commons_titles]
    results = _run_parallel(jobs, logger, budget=min(PHOTO_SEARCH_BUDGET_SECONDS, remaining))
    for title in commons_titles:
        add(results.get(("commons", title)), title)
    for title in commons_titles:
        if subjects or photos or time.monotonic() >= deadline:
            break
        try:
            fallback = fetch_city_image(title)
        except Exception:
            logger.exception("Erreur fallback photo pour %s", title)
            fallback = None
        add([fallback] if fallback else [], title)
    return finish()
