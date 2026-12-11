"""HTTP response security and caching headers."""

from __future__ import annotations


CACHED_ASSETS = frozenset({
    "/icon.svg",
    "/og.svg",
    "/og.png",
    "/icon-192.png",
    "/icon-512.png",
    "/robots.txt",
    "/sitemap.xml",
    "/manifest.webmanifest",
    "/favicon.ico",
})


def add_security_headers(
    response,
    *,
    path: str,
    nonce: str = "",
    is_secure: bool = False,
    forwarded_proto: str = "",
    extra_script_origins: tuple[str, ...] = (),
    versioned: bool = False,
    stale_version: bool = False,
    ads: bool = False,
):
    # Aucun script en ligne sans nonce (plus de 'unsafe-inline') : un script injecté dans une page ne s'exécute pas.
    # Les pages qui ont un script en ligne lui donnent un nonce ; les autres n'ont que des fichiers de /static/.
    script_src = f"'self' 'nonce-{nonce}'" if nonce else "'self'"
    # Origines optionnelles (mesure d'audience) : autorisées pour le script et ses envois.
    extra = "".join(" " + origin for origin in extra_script_origins if origin)
    frames = "https://www.google.com https://maps.google.com https://www.openstreetmap.org"
    children = "https://www.google.com https://maps.google.com"
    connect = "'self'" + extra
    if ads and nonce:
        # Page avec une annonce Google (services/adsense.py) : Google ne prend en charge que la CSP stricte, ses
        # domaines changent. Seuls les scripts portant le nonce s'exécutent, et ce qu'ils chargent eux-mêmes.
        script_src, extra = f"'nonce-{nonce}' 'strict-dynamic'", ""
        frames = children = "https:"
        connect = "'self' https:"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = (
        "camera=(), geolocation=(), microphone=(self), payment=(), usb=(), "
        "accelerometer=(), gyroscope=(), magnetometer=()"
    )
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    response.headers["X-DNS-Prefetch-Control"] = "off"
    response.headers["Origin-Agent-Cluster"] = "?1"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    response.headers["Content-Security-Policy"] = (
        # Plus de widget Google Custom Search : ni scripts Google ni eval.
        f"default-src 'self'; script-src {script_src}" + extra + "; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: blob: https://upload.wikimedia.org "
        "https://thumb.wikimedia.org https://commons.wikimedia.org https:; "
        f"connect-src {connect}; "
        "media-src 'self' blob:; worker-src 'self'; manifest-src 'self'; object-src 'none'; "
        f"frame-src {frames}; "
        f"child-src {children}; "
        "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    )
    if path == "/widget.js":
        # Script public inclus par les sites partenaires (balise <script> tierce).
        response.headers["Cross-Origin-Resource-Policy"] = "cross-origin"
    if path == "/image-proxy":
        # Contenu tiers relayé depuis notre origine : aucun script, document isolé.
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; sandbox"
        )
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    declared = str(response.headers.get("Cache-Control", ""))
    if path in CACHED_ASSETS:
        response.headers["Cache-Control"] = "public, max-age=86400"
    elif path.startswith("/static/") and versioned:
        # L'URL change à chaque modification du fichier (?v=<empreinte>) :
        # le navigateur peut le garder un an sans jamais redemander.
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    elif path.startswith("/static/") and stale_version:
        # ?v= ne correspond pas au fichier servi : pendant un déploiement, l'ancien serveur reçoit
        # la nouvelle adresse et sert l'ancien fichier. Le navigateur doit revérifier à chaque fois.
        response.headers["Cache-Control"] = "no-cache"
    elif path.startswith("/static/"):
        response.headers["Cache-Control"] = "public, max-age=3600"
    elif declared.startswith("public") and not nonce and "Set-Cookie" not in response.headers:
        # Page publique et identique pour tous (pages SEO, régions, guides) :
        # on garde la mise en cache déclarée par la route.
        response.headers["Cache-Control"] = declared
    elif declared == "no-store":
        # Page sensible (statistiques privées) : jamais gardée, même pour « précédent ».
        response.headers["Cache-Control"] = "no-store"
    elif response.mimetype == "text/html":
        # Page privée revalidée à chaque visite, mais éligible au cache
        # « précédent/suivant » du navigateur (retour arrière instantané),
        # ce que no-store interdit.
        response.headers["Cache-Control"] = "private, no-cache"
    else:
        # Données (JSON du chat, jeton CSRF, API) : jamais stockées.
        response.headers["Cache-Control"] = "no-store"
    if path == "/image-proxy" and response.status_code == 200:
        response.headers["Cache-Control"] = "public, max-age=86400"
    if is_secure or forwarded_proto == "https":
        response.headers["Strict-Transport-Security"] = (
            "max-age=63072000; includeSubDomains"
        )
    response.headers.pop("Server", None)
    return response
