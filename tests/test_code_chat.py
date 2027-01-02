"""Le chat garde la syntaxe du code, jusque dans le texte présenté par le navigateur."""
import json
from pathlib import Path
import shutil
import subprocess

import pytest

from services.answer_cache import cache_key
from services.text import clean_answer

BLOC = 'def carre(x):\n    # commentaire\n    return x ** 2\n\nif __name__ == "__main__":\n    print(carre(3))'
REPONSE = "**Exemple**\n\n```python\n" + BLOC + "\n```\n\n**Fin**"


def test_reponse_prete_a_transmettre():
    texte = clean_answer(REPONSE)
    assert BLOC in texte
    assert texte.startswith("Exemple") and texte.endswith("Fin")
    assert clean_answer(texte) == texte
    assert "\x00" not in clean_answer(REPONSE.replace("return", "\x00return"))
    assert BLOC[:48] in clean_answer(REPONSE[:72])


def test_code_dans_la_question_et_le_fil():
    import app as serveur

    historique = [{"role": "user", "content": BLOC}, {"role": "assistant", "content": REPONSE}]
    with serveur.app.test_request_context("/chat", method="POST", json={"history": historique, "message": "Corrige ceci\n" + BLOC}):
        p, erreur = serveur.parse_chat_payload()
    assert erreur is None
    assert p["input_text"].count(BLOC) == 3


def test_la_question_longue_ne_se_repete_pas_dans_le_contexte():
    import app as serveur

    question = "Corrige ce code\n" + BLOC * 16
    assert 1400 < len(question) < 2000
    historique = [{"role": "user", "content": question}]
    with serveur.app.test_request_context("/chat", method="POST", json={"history": historique, "message": question}):
        p, erreur = serveur.parse_chat_payload()
    assert erreur is None
    assert question in p["input_text"]
    assert p["input_text"].count("Corrige ce code") == 1


def test_pas_de_cache_commun_pour_deux_programmes_distincts():
    assert cache_key({"message": BLOC}, {}, model="m") is None
    assert cache_key({"message": "Explique `Foo`"}, {}, model="m") is None


@pytest.mark.skipif(shutil.which("node") is None, reason="Node indisponible")
def test_affichage_du_flux_et_du_texte_deja_nettoye():
    source = (Path(__file__).parents[1] / "static/home.js").read_text(encoding="utf-8")
    fonction = source[source.index("function cleanReply("):source.index("function cookie(")]
    entrees = [REPONSE, clean_answer(REPONSE), REPONSE.split("\n```\n")[0], "Calcule `x ** 2`", "Un **mot** et un *autre*"]
    entrees += ["https://site.test/a__b", "```python\n    x ** 2\n```"]
    script = fonction + "\nconsole.log(JSON.stringify(" + json.dumps(entrees) + ".map(cleanReply)));"
    proc = subprocess.run(["node", "-e", script], capture_output=True, check=True, encoding="utf-8", timeout=10)
    flux, cache, incomplet, en_ligne, prose, lien, retrait = json.loads(proc.stdout)
    assert flux == cache == "Exemple\n\n" + BLOC + "\n\nFin"
    assert incomplet.endswith(BLOC)
    assert en_ligne == "Calcule x ** 2"
    assert prose == "Un mot et un autre"
    assert lien == "https://site.test/a__b"
    assert retrait == "    x ** 2"
