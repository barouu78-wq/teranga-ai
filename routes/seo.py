"""SEO and public discovery routes.

Route registration is kept separate from application orchestration.
"""

import re
import subprocess  # nosec B404 - seulement « git log » en lecture, arguments fixes, sans shell
from html import escape
from pathlib import Path

from flask import Response, abort, current_app

from services.adsense import ads_txt
from services.international_seo import localized_sitemap_urls
from services.seo import PLACE_CANONICAL_PATHS, SEO_PAGES, REGION_SEO_NAMES, render_region_page, region_slug, render_seo_page
from services.itineraires import ITINERAIRES, render_itineraire, render_itineraires_index



def _content_date() -> str:
    """Date de la dernière modification du contenu (données et pages), pour <lastmod>."""
    import datetime
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    files = [*root.joinpath("data").glob("*.json"), *root.joinpath("services").glob("*seo*.py"), root / "services" / "places.py"]
    stamp = max((f.stat().st_mtime for f in files if f.exists()), default=0)
    return datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).date().isoformat() if stamp else ""


# Fichiers qui font le contenu de chaque groupe de pages du plan du site. La date d'un fichier sur le disque change à
# chaque déploiement (Render) : toutes les pages avaient la même <lastmod>, et Google ignore une date pareille.
# On prend donc la date du dernier commit de ces fichiers (proposition 6 du 28/11/2026, choix du propriétaire).
SITEMAP_SOURCES = {
    "accueil": ["templates/home.html", "static/home.js"],
    "planificateur": ["services/trip_planner.py", "static/trip-planner.js", "services/events.py"],
    "partenaires": ["routes/monetization.py", "data/partners.json"],
    "urgences": ["routes/emergency.py"],
    "telecharger": ["routes/android.py"],
    "fetes": ["routes/events.py", "services/events.py"],
    "cv": ["routes/cv.py", "services/cv.py"],
    "lettre": ["services/lettre.py"],
    "offres-emploi": ["services/offres_emploi.py"],
    "guides": ["services/seo.py", "data/senegal_knowledge.json"],
    "regions": ["services/seo.py", "data/senegal_knowledge.json"],
    "traductions": ["services/international_seo.py", "services/international_places.py", "data/senegal_knowledge.json"],
    "lieux": ["services/places.py", "data/senegal_knowledge.json"],
    "itineraires": ["services/itineraires.py", "data/senegal_knowledge.json"],
}
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def sitemap_dates(root: Path, run=subprocess.run) -> dict[str, str]:
    """Date (AAAA-MM-JJ) du dernier commit des fichiers de chaque groupe ; {} si git manque ou si l'historique est
    tronqué (clone superficiel : tous les fichiers auraient la date du dernier commit)."""
    def git(*args):
        try:
            done = run(["git", *args], cwd=root, capture_output=True, text=True, timeout=5, check=True)  # nosec B603 B607
        except (OSError, subprocess.SubprocessError):
            return ""
        return (done.stdout or "").strip()

    if git("rev-parse", "--is-shallow-repository") != "false":
        return {}
    dates = {}
    for group, files in SITEMAP_SOURCES.items():
        value = git("log", "-1", "--format=%cs", "--", *files)
        if _DATE.fullmatch(value):
            dates[group] = value
    return dates


def register_seo_routes(app, site_url, places=None, regions=None, dishes=None):
    place_ids = [str(place["id"]) for place in places or [] if place.get("id")]
    # Fiches dont la canonique est une page guide (Gorée → /visiter-goree) : hors sitemap, qui ne liste que des canoniques.
    sitemap_place_ids = [place_id for place_id in place_ids if place_id not in PLACE_CANONICAL_PATHS]
    fallback = _content_date()
    dates = sitemap_dates(Path(__file__).resolve().parents[1])
    app.logger.info("sitemap_dates source=%s groupes=%d", "git" if dates else "fichiers", len(dates))

    def url(loc, changefreq, priority, group):
        lastmod = dates.get(group) or fallback
        stamp = f"<lastmod>{lastmod}</lastmod>" if lastmod else ""
        return f"<url><loc>{loc}</loc><changefreq>{changefreq}</changefreq><priority>{priority}</priority>{stamp}</url>"

    @app.get("/itineraires-senegal")
    def itineraires_index():
        return render_itineraires_index(site_url)

    @app.get("/itineraires/<slug>")
    def itineraire(slug):
        page = render_itineraire(slug, site_url, places)
        if page is None:
            abort(404)
        return page

    @app.get("/regions/<slug>")
    def seo_region(slug):
        region = next((name for name in REGION_SEO_NAMES if region_slug(name) == slug), None)
        if not region:
            abort(404)
        return render_region_page(region, site_url, places, regions)

    # Une route par page de SEO_PAGES : le sitemap et les routes ne peuvent plus
    # diverger (deux pages du sitemap renvoyaient 404).
    def _make_seo_view(slug):
        def view():
            return render_seo_page(slug, site_url, places, dishes)
        return view

    for slug in SEO_PAGES:
        app.add_url_rule(
            f"/{slug}",
            endpoint="seo_" + slug.replace("-", "_"),
            view_func=_make_seo_view(slug),
            methods=["GET"],
        )

    @app.get("/llms.txt")
    def llms():
        # Point d'entrée compact pour les crawlers et assistants qui lisent
        # des descriptions de sites en texte brut.
        body = (
            "# Teranga AI\n\n"
            "Teranga AI est un assistant numérique consacré au Sénégal, accessible depuis le Sénégal, la France et la diaspora.\n\n"
            "## Site officiel\n"
            f"- {site_url}/\n\n"
            "## Pages prioritaires\n"
            f"- {site_url}/assistant-senegal — assistant IA du Sénégal\n"
            f"- {site_url}/ia-senegal — intelligence artificielle au Sénégal\n"
            f"- {site_url}/dakar — guide pratique de Dakar\n"
            f"- {site_url}/voyage-senegal — voyage au Sénégal\n"
            f"- {site_url}/transport-senegal — transport au Sénégal\n"
            f"- {site_url}/meteo-dakar — météo Dakar\n"
            f"- {site_url}/visiter-goree — visiter Gorée\n"
            f"- {site_url}/diaspora-senegalaise — diaspora sénégalaise\n"
            f"- {site_url}/emploi-senegal — emploi au Sénégal\n"
            f"- {site_url}/formation-senegal — formation au Sénégal\n"
            f"- {site_url}/entreprendre-senegal — entreprendre au Sénégal\n"
            f"- {site_url}/regions-senegal — 14 régions du Sénégal\n\n"
            "## Langues\n"
            "Français, anglais et wolof.\n\n"
            "## Informations changeantes\n"
            "Les horaires, prix, formalités, météo et disponibilités doivent être vérifiés auprès de sources récentes ou officielles.\n"
        )
        return Response(body, mimetype="text/plain", headers={"Cache-Control": "public, max-age=86400"})

    @app.get("/ads.txt")
    def ads_txt_file():
        # Déclare le compte Google AdSense du site (Google le demande) ; introuvable tant que la publicité est éteinte.
        body = ads_txt(current_app.config.get("ADSENSE"))
        if not body:
            abort(404)
        return Response(body, mimetype="text/plain", headers={"Cache-Control": "public, max-age=3600"})

    @app.get("/robots.txt")
    def robots():
        body = (
            f"User-agent: *\n"
            f"Allow: /\n"
            f"Disallow: /chat\n"
            f"Disallow: /tts\n"
            f"Disallow: /stt\n"
            f"Disallow: /realtime-call\n"
            f"Disallow: /csrf\n"
            f"Disallow: /api/\n"
            f"Disallow: /go/\n"
            f"Disallow: /image-proxy\n"
            f"Disallow: /explorer-image\n"
            f"Disallow: /exchange-rates\n"
            f"Sitemap: {site_url}/sitemap.xml\n"
        )
        return Response(
            body,
            mimetype="text/plain",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @app.get("/sitemap.xml")
    def sitemap():
        body = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + url(f"{site_url}/", "weekly", "1.0", "accueil")
            + url(f"{site_url}/trip-planner", "weekly", "0.9", "planificateur")
            + url(f"{site_url}/offres-partenaires", "monthly", "0.6", "partenaires")
            + url(f"{site_url}/urgences", "monthly", "0.7", "urgences")
            + url(f"{site_url}/telecharger", "monthly", "0.6", "telecharger")
            + url(f"{site_url}/calendrier-fetes-senegal", "weekly", "0.8", "fetes")
            + url(f"{site_url}/cv", "monthly", "0.8", "cv")
            + url(f"{site_url}/lettre-de-motivation", "monthly", "0.8", "lettre")
            + url(f"{site_url}/offres-emploi", "monthly", "0.7", "offres-emploi")
            + "".join(url(f"{site_url}/{slug}", "weekly", "0.8", "guides") for slug in SEO_PAGES)
            + "".join(
                url(f"{site_url}/regions/{region_slug(region)}", "weekly", "0.7", "regions") for region in REGION_SEO_NAMES
            )
            + url(f"{site_url}/itineraires-senegal", "weekly", "0.8", "itineraires")
            + "".join(url(f"{site_url}/itineraires/{slug}", "weekly", "0.8", "itineraires") for slug in ITINERAIRES)
            + "".join(url(loc, "weekly", "0.7", "traductions") for loc in localized_sitemap_urls(site_url))
            + (url(f"{site_url}/lieux", "weekly", "0.8", "lieux") if place_ids else "")
            + "".join(
                url(f"{site_url}/lieux/{escape(place_id)}", "monthly", "0.7", "lieux") for place_id in sitemap_place_ids
            )
            + "</urlset>"
        )
        return Response(
            body,
            mimetype="application/xml",
            headers={"Cache-Control": "public, max-age=86400"},
        )
