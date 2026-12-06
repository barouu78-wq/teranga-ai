"""La lettre de motivation se trouve facilement (point de la semaine du 6 décembre 2026).

Aucune lettre écrite depuis la mise en ligne de /lettre-de-motivation le 4 décembre : le lien n'était proposé qu'en
troisième, après le partage WhatsApp et les offres d'emploi, et le pied de page ne le donnait pas.
"""

import re

import pytest


@pytest.fixture
def client():
    import app as app_module

    return app_module.app.test_client()


def test_apres_le_cv_la_lettre_vient_avant_le_partage_et_les_offres(client):
    page = client.get("/cv").get_data(as_text=True)
    resultat = page.split('id="cvResultat"', 1)[1].split("</section>", 1)[0]
    lettre = resultat.index('href="/lettre-de-motivation"')
    assert lettre < resultat.index('id="cvPartager"')
    assert lettre < resultat.index('href="/offres-emploi"')
    # Juste sous les boutons du CV (PDF, Recommencer).
    assert resultat.index('id="cvRecommencer"') < lettre


@pytest.mark.parametrize("chemin", ["/cv", "/urgences", "/a-propos"])
def test_le_pied_de_page_mene_a_la_lettre(client, chemin):
    page = client.get(chemin).get_data(as_text=True)
    pied = page[page.rindex("<footer"):]
    assert re.search(r'<a [^>]*href="/lettre-de-motivation"[^>]*>Lettre de motivation</a>', pied)
