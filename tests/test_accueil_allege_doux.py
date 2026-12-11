"""Accueil allégé en douceur (9 décembre 2026) : rien n'est retiré de la page, seulement replié."""

import re
from pathlib import Path

HTML = Path(__file__).resolve().parent.parent.joinpath("templates", "home.html").read_text(encoding="utf-8")


def test_le_convertisseur_est_dans_un_bloc_repliable():
    assert re.search(r'<details class="fx-fold" id="fxFold">\s*<summary', HTML)
    debut = HTML.index('id="fxFold"')
    assert debut < HTML.index('id="fxWidget"') < HTML.index("</details>", debut)


def test_tous_les_guides_restent_dans_la_page():
    section = HTML[HTML.index('class="guide-section"'):HTML.index('id="feedbackLink"')]
    assert 'id="guidesMore"' in section
    for chemin in ("/dakar", "/visiter-goree", "/emploi-senegal", "/entreprendre-senegal", "/en/senegal-travel-guide"):
        assert f'href="{chemin}"' in section
