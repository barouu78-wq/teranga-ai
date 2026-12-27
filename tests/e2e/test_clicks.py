"""Chaque bouton important répond à un vrai clic."""

import json

import pytest

PAGES = ["/", "/trip-planner", "/explorer", "/regions/dakar", "/visiter-goree", "/en/senegal-travel-guide", "/lieux/goree"]


def stream(*events):
    return "\n".join(json.dumps(e) for e in events) + "\n"


def ask(page, text):
    page.fill("#input", text)
    page.click("#send")


@pytest.mark.parametrize("path", PAGES)
def test_pages_load_without_js_errors(page, base_url, path):
    response = page.goto(base_url + path)
    assert response.status == 200
    page.wait_for_timeout(300)
    assert page.errors == []


def test_chat_answers_and_send_works_twice(page, base_url):
    answers = iter(["Bonjour de Dakar !", "Deuxième réponse."])
    page.route(f"{base_url}/chat", lambda r: r.fulfill(body=stream({"d": next(answers)}), content_type="application/x-ndjson"))
    page.goto(base_url + "/")
    ask(page, "Bonjour")
    page.get_by_text("Bonjour de Dakar !").wait_for(timeout=5000)
    ask(page, "Et ensuite ?")
    page.get_by_text("Deuxième réponse.").wait_for(timeout=5000)
    assert page.errors == []


def test_chat_error_offers_working_retry(page, base_url):
    calls = []

    def handler(route):
        calls.append(1)
        if len(calls) == 1:
            route.fulfill(status=503, json={"error": "Service indisponible."}, headers={"Retry-After": "1"})
        else:
            route.fulfill(body=stream({"d": "Réponse après relance."}), content_type="application/x-ndjson")

    page.route(f"{base_url}/chat", handler)
    page.goto(base_url + "/")
    ask(page, "Bonjour")
    retry = page.locator("#messages button", has_text="Réessayer")
    retry.first.wait_for(timeout=5000)
    retry.first.click()
    page.get_by_text("Réponse après relance.").wait_for(timeout=5000)


def test_chat_works_when_browser_storage_is_blocked(page, base_url):
    page.add_init_script(
        "for (const k of ['localStorage','sessionStorage'])"
        " Object.defineProperty(window, k, {get(){throw new DOMException('bloqué','SecurityError')}});"
    )
    page.route(f"{base_url}/chat", lambda r: r.fulfill(body=stream({"d": "Ça marche quand même."}), content_type="application/x-ndjson"))
    page.goto(base_url + "/")
    ask(page, "Bonjour")
    page.get_by_text("Ça marche quand même.").wait_for(timeout=5000)
    assert page.errors == []


def test_theme_and_language_buttons_respond(page, base_url):
    page.goto(base_url + "/")
    assert page.get_attribute("#themeBtn", "data-mode") == "auto"
    page.click("#themeBtn")
    assert page.get_attribute("#themeBtn", "data-mode") == "light"
    assert page.evaluate("document.body.dataset.theme") == "light"
    page.click("#themeBtn")
    assert page.evaluate("document.body.dataset.theme") == "dark"
    page.reload()
    assert page.evaluate("document.body.dataset.theme") == "dark"  # choix mémorisé
    page.click("#themeBtn")
    assert page.get_attribute("#themeBtn", "data-mode") == "auto"
    page.click("#langs button[data-lang='en']")
    assert page.get_attribute("#langs button[data-lang='en']", "aria-pressed") == "true"
    assert page.get_attribute("html", "lang") == "en"
    assert page.errors == []


@pytest.mark.parametrize("when,theme", [("2026-10-05T10:00:00", "light"), ("2026-10-05T20:30:00", "dark"), ("2026-10-06T04:00:00", "dark")])
def test_auto_theme_follows_time_of_day(page, base_url, when, theme):
    import datetime

    page.clock.install(time=datetime.datetime.fromisoformat(when))
    page.goto(base_url + "/")
    assert page.evaluate("document.body.dataset.theme") == theme
    page.goto(base_url + "/visiter-goree")
    assert page.evaluate("document.documentElement.dataset.theme") == theme


@pytest.mark.parametrize("heure,avant,apres", [(5, "dark", "light"), (17, "light", "dark")])
def test_accueil_change_de_theme_a_heure_fixe(page, base_url, heure, avant, apres):
    import datetime

    page.set_viewport_size({"width": 390, "height": 844})
    page.clock.install(time=datetime.datetime(2026, 10, 5, heure, 59, 30))
    page.goto(base_url + "/")
    page.locator("#heroInput").fill("Mon trajet")
    assert page.get_attribute("body", "data-theme") == avant
    page.clock.fast_forward(31000)
    assert page.get_attribute("body", "data-theme") == page.get_attribute("html", "data-theme") == apres
    assert page.locator("#heroInput").input_value() == "Mon trajet"
    for cible in (".savane", ".escale-cover", "#autresEscales button:first-child"):
        image = page.locator(cible).evaluate("el => getComputedStyle(el).backgroundImage")
        assert ".webp" in image and ("-nuit.webp" in image) == (apres == "dark")
    assert not page.errors


def test_le_choix_manuel_expire_au_retour_sur_accueil(page, base_url):
    import datetime

    page.clock.install(time=datetime.datetime(2026, 10, 5, 17, 50))
    page.goto(base_url + "/")
    page.locator("#themeBtn").click()
    page.reload()
    assert page.get_attribute("body", "data-theme-mode") == "light"
    page.clock.set_system_time(datetime.datetime(2026, 10, 5, 19, 0))
    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    assert page.get_attribute("#themeBtn", "data-mode") == "auto"
    assert page.get_attribute("body", "data-theme") == "dark"
    page.reload()
    assert page.get_attribute("body", "data-theme") == "dark"
    assert not page.errors


def test_old_saved_theme_no_longer_blocks_auto_mode(page, base_url):
    import datetime

    # Avant, un simple clic enregistrait « light » et figeait le thème.
    page.add_init_script("if(!localStorage.getItem('teranga-theme-v'))localStorage.setItem('teranga-theme','light')")
    page.clock.install(time=datetime.datetime.fromisoformat("2026-10-05T21:00:00"))
    page.goto(base_url + "/")
    assert page.get_attribute("#themeBtn", "data-mode") == "auto"
    assert page.evaluate("document.body.dataset.theme") == "dark"
    page.click("#themeBtn")
    page.reload()
    assert page.get_attribute("#themeBtn", "data-mode") == "light"  # un nouveau choix est gardé
    assert page.errors == []


def test_festive_touch_on_independence_day(page, base_url):
    import datetime

    page.clock.install(time=datetime.datetime(2027, 4, 4, 11, 0))
    page.goto(base_url + "/")
    assert page.evaluate("document.body.dataset.fete") == "independance"
    assert "Indépendance" in page.text_content("#feteBanner")
    page.goto(base_url + "/?fete=tabaski")
    assert page.evaluate("document.body.dataset.fete") == "tabaski"


# Les mesures se font sur la mise en page finale : pendant l'animation d'entrée (PR #566), un déplacement en cours
# donne des tailles comme 43,99999 px au lieu de 44 (CI du 1er novembre 2026). On attend la fin des animations.
ANIMATIONS_FINIES = """() => document.getAnimations().filter((a) => a.effect && a.effect.getComputedTiming().iterations !== Infinity)
  .every((a) => a.playState === 'finished')"""

JOJ_CARD = """() => {
  const card = document.getElementById('jojCard'), cta = card.querySelector('.joj-cta'), input = document.getElementById('heroInput');
  const box = card.getBoundingClientRect();
  return {href: card.getAttribute('href'), label: card.getAttribute('aria-label') || '', text: card.textContent,
          day: document.getElementById('jojDay').textContent, bg: getComputedStyle(card).backgroundImage,
          height: box.height, cta: cta.getBoundingClientRect().height, ctaWidth: cta.getBoundingClientRect().width,
          scene: document.querySelector('.hero-scene').getBoundingClientRect().height,
          flag: document.querySelector('.hero-signature').getBoundingClientRect().height,
          banner: document.getElementById('feteBanner').getBoundingClientRect().height,
          input: input.getBoundingClientRect().bottom, stage: document.getElementById('stage').getBoundingClientRect().bottom,
          scrollWidth: document.documentElement.scrollWidth};
}"""


@pytest.mark.parametrize("hour", [11, 21])
def test_youth_olympic_games_card_leads_to_the_guide(page, base_url, hour):
    """JOJ Dakar 2026 (31 octobre – 13 novembre). Retour du propriétaire du 1er novembre 2026 sur l'accueil JOJ
    (« ça fait un peu sombre et vide ») : sur téléphone, une carte de fête (vert du Sénégal, confettis, sans emblème
    olympique) remplace la scène, le drapeau seul et le petit bandeau. Elle dit quel jour des Jeux on est, nomme les
    trois sites et mène au guide /joj-dakar-2026 ; zone tactile d'au moins 44 px, de jour comme de nuit."""
    import datetime

    page.set_viewport_size({"width": 390, "height": 844})
    page.clock.install(time=datetime.datetime(2026, 11, 2, hour, 0))
    page.goto(base_url + "/")
    assert page.evaluate("document.body.dataset.fete") == "joj"
    page.wait_for_function(ANIMATIONS_FINIES, timeout=5000)
    card = page.evaluate(JOJ_CARD)
    assert card["href"] == "/joj-dakar-2026" and "JOJ" in card["label"], card
    assert "Dakar 2026" in card["text"] and "Diamniadio" in card["text"] and "Saly" in card["text"], card
    assert card["day"] == "Jour 3 sur 14", card  # 2 novembre : troisième jour des Jeux
    assert "radial-gradient" in card["bg"] and card["cta"] >= 44, card
    assert card["scene"] == 0 and card["flag"] == 0 and card["banner"] == 0, card  # plus de drapeau seul ni de bandeau
    assert card["input"] <= card["stage"], card  # la question reste dans le premier écran
    assert card["scrollWidth"] <= 390, card  # aucun défilement horizontal
    page.click("#jojCard")
    page.wait_for_url("**/joj-dakar-2026")
    assert page.errors == []


@pytest.mark.parametrize("hour", [11, 21])
@pytest.mark.parametrize("size", [(390, 664), (360, 560)])
def test_games_card_stays_compact_on_a_low_phone_screen(page, base_url, hour, size):
    """iPhone avec les barres de Safari (captures du propriétaire du 1er novembre 2026) : la carte JOJ tient sur une
    ligne (« Dakar 2026 », le jour, une flèche vers le guide) pour garder la question dans le premier écran."""
    import datetime

    page.set_viewport_size({"width": size[0], "height": size[1]})
    page.clock.install(time=datetime.datetime(2026, 11, 2, hour, 0))
    page.goto(base_url + "/")
    page.wait_for_function(ANIMATIONS_FINIES, timeout=5000)
    card = page.evaluate(JOJ_CARD)
    assert card["scene"] == 0 and 44 <= card["height"] <= 80, card
    assert card["cta"] >= 44 and card["ctaWidth"] >= 44, card
    assert card["input"] <= card["stage"], card  # la question reste dans le premier écran
    assert card["scrollWidth"] <= size[0], card
    assert page.errors == []


def test_games_card_speaks_english(page, base_url):
    import datetime

    page.set_viewport_size({"width": 390, "height": 844})
    page.clock.install(time=datetime.datetime(2026, 11, 13, 11, 0))
    page.goto(base_url + "/")
    page.click("[data-lang='en']")
    card = page.evaluate(JOJ_CARD)
    assert card["day"] == "Day 14 of 14" and "Youth Olympic Games" in card["text"], card
    assert page.errors == []


def test_on_a_computer_the_festive_scene_stays_with_the_card(page, base_url):
    import datetime

    page.set_viewport_size({"width": 1280, "height": 800})
    page.clock.install(time=datetime.datetime(2026, 11, 2, 21, 0))
    page.goto(base_url + "/")
    decor = page.evaluate("""() => {
      const sky = document.querySelector('.scene-sky');
      return {bg: getComputedStyle(sky).backgroundImage, title: getComputedStyle(sky, '::before').content,
              visible: sky.getBoundingClientRect().height > 0};
    }""")
    assert decor["visible"] and "radial-gradient" in decor["bg"] and "JOJ 2026" in decor["title"], decor
    assert page.is_visible("#jojCard")
    assert page.errors == []


def test_no_games_card_after_the_closing_day(page, base_url):
    import datetime

    page.clock.install(time=datetime.datetime(2026, 11, 14, 11, 0))
    page.goto(base_url + "/")
    assert page.evaluate("document.body.dataset.fete || ''") == ""
    assert not page.is_visible("#feteBanner") and not page.is_visible("#jojCard")


def test_games_card_is_still_there_on_the_last_evening(page, base_url):
    """13 novembre 23 h 59 : dernier jour des Jeux, inclus (ticket des événements expirés)."""
    import datetime

    page.clock.install(time=datetime.datetime(2026, 11, 13, 23, 59))
    page.goto(base_url + "/")
    assert page.evaluate("document.body.dataset.fete") == "joj"
    assert page.is_visible("#jojCard") and page.text_content("#jojDay") == "Jour 14 sur 14"
    assert page.errors == []


@pytest.mark.parametrize("timezone", ["Africa/Dakar", "Europe/Paris", "America/New_York"])
def test_after_the_games_the_card_is_not_even_in_the_page(browser, base_url, timezone):
    """22 novembre 2026 (jour de l'audit) : ni carte, ni texte des Jeux dans la page, pour un visiteur de Dakar, de
    la diaspora en France ou aux États-Unis. Le guide reste joignable par son adresse."""
    import datetime

    context = browser.new_context(locale="fr-FR", timezone_id=timezone, service_workers="block",
                                  viewport={"width": 390, "height": 844})
    context.route(lambda url: not url.startswith(base_url), lambda route: route.abort())
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.clock.install(time=datetime.datetime(2026, 11, 22, 10, 0))
    page.goto(base_url + "/")
    page.locator("#heroInput").wait_for(timeout=5000)
    assert page.evaluate("document.body.dataset.fete || ''") == ""
    assert page.locator("#jojCard").count() == 0
    texte = page.evaluate("document.body.innerText")
    assert "Jeux Olympiques" not in texte and "JOJ" not in texte, texte[:300]
    assert errors == []
    context.close()


@pytest.mark.parametrize("fete,symbol,hour", [("korite", "☪", 11), ("tabaski", "🐑", 21), ("magal", "🕌", 11)])
def test_religious_festivals_have_their_own_decor_day_and_night(page, base_url, fete, symbol, hour):
    import datetime

    page.clock.install(time=datetime.datetime(2026, 10, 5, hour, 0))
    page.goto(base_url + f"/?fete={fete}")
    decor = page.evaluate("""() => {
      const el = document.querySelector('.hero-signature');
      return {bg: getComputedStyle(el).backgroundImage, height: el.getBoundingClientRect().height,
              symbol: getComputedStyle(el, '::after').content};
    }""")
    assert "gradient" in decor["bg"] and decor["height"] >= 40
    assert symbol in decor["symbol"]
    assert page.is_visible("#feteBanner")
    assert page.errors == []


def test_project_plan_is_built_inside_the_chat(page, base_url):
    page.route(f"{base_url}/chat", lambda r: r.fulfill(
        body=stream({"d": "Bonne idée : commence petit."}, {"ux": {"intent": "project", "mode": "action"}}),
        content_type="application/x-ndjson"))
    calls = []

    def plan(route):
        calls.append(1)
        if len(calls) == 1:
            route.abort()
        else:
            route.fulfill(json={"project": {"name": "Jus de bissap", "city": "Thiès", "category": "food",
                                            "next_action": "Faire goûter 20 personnes",
                                            "steps": [{"title": "Tester", "action": "Vendre 10 bouteilles"}]}})

    page.route(f"{base_url}/api/projects/plan", plan)
    page.goto(base_url + "/")
    assert page.locator("#journeyStrip button[data-journey='project']").count() == 0
    ask(page, "Je veux vendre du jus de bissap à Thiès")
    offer = page.locator(".project-offer-btn")
    offer.wait_for(timeout=5000)
    offer.click()
    page.locator(".project-offer .project-error", has_text="Service indisponible").wait_for(timeout=5000)
    assert offer.is_enabled()
    offer.click()
    page.locator(".project-offer-result", has_text="Faire goûter 20 personnes").wait_for(timeout=5000)
    assert page.locator(".project-offer-result a[href^='/opportunities']").count() == 1
    assert page.errors == []


def _fill_planner(page):
    page.fill("input[name='arrival']", "2026-12-01")
    page.fill("input[name='departure']", "2026-12-02")
    for _ in range(4):
        page.locator("section.step.active [data-next]").click()
    page.locator("section.step.active button[type='submit']").click()


PLAN = {
    "plan": {
        "summary": "Deux jours à Kaolack.",
        "days": [
            {"day": 1, "title": "Arrivée", "region": "Kaolack", "morning": "Marché central", "afternoon": "Repos", "evening": "Dîner", "transport": "Taxi"},
            {"day": 2, "title": "Saloum", "region": "Kaolack", "morning": "Pirogue", "afternoon": "Plage", "evening": "Retour", "transport": "Bus"},
        ],
        "practical_notes": [],
    },
    "map_html": "",
}


def test_trip_planner_generates_plan(page, base_url):
    page.route(f"{base_url}/api/trip-planner", lambda r: r.fulfill(json=PLAN))
    page.goto(base_url + "/trip-planner")
    _fill_planner(page)
    page.locator("#result", has_text="Marché central").wait_for(timeout=5000)
    assert page.errors == []


def test_trip_planner_error_releases_button(page, base_url):
    page.route(f"{base_url}/api/trip-planner", lambda r: r.fulfill(status=503, json={"error": "Service momentanément indisponible."}))
    page.goto(base_url + "/trip-planner")
    _fill_planner(page)
    page.locator("#status", has_text="indisponible").wait_for(timeout=5000)
    assert page.locator("section.step.active button[type='submit']").is_enabled()


def test_share_button_copies_link(page, base_url):
    page.goto(base_url + "/visiter-goree")
    page.evaluate("delete Navigator.prototype.share")
    page.click("#share-page")
    page.locator("#share-page", has_text="Lien copié").wait_for(timeout=3000)
    assert page.evaluate("navigator.clipboard.readText()").endswith("/visiter-goree")


def test_trip_planner_copy_link_button(page, base_url):
    page.route(f"{base_url}/api/trip-planner", lambda r: r.fulfill(json=PLAN))
    page.goto(base_url + "/trip-planner")
    _fill_planner(page)
    page.locator("#result", has_text="Marché central").wait_for(timeout=5000)
    page.click("#copy")
    assert "#trip=" in page.evaluate("navigator.clipboard.readText()")


def test_trip_planner_reads_streamed_plan(page, base_url):
    body = stream({"progress": {"day": 0, "total": 2}}, {"progress": {"day": 1, "total": 2}}, {"result": PLAN})
    seen = {}

    def handler(route):
        seen["stream"] = route.request.headers.get("x-teranga-stream")
        route.fulfill(body=body, content_type="application/x-ndjson")

    page.route(f"{base_url}/api/trip-planner", handler)
    page.goto(base_url + "/trip-planner")
    _fill_planner(page)
    page.locator("#result", has_text="Pirogue").wait_for(timeout=5000)
    assert seen["stream"] == "1"
    assert page.errors == []


def test_trip_planner_retries_once_when_the_stream_is_cut(page, base_url):
    # Redémarrage du serveur pendant la génération : le flux s'arrête sans résultat.
    calls = []

    def handler(route):
        calls.append(1)
        if len(calls) == 1:
            route.fulfill(body=stream({"progress": {"day": 0, "total": 2}}), content_type="application/x-ndjson")
        else:
            route.fulfill(body=stream({"result": PLAN}), content_type="application/x-ndjson")

    page.route(f"{base_url}/api/trip-planner", handler)
    page.goto(base_url + "/trip-planner")
    _fill_planner(page)
    page.locator("#result", has_text="Pirogue").wait_for(timeout=8000)
    assert len(calls) == 2
    assert page.errors == []


def test_trip_planner_does_not_retry_a_real_server_error(page, base_url):
    calls = []

    def handler(route):
        calls.append(1)
        route.fulfill(body=stream({"error": "La génération a pris trop de temps.", "status": 504}), content_type="application/x-ndjson")

    page.route(f"{base_url}/api/trip-planner", handler)
    page.goto(base_url + "/trip-planner")
    _fill_planner(page)
    page.locator("#status", has_text="trop de temps").wait_for(timeout=5000)
    page.wait_for_timeout(3000)
    assert len(calls) == 1


def test_trip_planner_stream_error_is_shown(page, base_url):
    body = stream({"progress": {"day": 0, "total": 2}}, {"error": "La génération a pris trop de temps.", "status": 504})
    page.route(f"{base_url}/api/trip-planner", lambda r: r.fulfill(body=body, content_type="application/x-ndjson"))
    page.goto(base_url + "/trip-planner")
    _fill_planner(page)
    page.locator("#status", has_text="trop de temps").wait_for(timeout=5000)
    assert page.locator("section.step.active button[type='submit']").is_enabled()


def test_report_button_sends_question_and_answer(page, base_url):
    page.route(f"{base_url}/chat", lambda r: r.fulfill(body=stream({"d": "Réponse à signaler."}), content_type="application/x-ndjson"))
    sent = {}

    def report(route):
        sent.update(json.loads(route.request.post_data))
        route.fulfill(json={"ok": True})

    page.route(f"{base_url}/api/report", report)
    page.on("dialog", lambda dialog: dialog.accept())
    page.goto(base_url + "/")
    ask(page, "Question test")
    page.get_by_text("Réponse à signaler.").wait_for(timeout=5000)
    page.locator(".acts button.report").first.click()
    page.locator(".acts button.report", has_text="Signalé").wait_for(timeout=5000)
    assert sent == {"question": "Question test", "reply": "Réponse à signaler.", "reason": "inappropriate"}


def test_offline_mode_keeps_visited_guides_and_explains_chat(browser):
    import threading

    from werkzeug.serving import make_server

    from app import app

    # Serveur propre au test : on l'arrête pour couper vraiment le réseau
    # (le mode hors ligne simulé de Playwright n'atteint pas le service worker).
    server = make_server("127.0.0.1", 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    context = browser.new_context(service_workers="allow")
    context.route(lambda url: not url.startswith(base), lambda route: route.abort())
    page = context.new_page()
    try:
        page.goto(base + "/")
        page.evaluate("navigator.serviceWorker.ready.then(() => true)")
        page.reload()  # la page est maintenant contrôlée par le service worker
        for path in ("/lieux/goree", "/visiter-goree", "/"):
            page.goto(base + path)
        page.wait_for_timeout(300)
        server.shutdown()
        server.server_close()
        context.set_offline(True)
        page.goto(base + "/lieux/goree")
        assert "Gorée" in page.title()
        page.goto(base + "/une-page-jamais-vue")
        assert "Hors ligne" in page.title()
        page.locator("#offline-pages a", has_text="Gorée").first.wait_for(timeout=5000)
        page.goto(base + "/")
        page.fill("#input", "Bonjour")
        page.click("#send")
        page.get_by_text("Tu es hors ligne").wait_for(timeout=5000)
        assert page.locator("#messages a[href='/offline']").count() == 1
    finally:
        context.close()


def test_chat_shows_partner_booking_links_and_drops_foreign_ones(page, base_url):
    places = [{"id": "goree", "name": "Île de Gorée", "book": [
        {"label": "🏨 Hôtels à Dakar", "href": "/go/hotels?q=Dakar&from=goree"},
        {"label": "piège", "href": "https://evil.example/"},
    ]}]
    page.route(f"{base_url}/chat", lambda r: r.fulfill(body=stream({"d": "Gorée est une île."}, {"places": places}), content_type="application/x-ndjson"))
    page.goto(base_url + "/")
    ask(page, "Parle-moi de Gorée")
    link = page.get_by_text("🏨 Hôtels à Dakar")
    link.wait_for(timeout=5000)
    assert link.get_attribute("rel") == "sponsored nofollow"
    assert "commission" in link.get_attribute("title")
    assert page.get_by_text("piège").count() == 0
    assert page.errors == []


def test_chat_retries_once_after_a_network_cut(page, base_url):
    calls = []

    def handler(route):
        calls.append(1)
        if len(calls) == 1:
            route.abort("connectionreset")
        else:
            route.fulfill(body=stream({"d": "Réponse après coupure."}), content_type="application/x-ndjson")

    page.route(f"{base_url}/chat", handler)
    page.goto(base_url + "/")
    ask(page, "Bonjour")
    page.get_by_text("Réponse après coupure.").wait_for(timeout=8000)
    assert len(calls) == 2
    assert page.errors == []


def test_explorer_gallery_retries_after_a_rate_limit(page, base_url):
    import urllib.parse

    seen = {}

    def handler(route):
        query = urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query).get("query", [""])[0]
        seen[query] = seen.get(query, 0) + 1
        if seen[query] == 1:
            route.fulfill(status=429, headers={"Retry-After": "1"}, body='{"error":"Trop de demandes"}', content_type="application/json")
        else:
            route.fulfill(body='{"images":[{"url":"https://upload.wikimedia.org/x.jpg","display_url":"/icon-192.png","alt":"Gorée"}]}', content_type="application/json")

    page.route(f"{base_url}/explorer-image**", handler)
    page.goto(base_url + "/explorer")
    first = page.locator(".gallery").first
    first.locator("img").first.wait_for(timeout=8000)
    assert "empty" not in (first.get_attribute("class") or "")
    assert max(seen.values()) == 2
    assert page.errors == []


def test_answer_photos_and_url_language_survive_a_reload(page, base_url):
    image = {"url": "https://upload.wikimedia.org/g.jpg", "display_url": "/static/icon.svg", "title": "Gorée"}
    page.route(f"{base_url}/chat", lambda r: r.fulfill(
        body=stream({"d": "Gorée est une île."}, {"img": [image]}), content_type="application/x-ndjson"))
    page.goto(base_url + "/")
    ask(page, "Parle-moi de Gorée")
    page.get_by_text("Gorée est une île.").wait_for(timeout=5000)
    page.wait_for_timeout(400)  # enregistrement différé de l'historique
    page.reload()
    page.get_by_text("Gorée est une île.").wait_for(timeout=5000)
    # La galerie de la réponse est encore là après le rechargement.
    assert page.locator(".city-gallery").count() >= 1
    # Un lien ?lang=en l'emporte sur la langue de la conversation enregistrée.
    page.goto(base_url + "/?lang=en")
    page.wait_for_timeout(300)
    assert page.evaluate("document.documentElement.lang") == "en"
    assert page.errors == []


def test_partner_request_form_sends_and_confirms(page, base_url):
    # Le serveur de test n'accepte pas l'origine 127.0.0.1 : la réponse est simulée,
    # la validation côté serveur est couverte par tests/test_partner_requests.py.
    sent = []

    def fulfill(route):
        sent.append(route.request.post_data_json)
        assert route.request.headers.get("x-csrf-token")
        route.fulfill(json={"ok": True})

    page.route(f"{base_url}/api/partner-request", fulfill)
    page.goto(f"{base_url}/offres-partenaires")
    page.fill("input[name=name]", "Campement Essai")
    page.select_option("select[name=kind]", "guide")
    page.fill("input[name=city]", "Ndangane")
    page.fill("input[name=contact]", "+221 77 123 45 67")
    page.click("#partner-form button[type=submit]")
    page.wait_for_selector("#partner-form-status:has-text('Merci')", timeout=5000)
    assert page.input_value("input[name=name]") == ""
    assert sent and sent[0]["kind"] == "guide" and sent[0]["city"] == "Ndangane" and sent[0]["website"] == ""


def test_mobile_home_question_box_and_chips_start_the_chat(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    answers = iter(["Prenez la chaloupe à la gare maritime.", "Il fait beau à Dakar."])
    page.route(f"{base_url}/chat", lambda r: r.fulfill(body=stream({"d": next(answers)}), content_type="application/x-ndjson"))
    page.goto(base_url + "/")
    # Avant la conversation : un seul champ de question, en haut ; la barre du bas est cachée.
    assert page.is_visible("#heroInput") and not page.is_visible("#input")
    page.fill("#heroInput", "Comment aller à Gorée ?")
    page.click("#heroSend")
    page.get_by_text("Prenez la chaloupe à la gare maritime.").wait_for(timeout=5000)
    # La conversation continue avec la barre du bas.
    assert page.is_visible("#input")
    page.fill("#input", "Et la météo ?")
    page.click("#send")
    page.get_by_text("Il fait beau à Dakar.").wait_for(timeout=5000)
    assert page.errors == []


def test_mobile_home_suggestion_chip_asks_the_question(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.route(f"{base_url}/chat", lambda r: r.fulfill(body=stream({"d": "Réponse à la suggestion."}), content_type="application/x-ndjson"))
    page.goto(base_url + "/")
    # Accueil V5 : le thème ouvre ses questions fréquentes, la première est la question qu'il posait avant.
    page.locator("#heroChips button").first.click()
    page.locator("#themeQsList button").first.click()
    page.get_by_text("Réponse à la suggestion.").wait_for(timeout=5000)
    assert page.errors == []



def test_mobile_prefilled_question_lands_in_the_visible_box(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/?q=Parle-moi%20de%20Gor%C3%A9e")
    assert page.input_value("#heroInput") == "Parle-moi de Gorée"
    assert page.errors == []


def test_trip_planner_date_fields_fit_on_a_phone(page, base_url):
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base_url + "/trip-planner")
    assert page.is_visible("text=Choisir une date")
    box = page.evaluate("(() => { const i = document.querySelector('input[name=arrival]'); const c = i.closest('form'); return [i.getBoundingClientRect().right, c.getBoundingClientRect().right]; })()")
    assert box[0] <= box[1] + 1
    page.fill("input[name=arrival]", "2026-11-10")
    assert page.evaluate("document.querySelector('input[name=departure]').min") == "2026-11-10"
    assert not page.is_visible(".date-wrap.has-value .date-hint")


def test_shared_link_restores_long_trip_with_unknown_region(page, base_url):
    """Un voyage de 20 jours partagé s'affiche en entier, même avec une région hors liste."""
    import base64

    days = [{"day": n, "title": f"Étape {n}", "region": "Dakar" if n % 2 else "Langue de Barbarie",
             "morning": "Marché", "afternoon": "Plage", "evening": "Dîner", "transport": "Taxi"} for n in range(1, 21)]
    payload = {"arrival": "2026-11-01", "departure": "2026-11-21", "adults": 2, "children": 0,
               "edited_plan": {"summary": "Long séjour", "days": days, "practical_notes": []}}
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    page.goto(f"{base_url}/trip-planner#trip={encoded}")
    page.wait_for_selector(".day-card")
    assert page.locator(".day-card").count() == 20
    assert "Étape 20" in page.locator("#result").inner_text()
    assert page.errors == []

def _shared_trip_url(base_url):
    import base64

    days = [{"day": n, "title": f"Étape {n}", "region": "Dakar", "morning": "Gorée",
             "afternoon": "Plage", "evening": "Dîner", "transport": "Taxi"} for n in range(1, 4)]
    payload = {"arrival": "2026-11-01", "departure": "2026-11-04", "adults": 2, "children": 0,
               "edited_plan": {"summary": "Trois jours à Dakar", "days": days, "practical_notes": []}}
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"{base_url}/trip-planner#trip={encoded}"


def test_trip_pdf_button_prints_only_the_itinerary(page, base_url):
    page.goto(_shared_trip_url(base_url))
    page.wait_for_selector(".day-card")
    # Sans le « ; true » final, Playwright appellerait la fonction renvoyée par l'expression.
    page.evaluate("window.__printed = 0; window.print = () => { window.__printed += 1; }; true")
    page.click("#trip-pdf")
    assert page.evaluate("window.__printed") == 1
    page.emulate_media(media="print")
    assert page.is_visible(".day-card")
    assert page.is_visible(".print-only")
    for hidden in ("#planner", "#trip-pdf", "#copy", "#editor-actions", ".day-edit", "header", "footer"):
        assert not page.is_visible(hidden), hidden
    page.emulate_media(media="screen")
    assert not page.is_visible(".print-only")
    assert page.errors == []


def test_trip_share_button_uses_the_phone_share_sheet(page, base_url):
    page.goto(_shared_trip_url(base_url))
    page.wait_for_selector(".day-card")
    page.evaluate("window.__shared = null; navigator.share = async d => { window.__shared = d; }; true")
    page.click("#copy")
    page.wait_for_function("window.__shared !== null")
    assert "#trip=" in page.evaluate("window.__shared.url")
    assert page.errors == []


def test_trip_share_button_copies_without_share_sheet(page, base_url):
    page.goto(_shared_trip_url(base_url))
    page.wait_for_selector(".day-card")
    page.evaluate("delete Navigator.prototype.share")
    page.click("#copy")
    page.locator("#copy", has_text="Lien copié").wait_for(timeout=3000)
    assert "#trip=" in page.evaluate("navigator.clipboard.readText()")
    assert page.errors == []


@pytest.mark.parametrize(
    "audience,expected_suggestion",
    [
        ("tourist", "Visite guidée"),
        ("resident", "Vie quotidienne"),
        ("diaspora", "Préparer mon retour"),
        ("merchant", "Prix & marge"),
    ],
)
def test_home_audience_profiles_respond_and_persist(page, base_url, audience, expected_suggestion):
    page.goto(base_url + "/")
    button = page.locator(f'.audience-btn[data-audience="{audience}"]')
    button.click()

    assert button.get_attribute("aria-pressed") == "true"
    assert "on" in (button.get_attribute("class") or "").split()
    page.locator("#heroChips button", has_text=expected_suggestion).wait_for(timeout=3000)
    assert page.errors == []

    page.reload()
    selected = page.locator(f'.audience-btn[data-audience="{audience}"]')
    assert selected.get_attribute("aria-pressed") == "true"
    assert "on" in (selected.get_attribute("class") or "").split()
    page.locator("#heroChips button", has_text=expected_suggestion).wait_for(timeout=3000)
    assert page.errors == []



def test_trip_date_error_shows_a_plain_apostrophe(page, base_url):
    """Voyage trop long : « jusqu'à » s'affiche tel quel, pas « jusqu&#x27;à ».

    Jusqu'au 24 novembre 2026, ce test vérifiait « d'arrivée » (départ avant l'arrivée) ; la page dit désormais
    départ et retour (tests/e2e/test_planificateur_dates.py) et ce message n'a plus d'apostrophe."""
    page.goto(base_url + "/trip-planner")
    page.fill("input[name=arrival]", "2026-11-10")
    page.fill("input[name=departure]", "2027-03-10")
    page.click("[data-next]")
    text = page.locator("#status").inner_text()
    assert text == "Le planificateur prépare jusqu'à 90 jours d'activités.", text
    assert page.errors == []
