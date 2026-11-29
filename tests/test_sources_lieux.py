"""Fiches de lieux vérifiées sur Wikipédia (lots de novembre 2026) : sources présentes et faits corrigés.

Un test par lot, dans ce fichier séparé pour que deux lots ouverts en même temps ne se gênent pas.
"""

import os

os.environ.setdefault("OPENAI_API_KEY", "test-key")


def _places():
    from app import SENEGAL_KNOWLEDGE

    return {p["id"]: p for p in SENEGAL_KNOWLEDGE["places"]}


def test_lot_4_wikipedia_francais():
    """29 novembre 2026, Wikipédia en français : Tambacounda fondée au XVIIIe siècle (le rail arrive en 1913), à environ
    400 km ; jardin de Richard dès 1816 ; Rufisque commune mixte en 1880 ; Notre-Dame de la Délivrande à Popenguine."""
    places = _places()
    for pid in ("rufisque", "popenguine", "richard-toll", "bakel", "oussouye", "tambacounda", "kedougou", "fatick"):
        assert any(s.startswith("https://fr.wikipedia.org/") for s in places[pid].get("sources", [])), pid
    assert "Née autour de la ligne" not in places["tambacounda"]["history"] and "1913" in places["tambacounda"]["history"]
    assert "400 km" in places["tambacounda"]["access"]
    assert "1816" in places["richard-toll"]["history"] and "riz" not in places["richard-toll"]["history"]
    assert "commune mixte en 1880" in places["rufisque"]["history"]
    assert "Délivrande" in places["popenguine"]["history"] and "1888" not in places["popenguine"]["history"]
