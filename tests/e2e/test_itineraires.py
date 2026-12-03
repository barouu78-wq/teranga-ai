"""Itinéraires : le bouton « Adapter avec le planificateur » ouvre le planificateur avec les régions du circuit."""


def test_le_planificateur_s_ouvre_avec_les_regions_du_circuit(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/itineraires/petite-cote-sine-saloum-5-jours")
    page.get_by_role("link", name="Adapter avec le planificateur").click()
    page.wait_for_url("**/trip-planner#trip=*")
    coches = page.evaluate("[...document.querySelectorAll('input[name=regions]:checked')].map(i => i.value)")
    assert set(coches) == {"Thiès", "Fatick"}, coches
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert page.errors == []
