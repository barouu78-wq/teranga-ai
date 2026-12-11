"""CSP sans 'unsafe-inline' pour les scripts, et liens de partage qui expirent (vrai navigateur).

Un script en ligne sans nonce serait bloqué en silence par le navigateur : chaque page principale est ouverte et
aucune violation de CSP ne doit apparaître dans la console. La page Explorer (dont le script est devenu un fichier
statique) doit encore charger ses photos, et un lien de partage trop ancien doit dire qu'il a expiré.
"""

import json

PAGES = ["/", "/explorer", "/lieux", "/lieux/goree", "/trip-planner", "/urgences", "/partage", "/cv"]


def violations(page, base_url, path):
    messages = []
    page.on("console", lambda msg: messages.append(msg.text))
    page.goto(base_url + path, wait_until="load")
    page.wait_for_timeout(300)
    return [m for m in messages if "Content Security Policy" in m]


def test_main_pages_run_without_csp_violation(page, base_url):
    page.route(f"{base_url}/explorer-image**", lambda r: r.fulfill(body=json.dumps({"images": []}), content_type="application/json"))
    for path in PAGES:
        assert violations(page, base_url, path) == [], path


def test_explorer_script_still_loads_the_galleries(page, base_url):
    demandes = []

    def images(route):
        demandes.append(route.request.url)
        route.fulfill(body=json.dumps({"images": []}), content_type="application/json")

    page.route(f"{base_url}/explorer-image**", images)
    page.goto(base_url + "/explorer", wait_until="load")
    for _ in range(50):
        if demandes and page.locator(".gallery.empty").count():
            break
        page.wait_for_timeout(100)
    assert demandes, "le script de l'Explorer n'a demandé aucune photo"
    assert page.locator(".gallery.empty").count() >= 1


def test_expired_share_link_says_so(page, base_url, monkeypatch):
    from app import app
    from services import shared_answers

    monkeypatch.setattr(shared_answers.time, "time", lambda: 1_000_000_000)
    token = shared_answers.sign_answer(app.config["SECRET_KEY"], "Prix du ferry ?", "Vieille réponse.")
    monkeypatch.undo()
    page.goto(f"{base_url}/partage#{token}", wait_until="load")
    message = page.locator("#shared p.muted")
    message.wait_for(timeout=5000)
    for _ in range(50):
        if "expiré" in message.first.inner_text():
            break
        page.wait_for_timeout(100)
    assert "a expiré" in message.first.inner_text()
    assert "Vieille réponse" not in page.locator("#shared").inner_text()
    assert page.locator("#shared a.cta").get_attribute("href") == "/"
