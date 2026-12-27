"""Calendrier des fêtes : seulement l'à-venir, dates estimées signalées, contexte du chat."""

import datetime as dt
import json
import os
import re
from html import escape

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from routes.events import render_events_page  # noqa: E402
from services.events import EVENTS, events_context, upcoming_events  # noqa: E402

B = "https://teranga-ai.fr"


def test_only_current_and_future_events_are_listed():
    events = upcoming_events(dt.date(2027, 5, 5))
    assert events[0]["name"] == "Festival international de jazz de Saint-Louis"  # en cours
    assert events[0]["days_left"] < 0
    assert all((e["end"] or e["start"]) >= dt.date(2027, 5, 5) for e in events)


def test_lunar_dates_are_marked_as_estimates():
    page = render_events_page(B, dt.date(2026, 10, 6))
    assert "Tabaski" in page and "date estimée" in page
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        data = json.loads(block)
        assert data["itemListElement"][0]["item"]["startDate"] >= "2026-10-06"
    assert "[estimée, à confirmer]" in events_context(dt.date(2027, 1, 2))


@pytest.mark.parametrize("today", [dt.date(2026, 11, 28), dt.date(2027, 3, 1)])
def test_only_confirmed_events_with_a_real_place_are_marked_for_google(today):
    """Audit SEO du 27 novembre 2026 : les dates lunaires estimées et les jours fériés « Tout le pays » étaient
    déclarés à Google comme événements programmés. Ils restent sur la page, sans données « Event »."""
    page = render_events_page(B, today)
    events = upcoming_events(today)
    marques = []
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        data = json.loads(block)
        if data.get("@type") == "ItemList":
            marques += [item["item"]["name"] for item in data["itemListElement"]]
    estimees = [e["name"] for e in events if not e["confirmed"]]
    partout = [e["name"] for e in events if "tout le pays" in e["place"].lower()]
    assert estimees and partout  # le test vérifie bien quelque chose
    for name in estimees + partout:
        assert name not in marques, name
        assert escape(name) in page  # toujours affichée pour le visiteur (apostrophe encodée dans le HTML)
    assert set(marques) == {e["name"] for e in events if e["confirmed"] and "tout le pays" not in e["place"].lower()}
    if today == dt.date(2027, 3, 1):  # relecture Codex : « Dakar et tout le pays » n'est pas un lieu précis
        assert "Fête de l'Indépendance" in partout and "Fête de l'Indépendance" not in marques


def test_every_event_has_tips_and_a_valid_range():
    for start, end, name, place, kind, confirmed, tips in EVENTS:
        assert name and place and tips and kind
        assert end is None or end >= start


def test_page_is_served_and_in_the_sitemap():
    from app import app

    client = app.test_client()
    assert client.get("/calendrier-fetes-senegal", base_url=B).status_code == 200
    assert "/calendrier-fetes-senegal" in client.get("/sitemap.xml", base_url=B).get_data(as_text=True)


@pytest.mark.parametrize("jour", [24, 25, 26, 31])
def test_noel_reste_un_repere_de_decembre_sans_devenir_un_evenement_passe(jour):
    today = dt.date(2026, 12, jour)
    contexte = events_context(today, query="Quels jours fériés en décembre ?")
    assert "25 décembre" in contexte and contexte.count("Noël") == 1
    if jour > 25:
        assert "25 décembre 2026" not in contexte
        assert "Noël" not in events_context(today)
        assert "Noël" not in events_context(today, query="Que faire en janvier ?")


def test_dates_fixes_apres_le_calendrier_sans_inventer_de_date_lunaire():
    today = dt.date(2030, 1, 1)
    contexte = events_context(today, query="Feries en novembre et decembre ?")
    assert "Toussaint" in contexte and "Noël" in contexte
    assert "PROCHAINES FÊTES" not in contexte
    assert "Tabaski" not in events_context(today, query="Tabaski en mai ?")
    assert not events_context(today, query="Tabaski ?")


def test_events_context_adds_a_named_far_event():
    import datetime as dt
    from services.events import events_context
    today = dt.date(2026, 10, 7)
    assert "Tabaski" not in events_context(today)
    assert "Tabaski (Aïd el-Kébir)" in events_context(today, query="C'est quand la Tabaski ?")
    assert "Tabaski (Aïd el-Kébir)" in events_context(today, query="La fête du mouton c'est quand ?")
    assert "jazz" in events_context(today, query="When is the Saint-Louis jazz festival?")



def test_event_words_cover_english_and_other_names():
    from app import _EVENT_WORDS
    for question in ("When is Senegal's Independence Day?", "Date du Mouloud", "When is Ashura?", "Assumption day"):
        assert _EVENT_WORDS.search(question), question
