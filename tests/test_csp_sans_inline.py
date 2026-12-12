"""La CSP n'autorise plus aucun script en ligne sans nonce ('unsafe-inline' retiré de script-src).

Chaque page du plan du site (et les pages principales hors plan) est ouverte : un script en ligne qui n'a pas le
nonce de la page, ou un attribut onclick=…, serait bloqué par le navigateur et casserait la page sans bruit.
"""

import os
import re
from urllib.parse import urlparse

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

BASE = "https://teranga-ai.fr"
EXTRA_PAGES = ["/", "/explorer", "/partage", "/offline", "/trip-planner?lang=en", "/stats-partenaires"]
INLINE_SCRIPT = re.compile(r"<script\b(?![^>]*\bsrc=)(?![^>]*application/(?:ld\+)?json)([^>]*)>", re.I)
EVENT_ATTRIBUTE = re.compile(r"<[a-z][^>]*\son[a-z]+\s*=", re.I)


def _pages(client):
    sitemap = client.get("/sitemap.xml", base_url=BASE).get_data(as_text=True)
    paths = {urlparse(url).path or "/" for url in re.findall(r"<loc>([^<]+)</loc>", sitemap)}
    return sorted(paths | set(EXTRA_PAGES))


def _script_src(csp: str) -> str:
    return next(part for part in csp.split(";") if part.strip().startswith("script-src"))


def test_script_src_never_allows_unsafe_inline():
    from app import app

    client = app.test_client()
    pages = _pages(client)
    assert len(pages) > 100, "le plan du site devrait lister toutes les pages"
    for path in pages:
        response = client.get(path, base_url=BASE)
        if response.status_code != 200 or response.mimetype != "text/html":
            continue
        csp = response.headers["Content-Security-Policy"]
        assert "'unsafe-inline'" not in _script_src(csp), path
        html = response.get_data(as_text=True)
        nonce = re.search(r"'nonce-([^']+)'", _script_src(csp))
        for attributes in INLINE_SCRIPT.findall(html):
            assert nonce and f'nonce="{nonce.group(1)}"' in attributes, f"{path} : script en ligne sans nonce"
        assert not EVENT_ATTRIBUTE.search(html), f"{path} : attribut on…= bloqué par la CSP"


def test_explorer_script_is_a_static_file():
    from app import app

    html = app.test_client().get("/explorer", base_url=BASE).get_data(as_text=True)
    assert '<script src="/static/explorer.js?v=' in html
    assert "function fillGallery" not in html


@pytest.mark.parametrize("nonce", ["", "abc123"])
def test_header_without_nonce_has_no_inline_fallback(nonce):
    from flask import Response

    from services.http_headers import add_security_headers

    csp = add_security_headers(Response("x"), path="/x", nonce=nonce).headers["Content-Security-Policy"]
    script_src = _script_src(csp)
    assert "'unsafe-inline'" not in script_src and "'self'" in script_src
    assert ("'nonce-abc123'" in script_src) is bool(nonce)
