"""Alertes CodeQL graves du code de production (décembre 2026) : #1 full-ssrf, #2 et #3 reflective-xss.

Les contrôles existaient déjà ; ils sont réécrits pour que la valeur utilisée vienne de nos propres tables et non
de la requête. Ces tests vérifient le comportement : mêmes images, même langue, mêmes refus.
"""

import os

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from services.images import pinned_image_url, safe_image_fetch  # noqa: E402


@pytest.mark.parametrize("src, attendu", [
    ("https://upload.wikimedia.org/wikipedia/commons/a/a0/Gor%C3%A9e.jpg",
     "https://upload.wikimedia.org/wikipedia/commons/a/a0/Gor%C3%A9e.jpg"),
    ("https://UPLOAD.wikimedia.org./w/a.jpg?x=1#frag", "https://upload.wikimedia.org/w/a.jpg?x=1"),
    ("https://thumb.wikimedia.org:443/w/500px-a.jpg", "https://thumb.wikimedia.org/w/500px-a.jpg"),
])
def test_adresse_image_reconstruite_avec_notre_nom_d_hote(src, attendu):
    assert pinned_image_url(src) == attendu


@pytest.mark.parametrize("src", [
    "http://upload.wikimedia.org/a.jpg",
    "https://example.com/a.jpg",
    "https://upload.wikimedia.org@evil.example/a.jpg",
    "https://user:pass@upload.wikimedia.org/a.jpg",
    "https://upload.wikimedia.org:8443/a.jpg",
    "https://upload.wikimedia.org.evil.example/a.jpg",
    "",
])
def test_adresse_image_refusee_hors_de_la_liste(src):
    with pytest.raises(ValueError):
        pinned_image_url(src)


class _Upstream:
    headers = {"Content-Type": "image/jpeg", "Content-Length": "4"}

    def read(self, size=-1):
        return b"\xff\xd8ok"

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _Opener:
    def __init__(self):
        self.urls = []

    def open(self, req, timeout=None):
        self.urls.append(req.full_url)
        return _Upstream()


def test_la_requete_image_part_vers_l_adresse_reconstruite():
    opener = _Opener()
    safe_image_fetch("https://UPLOAD.wikimedia.org./w/a.jpg#x", 1000, opener=opener)
    assert opener.urls == ["https://upload.wikimedia.org/w/a.jpg"]


def test_aucune_requete_pour_une_image_hors_liste():
    opener = _Opener()
    with pytest.raises(ValueError):
        safe_image_fetch("https://example.com/a.jpg", 1000, opener=opener)
    assert opener.urls == []


@pytest.mark.parametrize("demande, langue", [
    ("en", "en"), ("EN", "en"), ("fr", "fr"), ("english", "en"), ("de", "fr"), ("<s", "fr"), ("", "fr"),
])
def test_langue_du_planificateur_tiree_d_une_table_fixe(demande, langue):
    from flask import Flask

    from services import trip_planner

    with Flask(__name__).test_request_context(f"/trip-planner?lang={demande}"):
        assert trip_planner._lang() == langue
