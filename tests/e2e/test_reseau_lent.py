"""Réseau lent mais pas coupé : une page déjà visitée s'affiche depuis la copie gardée (proposition 1, 29/11/2026).

Avant, le service worker attendait le réseau sans limite : sur une connexion mobile qui traîne, l'appli restait sur un
écran blanc alors que la page était gardée. Maintenant, après 4,5 s sans réponse, la copie s'affiche ; la réponse du
réseau, quand elle arrive, met la copie à jour pour la prochaine fois.

Serveur propre au test (comme test_clicks.py, hors ligne) : il retarde une page à la demande. Aucun réseau extérieur.
"""

import threading
import time


def _serveur(lent):
    from werkzeug.serving import make_server

    from app import app

    def application(environ, start_response):
        if lent.is_set() and environ.get("PATH_INFO") == "/lieux/goree":
            time.sleep(10)  # réseau mobile qui traîne
        return app(environ, start_response)

    server = make_server("127.0.0.1", 0, application, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


def _controle_par_le_service_worker(context, base):
    page = context.new_page()
    page.goto(base + "/")
    page.evaluate("navigator.serviceWorker.ready.then(() => true)")
    page.reload()  # la page est maintenant contrôlée par le service worker
    return page


def test_page_deja_visitee_s_affiche_depuis_la_copie_si_le_reseau_traine(browser):
    lent = threading.Event()
    server, base = _serveur(lent)
    context = browser.new_context(service_workers="allow")
    context.route(lambda url: not url.startswith(base), lambda route: route.abort())
    try:
        page = _controle_par_le_service_worker(context, base)
        page.goto(base + "/lieux/goree")  # visite : la page est gardée
        page.goto(base + "/")
        page.wait_for_timeout(300)
        lent.set()
        debut = time.monotonic()
        page.goto(base + "/lieux/goree", timeout=20000)
        duree = time.monotonic() - debut
        assert "Gorée" in page.title()
        assert duree < 8, f"la copie gardée aurait dû s'afficher vers 4,5 s, pas après {duree:.1f} s"
    finally:
        lent.clear()
        context.close()
        server.shutdown()
        server.server_close()


def test_sans_copie_on_attend_le_reseau_au_lieu_de_la_page_hors_ligne(browser):
    lent = threading.Event()
    server, base = _serveur(lent)
    context = browser.new_context(service_workers="allow")
    context.route(lambda url: not url.startswith(base), lambda route: route.abort())
    try:
        page = _controle_par_le_service_worker(context, base)
        lent.set()
        page.goto(base + "/lieux/goree", timeout=25000)  # jamais visitée : pas de copie
        assert "Gorée" in page.title()  # la vraie page, pas « Hors ligne »
    finally:
        lent.clear()
        context.close()
        server.shutdown()
        server.server_close()
