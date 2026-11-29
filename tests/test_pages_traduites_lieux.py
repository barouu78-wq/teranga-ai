"""Pages traduites (anglais, espagnol) : la section « Lieux à voir » reprend les fiches de la base (proposition 5).

Chaque lieu existe dans data/senegal_knowledge.json, chaque résumé a sa traduction anglaise et espagnole, et chaque lien
mène à la fiche (ou à sa page guide). Les autres langues ne changent pas.
"""

import json
import os
import re
from pathlib import Path

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from services.international_places import PICKS, SUMMARIES

ROOT = Path(__file__).resolve().parents[1]
PLACES = {p["id"]: p for p in json.loads((ROOT / "data" / "senegal_knowledge.json").read_text(encoding="utf-8"))["places"]}


def test_chaque_lieu_existe_et_a_ses_deux_traductions():
    for topic, ids in PICKS.items():
        assert len(ids) == len(set(ids)), topic
        for pid in ids:
            assert pid in PLACES, f"{topic} : {pid} absent de la base"
            en, es = SUMMARIES[pid]
            assert en.strip() and es.strip() and en != es, pid


def test_seulement_des_fiches_sourcees():
    """Relecture Codex de #702 : une affirmation publiée dans une page traduite vient d'une fiche sourcée (champ
    « sources ») ou d'un site de la liste UNESCO de la base, dont le résumé ne cite que l'année d'inscription."""
    data = json.loads((ROOT / "data" / "senegal_knowledge.json").read_text(encoding="utf-8"))
    unesco = set(data["unesco_world_heritage"])
    for topic, ids in PICKS.items():
        for pid in ids:
            assert PLACES[pid].get("sources") or PLACES[pid]["name"] in unesco, f"{topic} : {pid} sans source"


def test_les_nombres_des_traductions_viennent_du_resume_francais():
    """Aucun chiffre ajouté : chaque nombre traduit (1978, 3,500, 65…) est dans le résumé français."""
    for pid, textes in SUMMARIES.items():
        francais = re.sub(r"[\s.,]", "", PLACES[pid]["summary"])
        for texte in textes:
            for nombre in re.findall(r"\d[\d.,]*", texte):
                assert re.sub(r"[.,]", "", nombre) in francais, f"{pid} : {nombre}"


def test_les_pages_dakar_ne_repetent_pas_les_memes_lieux():
    assert not set(PICKS["things-to-do-in-dakar"]) & set(PICKS["dakar-travel-guide"])


def test_la_page_anglaise_et_la_page_espagnole_montrent_les_lieux():
    from app import app

    client = app.test_client()
    en = client.get("/en/things-to-do-in-senegal").get_data(as_text=True)
    assert "<h2>Places to see</h2>" in en
    assert 'href="/visiter-goree"' in en and 'href="/lieux/djoudj"' in en  # Gorée : sa page guide
    assert "Major wetland and natural property inscribed on the World Heritage List in 1981." in en
    es = client.get("/es/things-to-do-in-dakar").get_data(as_text=True)
    assert "<h2>Lugares que visitar</h2>" in es and 'href="/lieux/ile-de-ngor"' in es
    # La section arrive avant les questions fréquentes, et les autres langues ne changent pas.
    assert en.index("Places to see") < en.index("Frequently asked questions")
    assert "Places to see" not in client.get("/de/things-to-do-in-senegal").get_data(as_text=True)
    assert "Places to see" not in client.get("/en/senegal-visa").get_data(as_text=True)
