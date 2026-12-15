"""Rendu de la page Explorer de Teranga AI."""

from html import escape
from urllib.parse import quote

from services.places import TYPE_LABELS
from services.site_layout import HEAD_ASSETS, asset_url, site_footer, site_header


def render_explorer_page(places, regions, selected_region=""):
    cards = []
    for place in places:
        photo = str((place.get("image_queries") or [place.get("name", "")])[0])
        cards.append(
            '<article data-place="{name}" data-region="{region}" data-summary="{summary}" data-lat="{lat}" data-lon="{lon}"><div class="gallery" data-query="{photo}" data-title="{name}"><div class="gallery-track"></div><div class="gallery-info"><span class="gallery-credit">Wikimedia Commons</span>'
            '<a href="https://www.google.com/search?udm=2&amp;q={search}" target="_blank" rel="noopener noreferrer" aria-label="Google Images pour {name} (nouvel onglet)">Google Images</a></div></div><small>{type} · {region}</small><h2>{name}</h2><p>{summary}</p>'
            '<div class="place-actions"><a class="primary" href="/lieux/{pid}">Fiche du lieu</a><a href="/?q={query}" data-place-action="chat">Demander à Teranga</a><a href="/trip-planner" data-place-action="plan">Planifier</a>'
            '<a href="https://www.openstreetmap.org/?mlat={lat}&mlon={lon}" target="_blank" rel="noopener">Carte</a></div></article>'.format(
                type=escape(TYPE_LABELS.get(str(place.get("type", "")), "Lieu")), region=escape(str(place.get("region", ""))),
                name=escape(str(place.get("name", ""))),
                photo=escape(photo), search=quote(photo, safe=""),
                summary=escape(str(place.get("summary", ""))),
                query=escape(quote("Parle-moi de " + str(place.get("name", "")))),
                lat=escape(str(place.get("latitude", ""))), lon=escape(str(place.get("longitude", ""))),
                pid=escape(quote(str(place.get("id", "")))),
            )
        )
    selected = (selected_region or "").strip().lower()
    region_links = '<a href="/explorer"{all_current}>Tout le Sénégal</a>'.format(
        all_current=' aria-current="page"' if not selected else ""
    ) + "".join(
        '<a href="/explorer?region={id}"{current}>{name}</a>'.format(
            id=escape(quote(str(r.get("id", "")))),
            name=escape(str(r.get("name", ""))),
            current=' aria-current="page"' if str(r.get("id", "")).lower() == selected else "",
        )
        for r in regions
    )
    if selected:
        target = next((r for r in regions if r.get("id") == selected), None)
        if target:
            cards = [x for x, p in zip(cards, places) if p.get("region", "").lower() == target.get("name", "").lower()]
    html = """<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Explorer les lieux du Sénégal avec Teranga AI."><title>Explorer le Sénégal | Teranga AI</title>
{head}<style>
.explorer-hero{margin-bottom:18px}
.explorer-hero h1{margin-top:6px}
.regions{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}
.regions a{position:relative;padding:7px 12px;border-radius:999px;border:1px solid var(--line);background:var(--surface);color:var(--ink);font-size:14px;text-decoration:none}
.regions a::after,.place-actions a::after{content:"";position:absolute;inset:-3px 0}
.regions a:hover{border-color:var(--accent);color:var(--link)}
.regions a[aria-current="page"]{background:var(--ink);border-color:var(--ink);color:var(--bg)}
.grid{grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px}
.grid article{display:flex;flex-direction:column;padding:0;overflow:hidden;border-radius:var(--radius);box-shadow:var(--shadow-sm)}
.grid article .gallery{display:block;margin:0;background:var(--surface-2)}
.gallery-track{display:flex;height:180px;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none}
.gallery-track::-webkit-scrollbar{display:none}
.gallery-track img{flex:0 0 100%;width:100%;height:180px;object-fit:cover;border-radius:0;scroll-snap-align:start}
.gallery.empty .gallery-track{align-items:center;justify-content:center;background:linear-gradient(135deg,var(--surface-2),var(--bg))}
.gallery.empty .gallery-track::after{content:"Photo indisponible";color:var(--muted);font-size:13px}
.gallery.empty .gallery-credit{visibility:hidden}
.gallery-info{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:0 14px}
.gallery-info a{display:inline-flex;align-items:center;min-height:44px;white-space:nowrap;color:var(--ink);font-size:13px;text-underline-offset:3px}
.gallery-credit{color:var(--muted);font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.grid article small{padding:12px 16px 0;color:var(--gold);font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase}
.grid article h2{margin:4px 16px 6px;font-size:21px}
.grid article p{flex:1;margin:0 16px 14px;color:var(--muted);font-size:15px}
.place-actions{display:flex;flex-wrap:wrap;gap:6px;padding:12px 16px 16px;border-top:1px solid var(--line)}
.place-actions a{display:inline-flex;align-items:center;min-height:40px;padding:7px 12px;border-radius:999px;border:1px solid var(--line);color:var(--ink);font-size:13px;font-weight:600;text-decoration:none;position:relative}
.place-actions a.primary{background:var(--accent);border-color:var(--accent);color:var(--accent-ink)}
.place-actions a:hover{border-color:var(--line-strong)}
</style><script src="{explorer_js}" defer></script></head><body>{header}<main class="wide"><div class="panel explorer-hero"><span class="kicker">Explorer · Sénégal</span><h1>Le Sénégal, lieu par lieu.</h1><p class="muted">Histoire, culture, photos et carte de chaque lieu. Choisis une région ou ouvre une fiche.</p><nav class="regions" aria-label="Régions">{regions}</nav></div><div class="grid">{cards}</div></main>{footer}</body></html>"""
    return (
        html.replace("{head}", HEAD_ASSETS)
        .replace("{header}", site_header("/explorer"))
        .replace("{footer}", site_footer())
        .replace("{regions}", region_links)
        .replace("{cards}", "".join(cards))
        .replace("{explorer_js}", asset_url("explorer.js"))
    )
