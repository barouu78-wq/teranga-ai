"""<lastmod> du plan du site : la date du dernier commit des fichiers de chaque groupe de pages (proposition 6).

Avant, toutes les pages avaient la même date, celle des fichiers sur le disque, qui change à chaque déploiement.
git est simulé : aucun appel réel.
"""

import os
import re
import subprocess
from pathlib import Path

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from flask import Flask

from routes import seo


class _Git:
    def __init__(self, shallow="false", dates=None, fail=False):
        self.shallow, self.dates, self.fail, self.calls = shallow, dates or {}, fail, []

    def __call__(self, args, **kwargs):
        self.calls.append(args)
        if self.fail:
            raise FileNotFoundError("git")
        if args[1] == "rev-parse":
            out = self.shallow
        else:
            files = tuple(args[args.index("--") + 1:])
            out = next((d for g, d in self.dates.items() if tuple(seo.SITEMAP_SOURCES[g]) == files), "")
        return subprocess.CompletedProcess(args, 0, stdout=out + "\n")


def test_une_date_par_groupe_depuis_git():
    git = _Git(dates={"lieux": "2026-11-29", "cv": "2026-11-20"})
    dates = seo.sitemap_dates(Path("."), run=git)
    assert dates == {"lieux": "2026-11-29", "cv": "2026-11-20"}
    assert all(call[0] == "git" for call in git.calls)


def test_clone_superficiel_ou_sans_git_on_garde_l_ancienne_date():
    assert seo.sitemap_dates(Path("."), run=_Git(shallow="true", dates={"lieux": "2026-11-29"})) == {}
    assert seo.sitemap_dates(Path("."), run=_Git(fail=True)) == {}


def test_le_plan_du_site_prend_la_date_du_groupe(monkeypatch):
    monkeypatch.setattr(seo, "sitemap_dates", lambda root: {"lieux": "2026-11-29", "cv": "2026-11-20"})
    monkeypatch.setattr(seo, "_content_date", lambda: "2026-11-01")
    app = Flask(__name__)
    places = [{"id": "goree", "name": "Gorée"}, {"id": "djoudj", "name": "Djoudj"}]
    seo.register_seo_routes(app, "https://teranga-ai.fr", places=places, regions=[], dishes=[])
    xml = app.test_client().get("/sitemap.xml").get_data(as_text=True)
    dates = dict(re.findall(r"<loc>([^<]+)</loc>.*?<lastmod>([^<]+)</lastmod>", xml))
    assert dates["https://teranga-ai.fr/lieux/djoudj"] == "2026-11-29"
    assert dates["https://teranga-ai.fr/cv"] == "2026-11-20"
    assert dates["https://teranga-ai.fr/urgences"] == "2026-11-01"  # groupe sans date git : l'ancienne date
    assert xml.count("<url>") == xml.count("<lastmod>")


def test_les_fichiers_des_groupes_existent():
    root = Path(seo.__file__).resolve().parents[1]
    for group, files in seo.SITEMAP_SOURCES.items():
        for name in files:
            assert (root / name).is_file(), f"{group} : {name} introuvable"
