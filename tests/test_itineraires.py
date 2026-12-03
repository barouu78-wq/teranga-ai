"""Itinéraires types (guide touristique, 3 décembre 2026) : construits avec les fiches, sans fait nouveau."""

import json
import os
import re

os.environ.setdefault("OPENAI_API_KEY", "test-key")

B = "https://teranga-ai.fr"


def _client():
    import app as app_module

    return app_module.app.test_client()


def test_chaque_etape_est_une_fiche_avec_un_acces_source():
    from app import SENEGAL_KNOWLEDGE
    from services.itineraires import ITINERAIRES

    lieux = {p["id"]: p for p in SENEGAL_KNOWLEDGE["places"]}
    assert len(ITINERAIRES) >= 5
    for slug, it in ITINERAIRES.items():
        assert it["jours"], slug
        for _, ids in it["jours"]:
            for ident in ids:
                assert ident in lieux, (slug, ident)
                assert lieux[ident].get("access") and lieux[ident].get("sources"), (slug, ident)


def test_une_page_reprend_le_texte_des_fiches_et_renvoie_au_planificateur():
    from app import SENEGAL_KNOWLEDGE

    html = _client().get("/itineraires/casamance-5-jours", base_url=B).get_data(as_text=True)
    oussouye = next(p for p in SENEGAL_KNOWLEDGE["places"] if p["id"] == "oussouye")
    assert "<h1>La Casamance en 5 jours</h1>" in html
    assert "Jour 1" in html and "Jour 5" in html
    assert 'href="/lieux/oussouye"' in html
    assert "43 km de Ziguinchor" in html  # le texte « Comment y aller » de la fiche, tel quel
    assert oussouye["summary"].split(" ")[0] in html
    # Le bouton du planificateur transmet les régions du circuit (« #trip= », lu par applySharedTrip).
    import base64
    lien = re.search(r'href="/trip-planner#trip=([A-Za-z0-9_-]+)"', html).group(1)
    charge = json.loads(base64.urlsafe_b64decode(lien + "=" * (-len(lien) % 4)).decode("utf-8"))
    assert charge == {"regions": ["Ziguinchor"]}
    assert "vérifier" in html
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
    (trip,) = [n for n in ld["@graph"] if n["@type"] == "TouristTrip"]
    assert len(trip["itinerary"]["itemListElement"]) >= 5


def test_la_page_des_itineraires_les_liste_et_tout_est_dans_le_plan_du_site():
    from services.itineraires import ITINERAIRES

    client = _client()
    index = client.get("/itineraires-senegal", base_url=B).get_data(as_text=True)
    plan = client.get("/sitemap.xml", base_url=B).get_data(as_text=True)
    assert f"<loc>{B}/itineraires-senegal</loc>" in plan
    for slug in ITINERAIRES:
        assert f'href="/itineraires/{slug}"' in index, slug
        assert f"<loc>{B}/itineraires/{slug}</loc>" in plan, slug
    assert client.get("/itineraires/inconnu", base_url=B).status_code == 404


def test_la_page_voyage_mene_aux_itineraires():
    html = _client().get("/voyage-senegal", base_url=B).get_data(as_text=True)
    assert 'href="/itineraires-senegal"' in html
