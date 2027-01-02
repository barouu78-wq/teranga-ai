"""Indexable place pages (/lieux/<id>) built from the Senegal knowledge base."""

from __future__ import annotations

import json
from html import escape
from urllib.parse import quote

from services.seo import PLACE_CANONICAL_PATHS, REGION_SEO_NAMES, place_href, region_slug
from services.site_layout import HEAD_ASSETS, asset_url, body_tag, site_footer, site_header

TYPE_LABELS = {
    "heritage": "Patrimoine",
    "natural_site": "Site naturel",
    "cultural_site": "Site culturel",
    "religious_site": "Lieu religieux",
    "locality": "Localité",
    "beach": "Plage",
    "coastal_site": "Littoral",
    "island": "Île",
    "monument": "Monument",
    "museum": "Musée",
}

def place_index(places) -> dict[str, dict]:
    return {str(place.get("id")): place for place in places or [] if place.get("id")}


def place_url(site_url: str, place: dict) -> str:
    return f"{site_url.rstrip('/')}/lieux/{quote(str(place.get('id', '')))}"


def place_canonical_url(site_url: str, place: dict) -> str:
    """Adresse canonique d'une fiche : la page guide qui la remplace (PLACE_CANONICAL_PATHS), sinon la fiche."""
    path = PLACE_CANONICAL_PATHS.get(str(place.get("id", "")))
    return f"{site_url.rstrip('/')}{path}" if path else place_url(site_url, place)


def _coords(place):
    try:
        lat = float(place.get("latitude"))
        lon = float(place.get("longitude"))
    except (TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


def _head(title, description, url, site_url, ld):
    ld_json = json.dumps(ld, ensure_ascii=True).replace("<", "\\u003c")
    return (
        '<!doctype html><html lang="fr"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<meta name="robots" content="index,follow"><meta name="description" content="{escape(description)}">'
        f'<link rel="canonical" href="{escape(url)}"><meta property="og:site_name" content="Teranga AI">'
        f'<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(description)}">'
        f'<meta property="og:type" content="article"><meta property="og:url" content="{escape(url)}">'
        f'<meta property="og:image" content="{escape(site_url)}/og.png"><meta name="twitter:card" content="summary_large_image">'
        f'<title>{escape(title)}</title><script type="application/ld+json">{ld_json}</script>'
        f"{HEAD_ASSETS}</head>"
    )


def place_title(name: str, region: str, limit: int = 65) -> str:
    """Titre le plus complet qui tient dans les résultats Google (~65 caractères).

    « Sénégal » d'abord : Search Console (30 jours au 23 novembre 2026) montre des recherches comme « reserve bandia
    senegal » ou « kaffrine senegal ». La région reste dans la description de la page.
    """
    pays = "" if "sénégal" in name.casefold() else ", Sénégal"
    for candidate in (
        f"{name}{pays} : que voir, accès, carte | Teranga AI",
        f"{name}{pays} : que voir, carte | Teranga AI",
        f"{name}{pays} | Teranga AI",
        f"{name} | Teranga AI",
    ):
        if len(candidate) <= limit:
            return candidate
    return name


def place_description(place: dict, limit: int = 160) -> str:
    """Résumé du lieu complété par sa région et sa première phrase d'histoire, ~70 à 160 caractères."""
    import re as _re

    summary = str(place.get("summary", "")).strip()
    region = str(place.get("region", "")).strip()
    text = (summary + (f" Région {region}." if region else "")).strip()
    if len(text) < 110 and place.get("history"):
        first = _re.split(r"(?<=[.!?])\s", str(place["history"]).strip(), maxsplit=1)[0]
        if first and first not in text:
            text = f"{text} {first}"
    if len(text) > limit:
        text = text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
    return text


def _km(a: dict, b: dict) -> float:
    """Distance à vol d'oiseau entre deux lieux de la base (latitude et longitude), en kilomètres."""
    import math

    la1, lo1, la2, lo2 = map(math.radians, (a["latitude"], a["longitude"], b["latitude"], b["longitude"]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


# Centre de Dakar (14° 41′ 34″ N, 17° 26′ 48″ O, coordonnées de l'article Wikipédia « Dakar »).
_DAKAR = {"latitude": 14.6928, "longitude": -17.4467}


def _round_km(km: float) -> int:
    """Arrondi lisible : au kilomètre sous 20 km, aux 5 km au-delà."""
    return max(1, round(km)) if km < 20 else int(5 * round(km / 5))


def nearby_places(place: dict, places, limit: int = 6) -> list[dict]:
    """Les lieux les plus proches à vol d'oiseau, toutes régions confondues (Saly et Mbour mènent à Bandia).

    Sans coordonnées, on garde l'ancien choix : les premiers lieux de la même région.
    """
    def has_coords(p):
        return isinstance(p.get("latitude"), (int, float)) and isinstance(p.get("longitude"), (int, float))

    others = [o for o in places or [] if o is not place and o.get("id")]
    if not has_coords(place):
        return [o for o in others if o.get("region") == place.get("region")][:limit]
    return sorted((o for o in others if has_coords(o)), key=lambda o: _km(place, o))[:limit]


def place_faq(place: dict, nearby=()) -> list[tuple[str, str]]:
    """Questions fréquentes construites uniquement à partir des données du lieu."""
    name = str(place.get("name", "")).split("/")[0].strip()
    region = str(place.get("region", "")).strip()
    locality = str(place.get("locality", "") or "").strip()
    if not name:
        return []
    faq = []
    if region:
        # « Mbacké se trouve à Mbacké » : la localité n'est citée que si elle dit quelque chose de plus.
        where = f"à {locality}, " if locality and locality not in (region, name) else ""
        answer = f"{name} se trouve {where}dans la région de {region}, au Sénégal"
        if _coords(place):
            dakar = _km(place, _DAKAR)
            if dakar >= 30:
                answer += f", à environ {_round_km(dakar)} km de Dakar à vol d'oiseau"
            closest = next((o for o in nearby if o.get("name") and _coords(o)), None)
            if closest:
                other = str(closest["name"]).split("/")[0].strip()
                answer += f". Le lieu le plus proche sur Teranga AI est {other}, à environ {_round_km(_km(place, closest))} km"
        faq.append((f"Où se trouve {name} ?", answer + "."))
    if place.get("access"):
        faq.append((f"Comment aller à {name} ?", str(place["access"])))
    what = [item.strip() for item in str(place.get("what_to_see", "")).split(";") if item.strip()]
    if what:
        faq.append((f"Que voir à {name} ?", "Sur place : " + ", ".join(what) + "."))
    others = [str(o.get("name", "")) for o in nearby if o.get("name")][:4]
    if others:
        faq.append((f"Que visiter près de {name} ?", "À proximité : " + ", ".join(others) + "."))
    return faq


def render_place_page(place: dict, places, site_url: str, nonce: str = "", extra_html: str = "") -> str:
    site_url = site_url.rstrip("/")
    name = str(place.get("name", ""))
    region = str(place.get("region", ""))
    locality = str(place.get("locality", "") or region)
    summary = str(place.get("summary", ""))
    history = str(place.get("history", ""))
    type_label = TYPE_LABELS.get(str(place.get("type", "")), "Lieu")
    # Canonique : la page guide qui remplace la fiche le cas échéant (Gorée → /visiter-goree).
    url = place_canonical_url(site_url, place)
    title = place_title(name, region)
    description = place_description(place)
    coords = _coords(place)
    what_to_see = [item.strip() for item in str(place.get("what_to_see", "")).split(";") if item.strip()]

    attraction = {
        "@type": "TouristAttraction",
        "name": name,
        "description": summary,
        "url": url,
        "address": {"@type": "PostalAddress", "addressLocality": locality, "addressRegion": region, "addressCountry": "SN"},
    }
    if coords:
        attraction["geo"] = {"@type": "GeoCoordinates", "latitude": coords[0], "longitude": coords[1]}
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            attraction,
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Accueil", "item": site_url + "/"},
                {"@type": "ListItem", "position": 2, "name": "Lieux du Sénégal", "item": site_url + "/lieux"},
                {"@type": "ListItem", "position": 3, "name": name, "item": url},
            ]},
        ],
    }

    nearby = nearby_places(place, places)
    faq = place_faq(place, nearby)
    if faq:
        ld["@graph"].append({
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq
            ],
        })

    sections = []
    guide_path = PLACE_CANONICAL_PATHS.get(str(place.get("id", "")))
    if guide_path:
        # La page guide est l'adresse de référence : on y mène aussi le visiteur.
        sections.append(
            f'<section><h2>Préparer la visite</h2><p>Billet, prix à prévoir et conseils : <a href="{guide_path}">'
            f"le guide complet pour visiter {escape(name)}</a>.</p></section>"
        )
    if history:
        sections.append(f"<section><h2>Histoire et contexte</h2><p>{escape(history)}</p></section>")
    if what_to_see:
        items = "".join(f"<li>{escape(item)}</li>" for item in what_to_see)
        sections.append(f"<section><h2>Que voir</h2><ul>{items}</ul></section>")
    if place.get("access") or coords:
        access = f"<p>{escape(str(place['access']))}</p>" if place.get("access") else ""
        directions = ""
        if coords:
            directions = (
                '<div class="actions"><a class="cta" href="https://www.google.com/maps/dir/?api=1&amp;destination='
                f'{coords[0]:.5f},{coords[1]:.5f}" target="_blank" rel="noopener noreferrer">🧭 Itinéraire</a></div>'
            )
        sections.append(
            f"<section><h2>Comment y aller</h2>{access}{directions}"
            '<p class="muted">Taxi sans compteur : fixez le prix avant de monter, en demandant le tarif habituel '
            "à votre hôtel ou à votre hôte.</p></section>"
        )
    # Réservation (liens affiliés) et adresses partenaires, déjà échappées.
    if extra_html:
        sections.append(extra_html)
    sections.append(
        '<section><h2>Photos</h2><div class="gallery" id="gallery" '
        f'data-query="{escape(str((place.get("image_queries") or [name])[0]))}" data-title="{escape(name)}"></div>'
        '<div class="credit" id="gallery-credit"></div></section>'
    )
    if coords:
        lat, lon = coords
        delta = 0.08
        bbox = f"{lon - delta:.4f},{lat - delta:.4f},{lon + delta:.4f},{lat + delta:.4f}"
        sections.append(
            "<section><h2>Carte</h2>"
            f'<iframe title="Carte de {escape(name)}" loading="lazy" referrerpolicy="no-referrer" '
            f'src="https://www.openstreetmap.org/export/embed.html?bbox={bbox}&amp;layer=mapnik&amp;marker={lat:.4f},{lon:.4f}"></iframe>'
            f'<p class="muted"><a href="https://www.openstreetmap.org/?mlat={lat:.4f}&amp;mlon={lon:.4f}#map=12/{lat:.4f}/{lon:.4f}" '
            'target="_blank" rel="noopener noreferrer">Ouvrir dans OpenStreetMap</a> · '
            f'<a href="https://www.google.com/maps/search/?api=1&amp;query={lat:.5f},{lon:.5f}" target="_blank" rel="noopener noreferrer">Google Maps</a></p>'
            "</section>"
        )
    sections.append(
        "<section><h2>Infos pratiques</h2><p>Horaires, tarifs, accès et conditions de visite peuvent changer. "
        "Demandez à Teranga AI une information à jour pour votre date de visite et vérifiez-la auprès des sources officielles.</p></section>"
    )
    if faq:
        items = "".join(f"<h3>{escape(q)}</h3><p>{escape(a)}</p>" for q, a in faq)
        sections.append(f'<section class="faq"><h2>Questions fréquentes</h2>{items}</section>')
    if nearby:
        links = "".join(
            f'<a class="card" href="{place_href(o["id"])}"><strong>{escape(str(o.get("name", "")))}</strong>'
            f'<br><small>{escape(str(o.get("summary", ""))[:110])}</small></a>'
            for o in nearby
        )
        sections.append(f'<section><h2>À voir aussi à proximité</h2><div class="grid">{links}</div></section>')
    if region in REGION_SEO_NAMES:
        sections.append(
            f'<p class="related"><a href="/regions/{escape(region_slug(region))}">Guide de la région {escape(region)} →</a></p>'
        )

    ask = quote(f"Parle-moi de {name}")
    plan = quote(name)
    # Design v2 : l'action principale (itinéraire si on connaît le point GPS) en premier,
    # puis l'assistant et le planificateur, en grands boutons faciles à toucher.
    primary = (
        '<a class="cta primary" href="https://www.google.com/maps/dir/?api=1&amp;destination='
        f'{coords[0]:.5f},{coords[1]:.5f}" target="_blank" rel="noopener noreferrer">Itinéraire</a>'
        if coords else f'<a class="cta primary" href="/?q={ask}">Demander à Teranga AI</a>'
    )
    actions = (
        '<div class="actions place-actions">'
        + primary
        + (f'<a class="cta" href="/?q={ask}">Demander à Teranga AI</a>' if coords else "")
        + f'<a class="cta" href="/trip-planner?context_place={plan}">Planifier un voyage</a>'
        "</div>"
    )
    facts = [("Type", type_label), ("Région", region)]
    if locality and locality != region:
        facts.append(("Localité", locality))
    elif what_to_see:
        facts.append(("À voir", f"{len(what_to_see)} site" + ("s" if len(what_to_see) > 1 else "")))
    facts_html = '<div class="place-facts">' + "".join(
        f'<div><span>{escape(label)}</span><strong>{escape(value)}</strong></div>' for label, value in facts if value
    ) + "</div>"
    nonce_attr = f' nonce="{escape(nonce)}"' if nonce else ""
    script = (
        f"<script{nonce_attr}>(async()=>{{const box=document.getElementById('gallery');if(!box)return;"
        "try{const d=await fetch('/explorer-image?query='+encodeURIComponent(box.dataset.query)+'&title='+encodeURIComponent(box.dataset.title||''),(window.AbortSignal&&AbortSignal.timeout)?{signal:AbortSignal.timeout(15000)}:{}).then(r=>r.json());"
        "const list=(d.images||[]).slice(0,4);if(!list.length){box.closest('section').remove();return}"
        # Relais d'images refusé (429 après la page Explorer, vu le 15 novembre 2026) : photo chargée directement chez
        # Wikimedia, comme sur l'Explorer et l'accueil ; si ça échoue aussi, elle disparaît au lieu de rester cassée.
        "const pose=(img,x,echec)=>{img.decoding='async';img.onerror=()=>{if(!img.dataset.direct&&x.url){img.dataset.direct='1';img.src=x.url}"
        "else{img.remove();echec()}};img.src=x.display_url||('/image-proxy?url='+encodeURIComponent(x.url))};"
        "const hero=document.getElementById('placeHero');if(hero&&!list[0].illustration){const h=document.createElement('img');h.alt=list[0].alt||box.dataset.title||'';"
        "pose(h,list[0],()=>{hero.hidden=true});hero.appendChild(h);hero.hidden=false}"
        "list.forEach(x=>{const img=document.createElement('img');img.loading='lazy';img.alt=x.alt||'';"
        "pose(img,x,()=>{if(!box.querySelector('img'))box.closest('section').remove()});box.appendChild(img)});"
        # Auteur et licence de chaque photo (exigés par les licences CC BY et CC BY-SA), avec sa fiche d'origine.
        "const credit=document.getElementById('gallery-credit');list.forEach((x,i)=>{"
        "const nom=[...new Set([x.credit||'Wikimedia Commons',x.artist,x.license].filter(Boolean))].join(' · ');"
        "const page=/^https:\\/\\/(commons\\.wikimedia\\.org\\/wiki\\/File:|www\\.flickr\\.com\\/photos\\/)/.test(x.page_url||'');"
        "const ligne=document.createElement(page?'a':'span');ligne.textContent=x.illustration?nom:'Photo '+(i+1)+' : '+nom;"
        "if(page){ligne.href=x.page_url;ligne.target='_blank';ligne.rel='noopener noreferrer'}credit.appendChild(ligne)})}"
        "catch(_){box.closest('section').remove()}})();</script>"
    )
    return (
        _head(title, description, url, site_url, ld)
        + body_tag(region) + site_header("/lieux")
        + '<main><p class="related"><a href="/lieux">← Tous les lieux du Sénégal</a></p><article>'
        + '<figure class="place-hero" id="placeHero" hidden></figure>'
        + f'<div class="kicker">{escape(type_label)} · {escape(region)}</div>'
        + f"<h1>{escape(name)}</h1><p class=\"muted\">{escape(summary)}</p>"
        + facts_html
        + actions
        + "".join(sections)
        + "</article></main>"
        + site_footer()
        + script
        + "</body></html>"
    )


def render_places_index(places, site_url: str) -> str:
    site_url = site_url.rstrip("/")
    url = f"{site_url}/lieux"
    title = "Lieux à visiter au Sénégal : patrimoine, nature | Teranga AI"
    description = "Fiches des lieux du Sénégal : Gorée, Saint-Louis, Djoudj, Sine-Saloum, Casamance, pays Bassari et plus, avec histoire, carte et photos."
    by_region: dict[str, list] = {}
    for place in places or []:
        if place.get("id"):
            by_region.setdefault(str(place.get("region") or "Autres"), []).append(place)
    blocks = []
    for region in sorted(by_region):
        cards = "".join(
            f'<a class="card" href="/lieux/{quote(str(p["id"]))}" data-type="{escape(str(p.get("type", "")))}" '
            f'data-text="{escape(_search_text(p))}"><strong>{escape(str(p.get("name", "")))}</strong>'
            f'<br><small>{escape(TYPE_LABELS.get(str(p.get("type", "")), "Lieu"))} · {escape(str(p.get("summary", ""))[:100])}</small></a>'
            for p in by_region[region]
        )
        blocks.append(f'<section data-region-block><h2>{escape(region)}</h2><div class="grid">{cards}</div></section>')
    types = sorted({str(p.get("type", "")) for p in places or [] if p.get("id") and p.get("type") in TYPE_LABELS},
                   key=lambda t: TYPE_LABELS[t])
    options = "".join(f'<option value="{escape(t)}">{escape(TYPE_LABELS[t])}</option>' for t in types)
    # Recherche instantanée : sans JavaScript, la page reste une liste complète.
    search = (
        '<form class="place-search" role="search">'
        '<label>Rechercher un lieu <input type="search" id="place-q" placeholder="Gorée, plage, Casamance…" autocomplete="off"></label>'
        f'<label>Type <select id="place-type"><option value="">Tous</option>{options}</select></label>'
        '<p class="muted" id="place-count" aria-live="polite"></p></form>'
    )
    # Script statique (et non inline) : la page reste en cache public sans nonce CSP.
    script = f'<script src="{asset_url("places-search.js")}" defer></script>'
    ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Lieux du Sénégal",
        "itemListElement": [
            {"@type": "ListItem", "position": index + 1, "url": place_url(site_url, place), "name": place.get("name", "")}
            for index, place in enumerate(p for p in places or [] if p.get("id"))
        ],
    }
    return (
        _head(title, description, url, site_url, ld)
        + "<body>" + site_header("/lieux")
        + '<main class="wide"><article><div class="kicker">Guide</div>'
        + "<h1>Lieux du Sénégal</h1>"
        + f'<p class="muted">{escape(description)}</p>'
        + search
        + "".join(blocks)
        + "</article></main>"
        + site_footer()
        + script
        + "</body></html>"
    )


def _search_text(place) -> str:
    """Texte de recherche sans accents : nom, région, localité, type et résumé."""
    import unicodedata

    raw = " ".join(str(place.get(k, "")) for k in ("name", "region", "locality", "summary", "what_to_see"))
    raw += " " + TYPE_LABELS.get(str(place.get("type", "")), "")
    return "".join(c for c in unicodedata.normalize("NFD", raw.lower()) if unicodedata.category(c) != "Mn")


def _norm(text: object) -> str:
    import unicodedata

    raw = unicodedata.normalize("NFD", str(text or "").lower())
    return " ".join("".join(c if c.isalnum() else " " for c in raw if unicodedata.category(c) != "Mn").split())


def _mentions(text: str, term: str) -> bool:
    return bool(term) and f" {term} " in f" {text} "


def mentioned_places(text: object, places, limit: int = 2) -> list[dict]:
    """Fiches /lieux citées dans une question (« Parle-moi de Gorée » → Île de Gorée).

    Le nom complet prime ; à défaut, le nom court (« Gorée »), sauf s'il désigne
    une région ou un autre lieu (« Sédhiou » renvoie à la ville, pas au fort).
    """
    from services.image_topics import _focus_clause, _short_place_name

    value = _norm(text)
    if not value:
        return []
    usable = [p for p in places or [] if p.get("id") and p.get("name")]
    full_names = {_norm(p["name"]) for p in usable}
    regions = {_norm(p.get("region", "")) for p in usable}
    def own_names(place):
        # « Lac Rose / Lac Retba » : chaque partie compte.
        return [_norm(part) for part in str(place["name"]).split("/") if part.strip()]

    def names(place):
        return own_names(place) + [_norm(n) for n in place.get("aliases") or [] if str(n).strip()]

    found = [p for p in usable if any(_mentions(value, n) for n in names(p))]
    if not found:
        for place in usable:
            short = _norm(_short_place_name(str(place["name"])))
            if short and short not in regions and short not in full_names and _mentions(value, short):
                found.append(place)
    # Classement, dans la partie principale de la question (sans les lieux exclus ou de repère : « sauf Wanar »,
    # « près de Mbour », services/image_topics.py) : un lieu cité par son nom passe avant un lieu trouvé par un alias
    # (« les mégalithes de Wanar » est Wanar, pas Sine Ngayène, alias « Mégalithes »), puis un lieu qui y est cité
    # d'une autre façon (« les mégalithes sauf Wanar » est Sine Ngayène), puis le nom le plus long (le plus précis).
    focus = _norm(_focus_clause(text))

    def rank(place):
        named = any(_mentions(focus, n) for n in own_names(place))
        return named, named or any(_mentions(focus, n) for n in names(place)), len(str(place["name"]))

    found.sort(key=rank, reverse=True)
    result, seen = [], set()
    for place in found:
        if place["id"] not in seen:
            seen.add(place["id"])
            result.append({"id": str(place["id"]), "name": str(place["name"])})
        if len(result) >= limit:
            break
    return result
