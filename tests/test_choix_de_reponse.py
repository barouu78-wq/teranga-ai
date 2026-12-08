"""Boutons de réponse tirés de la question finale de l'IA : un appui suffit pour continuer la conversation."""
import json
import os
from types import SimpleNamespace

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from services.reply_choices import reply_choices, ux_with_reply_choices


@pytest.mark.parametrize("reply, expected", [
    ("Dakar bouge beaucoup le soir.\nTu préfères une soirée tranquille au bord de la mer ou plutôt musique et sortie ?",
     ["Une soirée tranquille au bord de la mer", "Musique et sortie"]),
    ("Voici quelques idées. Vous cherchez un hôtel, une auberge ou une maison d'hôtes ?",
     ["Un hôtel", "Une auberge", "Une maison d'hôtes"]),
    ("Plusieurs options existent. Plutôt la plage ou la ville ?", ["La plage", "La ville"]),
    # Vu en production le 8 décembre 2026 : « Parler de quoi : un lieu à visiter » devenait le premier bouton.
    ("Tu veux parler de quoi : un lieu à visiter, un plat à goûter ou l'organisation de ton séjour ?",
     ["Un lieu à visiter", "Un plat à goûter", "L'organisation de ton séjour"]),
    # Une heure n'annonce pas une liste (relecture de la PR #757 : « 00 » devenait un bouton).
    ("Tu préfères partir à 9:00 ou partir après le déjeuner ?", ["Partir à 9:00", "Partir après le déjeuner"]),
    # Deux-points sans formule de choix : ils annoncent la liste (vu en production le 8 décembre 2026).
    ("Tu viens d'où à Dakar : du Plateau, des Almadies ou d'un peu plus loin ?",
     ["Du Plateau", "Des Almadies", "D'un peu plus loin"]),
    ("Gorée se visite en une demi-journée. Tu y vas en famille ou entre amis ?", None),
    ("Dakar has a lively nightlife. Would you prefer a quiet evening or live music?",
     ["A quiet evening", "Live music"]),
])
def test_question_finale_a_choix_devient_des_boutons(reply, expected):
    assert reply_choices(reply) == (expected or [])


@pytest.mark.parametrize("reply", [
    "",
    "Le bateau part de l'embarcadère de Dakar.",                       # pas de question
    "Tu préfères la plage ou la ville ? Je peux aussi te parler des musées.",  # la question n'est pas à la fin
    "Tu veux que je te donne les horaires ou les prix ?",              # « que je… » : pas un choix à appuyer
    "Tu préfères quoi ?",                                              # pas de « ou »
    "Dernière question : tu pars quand ou avec qui ?",                 # deux questions, pas des choix
    # Les deux-points précèdent la question elle-même, pas ses options (relecture de la PR #758).
    "Dernière question : quel moyen de transport préfères-tu, le taxi ou le bus ?",
    "Petite précision : le taxi ou le bus ?",                          # avant les deux-points, pas une question
    "Pour finir : vous voyagez seul ou je vous fais un plan à deux ?",   # phrases, pas des choix
    "Tu préfères une très longue promenade le long de la corniche ouest au coucher du soleil ou la plage ?",  # trop long
    "Tu préfères la plage, la ville, le désert, la forêt ou le fleuve ?",  # trop de choix
    "Qu'est-ce qui te ferait plaisir, la plage ou la ville ?",          # pas de formule de choix reconnue
    # Virgule juste avant « ou » : précision (« plus calme ») ou liste ? Impossible à trancher : aucun bouton
    # (relecture de la PR #755 : « Plus calme » devenait un choix à part).
    "Tu préfères visiter Saint-Louis, plus calme, ou Saly ?",
    "Would you prefer Saint-Louis, which is calmer, or Saly?",
])
def test_pas_de_bouton_quand_le_choix_n_est_pas_net(reply):
    assert reply_choices(reply) == []


def test_les_choix_remplacent_les_suites_generiques():
    ux = {"mode": "answer", "intent": "general_information", "followups": ["Préciser ma demande", "Comparer"],
          "show_followups": True, "compact": True}
    out = ux_with_reply_choices(ux, "Tu préfères la plage ou la ville ?")
    assert out["followups"] == ["La plage", "La ville"]
    assert out["from_reply"] is True and out["show_followups"] is True and out["intent"] == "general_information"
    assert ux["followups"] == ["Préciser ma demande", "Comparer"]  # le dictionnaire du payload n'est pas modifié


def test_sans_choix_les_suites_restent_celles_du_serveur():
    ux = {"mode": "answer", "followups": ["Comparer"], "show_followups": True}
    assert ux_with_reply_choices(ux, "Bonne visite !") is ux
    assert ux_with_reply_choices(None, "Bonne visite !") is None
    assert ux_with_reply_choices(None, "Plutôt la plage ou la ville ?")["followups"] == ["La plage", "La ville"]


# --- Route /chat : les options arrivent au client, en flux (site) comme en mode JSON -----------------------------

CHOIX = "Dakar bouge le soir. Tu préfères une soirée tranquille ou plutôt musique et sortie ?"


def _ask(app_module, ip, *, json_mode):
    client = app_module.app.test_client()
    token = client.get("/csrf", base_url="https://teranga-ai.fr").get_json()["token"]
    client.set_cookie("teranga_csrf", token, domain="teranga-ai.fr")
    headers = {"X-CSRF-Token": token, "Origin": "https://teranga-ai.fr"}
    if json_mode:
        headers["X-Teranga-Mode"] = "json"
    message = "et le soir je fais quoi a dakar"
    history = [{"role": "user", "content": "salut"}, {"role": "assistant", "content": "Bonjour !"},
               {"role": "user", "content": message}]
    response = client.post("/chat", json={"message": message, "history": history, "language": "fr"},
                           headers=headers, base_url="https://teranga-ai.fr", environ_base={"REMOTE_ADDR": ip})
    if json_mode:
        return response.get_json()["ux"]
    events = [json.loads(line) for line in response.get_data(as_text=True).splitlines() if line]
    return next(e["ux"] for e in events if "ux" in e)


def test_route_flux_envoie_les_choix_de_la_reponse(monkeypatch):
    import app as app_module

    def fake_stream(payload, stream=True):
        yield SimpleNamespace(type="response.output_text.delta", delta=CHOIX)
        yield SimpleNamespace(type="response.completed", response=SimpleNamespace(output_text=CHOIX))

    monkeypatch.setitem(app_module._CHAT_SERVICE, "create_response", fake_stream)
    ux = _ask(app_module, "203.0.113.171", json_mode=False)
    assert ux["followups"] == ["Une soirée tranquille", "Musique et sortie"] and ux["from_reply"] is True


def test_route_json_envoie_les_choix_de_la_reponse(monkeypatch):
    import app as app_module

    monkeypatch.setitem(app_module._CHAT_SERVICE, "complete_reply", lambda payload: (CHOIX, [], None, None))
    ux = _ask(app_module, "203.0.113.172", json_mode=True)
    assert ux["followups"] == ["Une soirée tranquille", "Musique et sortie"] and ux["from_reply"] is True
