import os

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from services.places import render_place_page


def test_every_place_has_a_page_and_is_in_sitemap():
    from app import SENEGAL_KNOWLEDGE, app

    client = app.test_client()
    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    assert "/lieux</loc>" in sitemap
    from services.seo import PLACE_CANONICAL_PATHS

    for place in SENEGAL_KNOWLEDGE["places"]:
        response = client.get(f"/lieux/{place['id']}")
        assert response.status_code == 200, place["id"]
        if place["id"] in PLACE_CANONICAL_PATHS:
            # Fiche dont la canonique est une page guide (Gorée → /visiter-goree) : la page guide est au sitemap.
            assert f"{PLACE_CANONICAL_PATHS[place['id']]}</loc>" in sitemap
            continue
        assert f"/lieux/{place['id']}</loc>" in sitemap
    index = client.get("/lieux").get_data(as_text=True)
    assert "Île de Gorée" in index and 'href="/lieux/goree"' in index


def test_unknown_place_is_404():
    from app import app

    assert app.test_client().get("/lieux/inconnu").status_code == 404


def test_place_page_content_and_csp_nonce():
    from app import app

    response = app.test_client().get("/lieux/goree")
    html = response.get_data(as_text=True)
    assert "<h1>Île de Gorée</h1>" in html
    assert '"@type": "TouristAttraction"' in html and '"GeoCoordinates"' in html
    assert "openstreetmap.org/export/embed.html" in html
    assert 'href="/?q=Parle-moi%20de%20%C3%8Ele%20de%20Gor%C3%A9e"' in html
    csp = response.headers["Content-Security-Policy"]
    nonce = csp.split("'nonce-", 1)[1].split("'", 1)[0]
    assert f'<script nonce="{nonce}">' in html


def test_place_page_escapes_data():
    place = {"id": "x", "name": '<img src=x onerror=alert(1)>', "region": "Dakar", "summary": '"quoted"', "history": "<b>h</b>"}
    html = render_place_page(place, [place], "https://teranga-ai.fr")
    assert "<img src=x" not in html and "<b>h</b>" not in html
    assert "&lt;img src=x onerror=alert(1)&gt;" in html


def test_explorer_cards_link_to_place_pages():
    from app import app

    assert 'href="/lieux/goree"' in app.test_client().get("/explorer").get_data(as_text=True)


def test_place_page_shows_how_to_get_there():
    from app import app

    html = app.test_client().get("/lieux/goree").get_data(as_text=True)
    assert "Comment y aller" in html and "gare maritime" in html


def test_place_aliases_find_the_place_and_its_photos(monkeypatch, sans_galeries):
    import app as app_module
    from services.senegal_knowledge import format_senegal_knowledge

    context = format_senegal_knowledge(app_module.SENEGAL_KNOWLEDGE, query="Tell me about Pink Lake")
    assert "- Lac Rose / Lac Retba" in context

    calls = []

    def fake_commons(title, limit=4):
        calls.append(title)
        return [{"url": "https://upload.wikimedia.org/wikipedia/commons/a/a1/Retba.jpg", "alt": "Lac Rose", "credit": "Wikimédia Commons"}]

    monkeypatch.setattr(app_module, "fetch_commons_images", fake_commons)
    monkeypatch.setattr(app_module, "topic_wikipedia_titles", lambda message, limit=4: [])
    monkeypatch.setattr(
        app_module, "knowledge_image_titles",
        lambda message, limit=4: (_ for _ in ()).throw(AssertionError("le lieu doit être reconnu par son autre nom")),
    )
    assert app_module.fetch_topic_images("Show me photos of Pink Lake")
    assert calls and all("Lac Rose" in title or "Retba" in title for title in calls)


def test_faq_ou_se_trouve_donne_la_situation_sans_repetition():
    """« Mbacké se trouve à Mbacké » (vu le 29 novembre 2026) : la localité n'est plus répétée, et la réponse situe le
    lieu (distance de Dakar et lieu le plus proche, calculées depuis les coordonnées de la base)."""
    from app import SENEGAL_KNOWLEDGE
    from services.places import nearby_places, place_faq

    places = SENEGAL_KNOWLEDGE["places"]
    mbacke = next(p for p in places if p["id"] == "mbacke")
    reponse = dict(place_faq(mbacke, nearby_places(mbacke, places)))["Où se trouve Mbacké ?"]
    assert "à Mbacké" not in reponse
    assert "km de Dakar à vol d'oiseau" in reponse and "Le lieu le plus proche sur Teranga AI est Touba" in reponse
    # Un lieu de Dakar n'affiche pas « à 5 km de Dakar ».
    almadies = next(p for p in places if p["id"] == "pointe-des-almadies")
    assert "km de Dakar" not in dict(place_faq(almadies, nearby_places(almadies, places)))["Où se trouve Pointe des Almadies ?"]


def test_distance_arrondie_lisible():
    from services.places import _DAKAR, _km, _round_km

    assert _round_km(0.2) == 1 and _round_km(7.4) == 7 and _round_km(163) == 165
    kaffrine = {"latitude": 14.1014, "longitude": -15.5432}
    assert 205 <= _km(kaffrine, _DAKAR) <= 225  # 257 km par la route selon Wikipédia, bien moins à vol d'oiseau


def test_thies_est_la_troisieme_ville_pas_la_deuxieme():
    """Recensement de 2023 (citypopulation.de, Wikipédia) : Touba 1 120 824 habitants, Thiès 391 253. La fiche de Thiès
    disait « Deuxième agglomération du pays », en contradiction avec celle de Mbacké (Touba-Mbacké) : vu le 29/11/2026."""
    from app import SENEGAL_KNOWLEDGE

    places = {p["id"]: p for p in SENEGAL_KNOWLEDGE["places"]}
    assert "Deuxième" not in places["thies"]["summary"] and "Troisième ville" in places["thies"]["summary"]
    assert places["thies"].get("sources")
    deuxiemes = [p["id"] for p in SENEGAL_KNOWLEDGE["places"] if "deuxième agglomération" in p["summary"].lower()]
    assert deuxiemes == ["mbacke"]


def test_sites_unesco_sources_et_faits_corriges():
    """Vérification du 29 novembre 2026 (liste Wikipédia des sites du patrimoine mondial au Sénégal, articles des sites) :
    le Saloum est un bien culturel, et les cercles mégalithiques comptent environ 29 000 pierres (pas « des centaines »)."""
    from app import SENEGAL_KNOWLEDGE

    places = {p["id"]: p for p in SENEGAL_KNOWLEDGE["places"]}
    for pid in ("goree", "saint-louis", "djoudj", "niokolo-koba", "saloum", "bassari", "sine-ngayene", "wanar"):
        assert any("List_of_World_Heritage_Sites_in_Senegal" in s for s in places[pid].get("sources", [])), pid
    assert "bien culturel" in places["saloum"]["summary"] and "naturel" not in places["saloum"]["summary"]
    assert "centaines de pierres" not in places["sine-ngayene"]["history"]
    assert "29 000 pierres" in places["sine-ngayene"]["history"]


def test_lot_2_sources_et_faits_corriges():
    """Vérification du 29 novembre 2026 sur Wikipédia : monument de la Renaissance de 50 m, projet du musée des
    Civilisations noires sans date du festival de 1966 (la page le date des années 1970), Cap Skirring dès les années 1960."""
    from app import SENEGAL_KNOWLEDGE

    places = {p["id"]: p for p in SENEGAL_KNOWLEDGE["places"]}
    for pid in ("touba", "dakar-renaissance", "musee-civilisations", "lac-rose", "joal-fadiouth", "cap-skirring",
                "ziguinchor", "saly"):
        assert places[pid].get("sources"), pid
    assert "50 mètres" in places["dakar-renaissance"]["history"] and "52" not in places["dakar-renaissance"]["history"]
    assert "1966" not in places["musee-civilisations"]["history"]
    assert "années 1960" in places["cap-skirring"]["history"]


def test_lot_3_sources_et_faits_corriges():
    """Vérification du 29 novembre 2026 sur Wikipédia : Carabane cédée à la France en 1836 (pas un comptoir fondé), sa
    mission devenue hôtel ; Médina Baye, village de la zaouïa de Baye Niass (1930), sans liste de pays non sourcée."""
    from app import SENEGAL_KNOWLEDGE

    places = {p["id"]: p for p in SENEGAL_KNOWLEDGE["places"]}
    for pid in ("tivaouane", "mbour", "medina-baye", "carabane", "toubacouta"):
        assert places[pid].get("sources"), pid
    assert "Cédée à la France en 1836" in places["carabane"]["history"] and "ruines de sa mission" not in places["carabane"]["history"]
    assert "zaouïa en 1930" in places["medina-baye"]["history"] and "Nigeria" not in places["medina-baye"]["history"]
