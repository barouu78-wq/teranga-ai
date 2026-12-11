"""Pages régionales : « Comment y aller » reprend les accès sourcés des fiches (2 décembre 2026, guide touristique)."""

import os

os.environ.setdefault("OPENAI_API_KEY", "test-key")


def _page(slug):
    import app as app_module

    return app_module.app.test_client().get(f"/regions/{slug}", base_url="https://teranga-ai.fr").get_data(as_text=True)


def test_la_page_de_ziguinchor_dit_comment_aller_a_ses_lieux():
    html = _page("ziguinchor")
    debut = html.index("<h2>Comment y aller</h2>")
    section = html[debut:html.index("</section>", debut)]
    assert 'href="/lieux/oussouye"' in section and "43 km de Ziguinchor" in section
    assert 'href="/lieux/kafountine"' in section
    assert "vérifier" in section  # le texte de la fiche garde sa prudence


def test_seuls_les_lieux_avec_un_acces_sont_listes():
    from app import SENEGAL_KNOWLEDGE

    sans = [p for p in SENEGAL_KNOWLEDGE["places"] if p.get("region") == "Ziguinchor" and not p.get("access")]
    html = _page("ziguinchor")
    debut = html.index("<h2>Comment y aller</h2>")
    section = html[debut:html.index("</section>", debut)]
    for p in sans:
        assert f'href="/lieux/{p["id"]}"' not in section, p["id"]
