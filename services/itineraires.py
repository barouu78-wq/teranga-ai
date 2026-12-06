"""Itinéraires types (guide touristique, 3 décembre 2026).

Chaque étape est une fiche de `data/senegal_knowledge.json` qui a un accès sourcé : la page reprend son résumé et
son texte « Comment y aller » tels quels, avec un lien vers la fiche (où sont les sources). Le découpage en jours est
une proposition de Teranga AI, pas un fait : aucune durée de trajet, aucun prix ni horaire n'est ajouté ici.
"""
import base64
import json
from html import escape

from flask import Response

from services.seo import place_href
from services.site_layout import HEAD_ASSETS, body_tag, site_footer, site_header

INTRO_COMMUNE = (
    "Un programme pour commencer, construit avec les fiches de Teranga AI : chaque étape dit comment y aller, avec "
    "ses sources sur la fiche. Les durées de trajet ne sont indiquées que lorsqu'une source les donne ; horaires, "
    "tarifs et état des routes sont à vérifier. Le planificateur adapte le programme à vos dates."
)

ITINERAIRES = {
    "dakar-3-jours": {
        "titre": "Dakar en 3 jours",
        "description": "Dakar en 3 jours : Plateau et Médina, Gorée et la Corniche, les Mamelles et les Almadies. "
                       "Comment aller à chaque étape, avec les sources.",
        "jours": [
            ("Le Plateau et la Médina", ["musee-civilisations", "marche-kermel", "grande-mosquee-dakar"]),
            ("Gorée et la Corniche", ["goree", "dakar-corniche", "soumbedioune"]),
            ("Les Mamelles et les Almadies", ["phare-des-mamelles", "mosquee-divinite", "pointe-des-almadies"]),
        ],
    },
    "petite-cote-sine-saloum-5-jours": {
        "titre": "La Petite-Côte et le Sine-Saloum en 5 jours",
        "description": "Bandia, la Somone, Fadiouth, Palmarin, le delta du Saloum et les cercles de Sine Ngayène en "
                       "5 jours. Comment aller à chaque étape, avec les sources.",
        "jours": [
            ("La réserve de Bandia et la Somone", ["reserve-de-bandia", "somone"]),
            ("Joal-Fadiouth", ["fadiouth"]),
            ("Palmarin", ["palmarin"]),
            ("Le delta du Saloum", ["toubacouta", "reserve-de-fathala"]),
            ("Les cercles de Sine Ngayène", ["sine-ngayene"]),
        ],
    },
    "saint-louis-et-le-nord-4-jours": {
        "titre": "Saint-Louis et le Nord en 4 jours",
        "description": "Le lac Rose, le désert de Lompoul, l'île de Saint-Louis, le Djoudj et la Langue de Barbarie "
                       "en 4 jours. Comment aller à chaque étape, avec les sources.",
        "jours": [
            ("Le lac Rose et le désert de Lompoul", ["lac-rose", "desert-de-lompoul"]),
            ("L'île de Saint-Louis", ["saint-louis"]),
            ("Le parc du Djoudj", ["djoudj"]),
            ("La Langue de Barbarie et Gandiol", ["langue-de-barbarie", "gandiol"]),
        ],
    },
    "casamance-5-jours": {
        "titre": "La Casamance en 5 jours",
        "description": "Ziguinchor, Enampore, Oussouye et Mlomp, Elinkine et Carabane, Cap Skirring et Diembéring "
                       "en 5 jours. Comment aller à chaque étape, avec les sources.",
        "jours": [
            ("Ziguinchor", ["ziguinchor"]),
            ("Enampore", ["enampore"]),
            ("Oussouye et Mlomp", ["oussouye", "mlomp"]),
            ("Elinkine et Carabane", ["elinkine", "carabane"]),
            ("Cap Skirring et Diembéring", ["cap-skirring", "diembering"]),
        ],
    },
    "senegal-oriental-4-jours": {
        "titre": "Le Sénégal oriental en 4 jours",
        "description": "Tambacounda, le parc du Niokolo-Koba, Kédougou, Bandafassi et Dindéfelo en 4 jours. "
                       "Comment aller à chaque étape, avec les sources.",
        "jours": [
            ("Tambacounda", ["tambacounda"]),
            ("Le parc du Niokolo-Koba", ["niokolo-koba"]),
            ("Kédougou et Bandafassi", ["kedougou", "bandafassi"]),
            ("Dindéfelo", ["dindefello"]),
        ],
    },
}


def lien_planificateur(regions) -> str:
    """Charge utile « #trip= » du planificateur : JSON en base64 URL, sans « = » final (même format que encodeTrip)."""
    brut = json.dumps({"regions": list(regions)}, ensure_ascii=False).encode("utf-8")
    return base64.urlsafe_b64encode(brut).decode("ascii").rstrip("=")


def _titre_page(titre: str, limite: int = 65) -> str:
    """Le titre le plus complet qui tient dans les résultats Google (~65 caractères, comme les fiches de lieux)."""
    for candidat in (f"{titre} : itinéraire jour par jour | Teranga AI", f"{titre} : itinéraire | Teranga AI",
                     f"{titre} | Teranga AI"):
        if len(candidat) <= limite:
            return candidat
    return titre


def _page(site_url, title, description, url, ld, region_name, body_html, actif="/voyage-senegal"):
    ld_json = json.dumps(ld, ensure_ascii=True).replace("<", "\\u003c")
    t, d = escape(title), escape(description)
    html = f'''<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="index,follow"><meta name="description" content="{d}">
<link rel="canonical" href="{url}"><meta property="og:site_name" content="Teranga AI"><meta property="og:title" content="{t}">
<meta property="og:description" content="{d}"><meta property="og:type" content="article"><meta property="og:url" content="{url}">
<meta property="og:image" content="{site_url}/og.png"><meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{d}"><meta name="twitter:image" content="{site_url}/og.png">
<title>{t}</title><script type="application/ld+json">{ld_json}</script>
{HEAD_ASSETS}
</head>{body_tag(region_name)}{site_header(actif)}<main><p class="related"><a href="/itineraires-senegal">← Tous les itinéraires</a></p><article><small>TERANGA AI · ITINÉRAIRES</small>
{body_html}
</article></main>{site_footer()}</body></html>'''
    return Response(html, mimetype="text/html", headers={"Cache-Control": "public, max-age=3600"})


def render_itineraire(slug: str, site_url: str, places):
    it = ITINERAIRES.get(slug)
    if not it:
        return None
    site_url = site_url.rstrip("/")
    lieux = {p.get("id"): p for p in places or [] if isinstance(p, dict)}
    url = f"{site_url}/itineraires/{slug}"
    title = _titre_page(it["titre"])
    etapes, ld_items, jours_html = [], [], []
    for numero, (theme, ids) in enumerate(it["jours"], start=1):
        blocs = []
        for ident in ids:
            p = lieux.get(ident)
            if not p:
                continue
            etapes.append(p)
            ld_items.append({"@type": "ListItem", "position": len(ld_items) + 1,
                             "item": {"@type": "TouristAttraction", "name": p.get("name", ""),
                                      "url": site_url + place_href(ident)}})
            acces = str(p.get("access", "")).strip()
            blocs.append(
                f'<h3><a href="{place_href(ident)}">{escape(str(p.get("name", "")))}</a></h3>'
                f'<p>{escape(str(p.get("summary", "")))}</p>'
                + (f'<p><strong>Comment y aller :</strong> {escape(acces)}</p>' if acces else "")
            )
        jours_html.append(f'<section><h2>Jour {numero} · {escape(theme)}</h2>{"".join(blocs)}</section>')
    # Le planificateur relit un voyage partagé dans « #trip=… » (static/trip-planner.js, applySharedTrip) : les
    # régions du circuit y arrivent cochées (relecture Codex de #736 : « ?region= » n'était lu par personne).
    regions = list(dict.fromkeys(str(p["region"]) for p in etapes if p.get("region")))
    planif = "/trip-planner#trip=" + lien_planificateur(regions) if regions else "/trip-planner"
    autres = "".join(
        f'<a href="/itineraires/{s}">{escape(i["titre"])}</a>' for s, i in ITINERAIRES.items() if s != slug
    )
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": title, "description": it["description"], "url": url, "inLanguage": "fr"},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": site_url + "/"},
            {"@type": "ListItem", "position": 2, "name": "Itinéraires au Sénégal", "item": site_url + "/itineraires-senegal"},
            {"@type": "ListItem", "position": 3, "name": it["titre"], "item": url},
        ]},
        {"@type": "TouristTrip", "name": it["titre"], "description": it["description"], "url": url,
         "itinerary": {"@type": "ItemList", "itemListElement": ld_items}},
    ]}
    body = (
        f'<h1>{escape(it["titre"])}</h1><p class="muted">{escape(INTRO_COMMUNE)}</p>'
        + "".join(jours_html)
        + f'<div class="actions"><a class="cta" href="{planif}">Adapter avec le planificateur</a>'
          f'<a class="cta" href="/lieux">Toutes les fiches</a></div>'
        + f'<section><h2>Autres itinéraires</h2><div class="related">{autres}</div></section>'
    )
    region_name = etapes[0].get("region", "") if etapes else ""
    return _page(site_url, title, it["description"], url, ld, region_name, body)


def render_itineraires_index(site_url: str):
    site_url = site_url.rstrip("/")
    url = f"{site_url}/itineraires-senegal"
    title = f"Itinéraires au Sénégal : {len(ITINERAIRES)} circuits jour par jour | Teranga AI"
    description = ("Itinéraires au Sénégal jour par jour : Dakar, Petite-Côte et Sine-Saloum, Saint-Louis, Casamance, "
                   "Sénégal oriental. Comment aller à chaque étape, avec les sources.")
    cartes = "".join(
        f'<a class="card" href="/itineraires/{s}"><strong>{escape(i["titre"])}</strong>'
        f'<br><small>{escape(i["description"])}</small></a>'
        for s, i in ITINERAIRES.items()
    )
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": title, "description": description, "url": url, "inLanguage": "fr"},
        {"@type": "ItemList", "name": "Itinéraires au Sénégal", "itemListElement": [
            {"@type": "ListItem", "position": n, "url": f"{site_url}/itineraires/{s}", "name": i["titre"]}
            for n, (s, i) in enumerate(ITINERAIRES.items(), start=1)
        ]},
    ]}
    body = (
        f'<h1>Itinéraires au Sénégal</h1><p class="muted">{escape(INTRO_COMMUNE)}</p>'
        f'<section><h2>Choisir un circuit</h2><div class="grid">{cartes}</div></section>'
        '<div class="actions"><a class="cta" href="/trip-planner">Créer mon itinéraire</a>'
        '<a class="cta" href="/voyage-senegal">Préparer son voyage</a></div>'
    )
    return _page(site_url, title, description, url, ld, "", body)
