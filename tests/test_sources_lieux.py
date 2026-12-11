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


def test_lot_5_wikipedia_francais():
    """30 novembre 2026, Wikipédia en français : Kidira est sur la Falémé (affluent du fleuve Sénégal), mosquée de la
    Divinité construite de 1992 à 1997. Corniche et marché HLM restent sans source : pas de page Wikipédia."""
    places = _places()
    for pid in ("somone", "palmarin", "linguere", "matam-fleuve", "kidira", "bandafassi", "salemata", "diembering",
                "fadiouth", "mosquee-divinite", "mausolee-layene"):
        assert any(s.startswith("https://fr.wikipedia.org/") for s in places[pid].get("sources", [])), pid
    assert "Falémé" in places["kidira"]["summary"] and "sur le fleuve Sénégal" not in places["kidira"]["summary"]
    assert "entre 1992 et 1997" in places["mosquee-divinite"]["history"]


def test_lot_6_plus_aucune_fiche_sans_source():
    """1er décembre 2026 : Corniche (Au Sénégal, Le Petit Journal), marché HLM (Au Sénégal, Lejecos) et fleuve Gambie au
    Niokolo-Koba (Wikipédia, Au Sénégal, Routard). Désormais, toute fiche de lieu cite au moins une source."""
    places = _places()
    assert [p["id"] for p in places.values() if not p.get("sources")] == []
    assert "place Koussoum" in places["dakar-corniche"]["history"]
    assert "Colobane" in places["marche-hlm"]["history"]
    assert "Koulountou" in places["niokolo-gambie"]["history"]


def test_acces_lot_1_les_lieux_touristiques_disent_comment_y_aller():
    """2 décembre 2026 (« le côté guide touristique, c'est important », propriétaire) : 56 fiches sur 98 n'avaient pas
    d'accès. Lot 1, sources lues (Au Sénégal, Le Petit Journal, Routard, Wikivoyage, APS) ; tarifs et horaires « à
    vérifier »."""
    places = _places()
    attendus = {
        "musee-civilisations": "fermé le lundi", "phare-des-mamelles": "10 h 30 à 18 h",
        "iles-de-la-madeleine": "Soumbédioune", "fadiouth": "632 m", "palmarin": "Samba Dia",
        "oussouye": "43 km de Ziguinchor", "kafountine": "Bignona",
    }
    for ident, extrait in attendus.items():
        acces = places[ident].get("access", "")
        assert extrait in acces, ident
        assert "vérifier" in acces, ident  # un horaire, un tarif ou une route peut changer
    assert sum(1 for p in places.values() if not p.get("access")) <= 49


def test_acces_lot_2_comment_y_aller():
    """2 décembre 2026, lot 2 : musée Théodore-Monod, cercles de Sine Ngayène et Wanar, Toubacouta, Podor, Diembéring,
    Mlomp, Bandafassi (Au Sénégal, Routard, Le Soleil, APS). Tarifs, horaires et routes « à vérifier »."""
    places = _places()
    attendus = {
        "musee-theodore-monod": "place de Soweto", "sine-ngayene": "Nioro du Rip", "wanar": "Kaffrine",
        "toubacouta": "pirogue", "podor": "Ndioum", "diembering": "Cap Skirring", "mlomp": "Elinkine",
        "bandafassi": "Kédougou",
    }
    for ident, extrait in attendus.items():
        acces = places[ident].get("access", "")
        assert extrait.casefold() in acces.casefold(), ident
        assert "vérifier" in acces, ident
    assert sum(1 for p in places.values() if not p.get("access")) <= 41


def test_acces_lot_3_comment_y_aller():
    """2 décembre 2026, lot 3 : pays Bassari et Salémata (route bitumée ouverte en novembre 2023), Gandiol, Enampore,
    Abéné, marché Kermel, pointe des Almadies, île à Morphil, Elinkine. Tout reste « à vérifier »."""
    places = _places()
    attendus = {
        "salemata": "77,6 km", "bassari": "Salémata", "gandiol": "Langue de Barbarie", "enampore": "25 km",
        "abene": "Kafountine", "marche-kermel": "Plateau", "pointe-des-almadies": "Cap-Vert",
        "ile-a-morphil": "Ndioum", "elinkine": "Karabane",
    }
    for ident, extrait in attendus.items():
        acces = places[ident].get("access", "")
        assert extrait in acces, ident
        assert "vérifier" in acces, ident
    assert sum(1 for p in places.values() if not p.get("access")) <= 32


def test_acces_lot_4_dakar_et_kaolack():
    """2 décembre 2026, lot 4 : Grande Mosquée et cathédrale de Dakar, Sandaga (en reconstruction), Rufisque (TER),
    Médina Baye et Kaolack, Soumbédioune, Corniche, marché HLM. Tout reste « à vérifier »."""
    places = _places()
    attendus = {
        "grande-mosquee-dakar": "Pape Gueye Fall", "cathedrale-dakar": "boulevard de la République",
        "marche-sandaga": "reconstruction", "rufisque": "TER", "medina-baye": "RN1", "kaolack": "192 km",
        "soumbedioune": "Corniche ouest", "dakar-corniche": "place Koussoum", "marche-hlm": "Colobane",
    }
    for ident, extrait in attendus.items():
        acces = places[ident].get("access", "")
        assert extrait.casefold() in acces.casefold(), ident
        assert "vérifier" in acces, ident
    assert sum(1 for p in places.values() if not p.get("access")) <= 23


def test_acces_lot_5_interieur_et_est():
    """2 décembre 2026, lot 5 : Tivaouane, Grande Mosquée de Diourbel, Bakel, marché de Diaobé (le mercredi), Kolda,
    Sédhiou (route de l'est vers la Casamance) et le fleuve Gambie au Niokolo-Koba. Tout reste « à vérifier »."""
    places = _places()
    attendus = {
        "tivaouane": "route nationale 2", "grande-mosquee-de-diourbel": "N3", "bakel": "Gouraye",
        "marche-de-diaobe": "mercredi", "kolda": "900 km", "sedhiou": "Tambacounda", "niokolo-gambie": "Tambacounda",
    }
    for ident, extrait in attendus.items():
        acces = places[ident].get("access", "")
        assert extrait in acces, ident
        assert "vérifier" in acces, ident
    assert sum(1 for p in places.values() if not p.get("access")) <= 16


def test_acces_lot_6_fleuve_fouta_ferlo():
    """2 décembre 2026, lot 6 : Linguère, Richard-Toll, Matam, Kidira, Louga, Ourossogui, Thilogne, Koungheul, Nioro du
    Rip, Cas-Cas, fort de Sédhiou, Manufactures de Thiès, arbre de Moussa Molo. Restent sans source d'accès : Aéré Lao,
    Waoundé et Sinthiou Bamambé (pages introuvables)."""
    places = _places()
    attendus = {
        "linguere": "N3", "richard-toll": "Rosso", "matam-fleuve": "N2", "kidira": "Diboli", "louga": "203 km",
        "ourossogui": "N2", "thilogne": "Kaédi", "koungheul": "Kaffrine", "nioro-du-rip": "N4",
        "cas-cas": "Demett", "fort-pinet-laprade-sedhiou": "Casamance", "manufactures-thies": "RIAOM",
        "arbre-moussa-molo-kolda": "Kolda",
    }
    for ident, extrait in attendus.items():
        acces = places[ident].get("access", "")
        assert extrait in acces, ident
        assert "vérifier" in acces, ident
    assert sum(1 for p in places.values() if not p.get("access")) <= 3


def test_histoires_lot_1_plus_de_texte_vague():
    """3 décembre 2026 : 8 fiches n'avaient qu'une phrase générale (« Paysage de lagune… »). Faits datés et sourcés
    (Routard, Au Sénégal, Le Soleil, Wikipédia) ; la fondation de Matam en 1512 reste présentée comme une tradition orale."""
    places = _places()
    attendus = {
        "somone": "1999", "palmarin": "15 mai 2001", "linguere": "Djolof", "matam-fleuve": "tradition orale",
        "kidira": "Diboli", "bandafassi": "2012", "salemata": "Beliyan", "diembering": "érosion",
    }
    for ident, extrait in attendus.items():
        assert extrait in places[ident]["history"], ident
        assert len(places[ident]["history"]) >= 200, ident


def test_liens_de_sources_morts_remplaces():
    """5 décembre 2026 (agent fraicheur-seo) : trois pages Wikipédia citées n'ont jamais existé sous ces titres (404) et
    l'ancienne adresse du PDF Ramsar a disparu. Remplacées par des pages lues : Le Soleil (Kermel, incendie du
    23 septembre 1993), Au Sénégal (Sandaga, construit en 1935, démoli dans la nuit du 12 au 13 août 2021), Wikipédia
    (Village artisanal de Soumbedioune), FAOLEX (décret n° 76-0016) et Ndarinfo (Langue de Barbarie, 1976, 2 000 ha)."""
    morts = (
        "https://fr.wikipedia.org/wiki/March%C3%A9_Kermel",
        "https://fr.wikipedia.org/wiki/March%C3%A9_Sandaga",
        "https://fr.wikipedia.org/wiki/Soumb%C3%A9dioune",
        "https://rsisd10.unepgrid.ch/RISapp/files/RISrep/SN2467RIS_2202_fr.pdf",
    )
    places = _places()
    for p in places.values():
        for mort in morts:
            assert mort not in p.get("sources", []), (p["id"], mort)
    assert "https://fr.wikipedia.org/wiki/Village_artisanal_de_Soumbedioune" in places["soumbedioune"]["sources"]
    assert any("origines-de-kermel" in s for s in places["marche-kermel"]["sources"])
    assert "23 septembre 1993" in places["marche-kermel"]["history"]
    sandaga = places["marche-sandaga"]
    assert any(s.startswith("https://au-senegal.com/") for s in sandaga["sources"]) and len(sandaga["sources"]) >= 2
    assert "1935" in sandaga["history"] and "août 2021" in sandaga["history"]
    barbarie = places["langue-de-barbarie"]
    assert "https://faolex.fao.org/docs/pdf/sen60697.pdf" in barbarie["sources"]
    assert "76-0016" in barbarie["history"] and "9 janvier" not in barbarie["history"]


def test_acces_lot_7_grands_sites_precises():
    """6 décembre 2026, lot 7 : quatre sites très visités dont l'accès restait vague (« près de Kédougou », « près de
    Richard-Toll »). Sources lues : Routard (Dindéfélo, Lompoul, Saint-Louis et le Nord), Le Soleil (11 janvier 2025),
    Wikipédia (lac de Guiers, Langue de Barbarie)."""
    places = _places()
    attendus = {
        "dindefello": ("10 heures", "lesoleil.sn"),
        "desert-de-lompoul": ("zircon", "routard.com"),
        "lac-de-guiers": ("10 km au sud-ouest de Richard-Toll", "fr.wikipedia.org"),
        "langue-de-barbarie": ("vingtaine de kilomètres au sud de Saint-Louis", "fr.wikipedia.org"),
    }
    for ident, (extrait, domaine) in attendus.items():
        acces = places[ident].get("access", "")
        assert extrait in acces, ident
        assert "vérifier" in acces, ident
        assert any(s.startswith(f"https://{domaine}/") or s.startswith(f"https://www.{domaine}/")
                   for s in places[ident]["sources"]), ident
