"""Savoir combien de visiteurs arrivent de Google, de ChatGPT ou d'un autre site (demande du propriétaire du
3 décembre 2026 : « plus de visiteurs, plus de visibilité » ; sans ce chiffre, on ne sait pas ce qui marche).

Comme les liens marqués (tests/test_liens_marques.py) : compté sur le site lui-même, sans cookie, sans outil
extérieur, sans adresse IP. Seule la provenance est gardée, et un site inconnu compte « autre-site » sans son nom.
Les clics d'une page du site à l'autre ne comptent pas : seule l'arrivée sur le site compte.
"""

import os
import re

os.environ.setdefault("OPENAI_API_KEY", "test-key")

B = "https://teranga-ai.fr"
CLE = "un-mot-de-passe-solide-123"
IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148"
# Ce qu'un navigateur envoie quand on ouvre une page (lien suivi, adresse tapée), et pas pour un appel de script.
OUVERTURE = {"Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document"}


# Adresses 192.0.2.150 à 167 : réservées à ce fichier (les 203.0.113.15x servent déjà aux tests du chat, dont les
# requêtes épuisent leurs limites et faisaient manquer une arrivée quand la suite tourne entière).


def _client():
    from app import app

    return app.test_client()


def _stats(client, ip):
    return client.post("/stats-partenaires", data={"cle": CLE}, base_url=B,
                       environ_base={"REMOTE_ADDR": ip}).get_data(as_text=True)


def _arrivees(page, provenance):
    """Arrivées comptées pour cette provenance ce mois-ci (0 sans ligne) : le compteur est partagé par la suite."""
    trouve = re.search(rf"<td>Arrivées depuis un autre site</td><td>{provenance}</td><td>(\d+)</td>", page)
    return int(trouve.group(1)) if trouve else 0


def _total_arrivees(page):
    return sum(int(n) for n in re.findall(r"<td>Arrivées depuis un autre site</td><td>[^<]*</td><td>(\d+)</td>", page))


def _ouvre(client, chemin, ip, venant_de, agent=IPHONE, entetes=OUVERTURE):
    headers = {"User-Agent": agent, **entetes}
    if venant_de:
        headers["Referer"] = venant_de
    return client.get(chemin, base_url=B, headers=headers, environ_base={"REMOTE_ADDR": ip})


def test_une_arrivee_depuis_un_moteur_ou_un_assistant_est_comptee_par_provenance(monkeypatch):
    monkeypatch.setenv("STATS_TOKEN", CLE)
    client = _client()
    avant = _stats(client, "192.0.2.150")
    assert _ouvre(client, "/lieux/mbacke", "192.0.2.151", "https://www.google.com/").status_code == 200
    assert _ouvre(client, "/", "192.0.2.152", "https://www.google.sn/").status_code == 200
    assert _ouvre(client, "/lieux", "192.0.2.153", "https://chatgpt.com/").status_code == 200
    assert _ouvre(client, "/", "192.0.2.154", "https://www.bing.com/search?q=teranga").status_code == 200
    apres = _stats(client, "192.0.2.150")
    assert _arrivees(apres, "google") - _arrivees(avant, "google") == 2
    assert _arrivees(apres, "chatgpt") - _arrivees(avant, "chatgpt") == 1
    assert _arrivees(apres, "bing") - _arrivees(avant, "bing") == 1


def test_un_site_inconnu_compte_autre_site_sans_garder_son_nom(monkeypatch):
    monkeypatch.setenv("STATS_TOKEN", CLE)
    client = _client()
    avant = _arrivees(_stats(client, "192.0.2.155"), "autre-site")
    _ouvre(client, "/", "192.0.2.156", "https://blog-voyage-exemple.test/article-senegal")
    page = _stats(client, "192.0.2.155")
    assert _arrivees(page, "autre-site") == avant + 1
    assert "blog-voyage-exemple" not in page


def test_passer_d_une_page_du_site_a_l_autre_ne_compte_pas(monkeypatch):
    monkeypatch.setenv("STATS_TOKEN", CLE)
    client = _client()
    avant = _total_arrivees(_stats(client, "192.0.2.157"))
    _ouvre(client, "/lieux", "192.0.2.158", "https://teranga-ai.fr/")
    _ouvre(client, "/cv", "192.0.2.158", "https://www.teranga-ai.fr/lieux")
    _ouvre(client, "/", "192.0.2.158", "")  # adresse tapée ou appli : provenance inconnue, pas comptée ici
    assert _total_arrivees(_stats(client, "192.0.2.157")) == avant


def test_seule_l_ouverture_d_une_page_par_un_vrai_navigateur_compte(monkeypatch):
    monkeypatch.setenv("STATS_TOKEN", CLE)
    client = _client()
    avant = _total_arrivees(_stats(client, "192.0.2.159"))
    # Appel de script (pas l'ouverture d'une page), robot de Google, aperçu de lien : aucun n'est un visiteur qui arrive.
    _ouvre(client, "/", "192.0.2.160", "https://www.google.com/", entetes={"Sec-Fetch-Mode": "cors", "Sec-Fetch-Dest": "empty"})
    _ouvre(client, "/", "192.0.2.160", "https://www.google.com/", entetes={})
    _ouvre(client, "/", "192.0.2.160", "https://www.google.com/",
           agent="Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)")
    _ouvre(client, "/", "192.0.2.160", "https://www.facebook.com/", agent="facebookexternalhit/1.1")
    assert _total_arrivees(_stats(client, "192.0.2.159")) == avant


def test_un_lien_marque_ne_compte_qu_une_fois_comme_reseau(monkeypatch):
    """Le lien de la bio TikTok marqué « utm_source=tiktok » est déjà compté en « Visites venues des réseaux » :
    il ne doit pas compter une seconde fois en arrivée."""
    monkeypatch.setenv("STATS_TOKEN", CLE)
    client = _client()
    avant = _total_arrivees(_stats(client, "192.0.2.161"))
    _ouvre(client, "/?utm_source=tiktok", "192.0.2.162", "https://www.tiktok.com/")
    assert _total_arrivees(_stats(client, "192.0.2.161")) == avant


def test_les_reseaux_sans_lien_marque_sont_reconnus(monkeypatch):
    monkeypatch.setenv("STATS_TOKEN", CLE)
    client = _client()
    avant = _stats(client, "192.0.2.163")
    # Facebook et Instagram renvoient par leur page de sortie « l. » ; l'appli Google sur Android par son paquet.
    _ouvre(client, "/", "192.0.2.164", "https://l.facebook.com/")
    _ouvre(client, "/", "192.0.2.165", "https://l.instagram.com/")
    _ouvre(client, "/", "192.0.2.166", "android-app://com.google.android.googlequicksearchbox/")
    # L'appli Teranga (TWA) n'est pas « un autre site » : elle a sa propre ligne.
    _ouvre(client, "/", "192.0.2.167", "android-app://fr.teranga_ai/")
    apres = _stats(client, "192.0.2.163")
    assert _arrivees(apres, "appli-android") - _arrivees(avant, "appli-android") == 1
    assert _arrivees(apres, "autre-site") == _arrivees(avant, "autre-site")
    assert _arrivees(apres, "facebook") - _arrivees(avant, "facebook") == 1
    assert _arrivees(apres, "instagram") - _arrivees(avant, "instagram") == 1
    assert _arrivees(apres, "google") - _arrivees(avant, "google") == 1
