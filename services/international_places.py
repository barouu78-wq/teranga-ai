"""Lieux à voir dans les pages traduites (anglais, espagnol) : proposition 5 du 28/11/2026, choix du propriétaire.

Les pages /en/… et /es/… étaient trop minces pour Google. Chaque page qui parle de lieux reçoit une liste de fiches
de la base (data/senegal_knowledge.json) : le résumé de chaque fiche est traduit fidèlement, sans rien ajouter (pas de
prix, d'horaire ni de chiffre absent du résumé français), et le lien mène à la fiche française complète.
tests/test_pages_traduites_lieux.py vérifie que chaque lieu existe et que chaque traduction est présente.
"""

from __future__ import annotations

import json
from functools import lru_cache
from html import escape
from pathlib import Path

LANGS = ("en", "es")

# Lieux montrés par sujet : pas deux fois le même lieu sur les deux pages de Dakar (contenu en double).
PICKS = {
    "things-to-do-in-senegal": ["goree", "saint-louis", "djoudj", "saloum", "lac-rose", "desert-de-lompoul",
                                "reserve-de-bandia", "touba", "cap-skirring", "niokolo-koba", "bassari", "dindefello"],
    "things-to-do-in-dakar": ["ile-de-ngor", "dakar-renaissance", "musee-civilisations", "musee-theodore-monod",
                              "phare-des-mamelles", "pointe-des-almadies", "mosquee-divinite", "marche-kermel",
                              "marche-sandaga", "soumbedioune", "iles-de-la-madeleine"],
    "dakar-travel-guide": ["dakar-corniche", "grande-mosquee-dakar", "cathedrale-dakar", "marche-hlm", "parc-de-hann",
                           "village-des-arts", "musee-senghor", "grand-theatre-national"],
    "senegal-travel-guide": ["langue-de-barbarie", "joal-fadiouth", "saly", "toubacouta", "mar-lodj", "ziguinchor",
                             "oussouye", "carabane", "kafountine", "kedougou", "tambacounda"],
}

# Traduction fidèle du résumé (« summary ») de chaque fiche.
SUMMARIES = {
    "goree": ("Historic island inscribed on the World Heritage List in 1978.",
              "Isla histórica inscrita en la lista del Patrimonio Mundial en 1978."),
    "saint-louis": ("Historic island city inscribed on the World Heritage List in 2000.",
                    "Ciudad histórica insular inscrita en la lista del Patrimonio Mundial en 2000."),
    "djoudj": ("Major wetland and natural property inscribed on the World Heritage List in 1981.",
               "Gran humedal y bien natural inscrito en la lista del Patrimonio Mundial en 1981."),
    "saloum": ("Cultural and natural landscape of the delta, inscribed on the World Heritage List in 2011.",
               "Paisaje cultural y natural del delta, inscrito en la lista del Patrimonio Mundial en 2011."),
    "lac-rose": ("Coastal lake known for its scenery and its tourism history.",
                 "Lago costero conocido por sus paisajes y su historia turística."),
    "desert-de-lompoul": ("Small desert of ochre dunes between Lompoul-sur-Mer and Kébémer, halfway between Dakar and "
                          "Saint-Louis.",
                          "Pequeño desierto de dunas ocres entre Lompoul-sur-Mer y Kébémer, a medio camino entre Dakar "
                          "y Saint-Louis."),
    "reserve-de-bandia": ("Private wildlife reserve of 3,500 hectares, 65 km from Dakar on the road to Mbour: giraffes, "
                          "white rhinos, zebras and Derby elands.",
                          "Reserva privada de fauna de 3.500 hectáreas, a 65 km de Dakar en la carretera de Mbour: "
                          "jirafas, rinocerontes blancos, cebras y elands de Derby."),
    "touba": ("Major religious city of the Mouride brotherhood and a leading destination in Senegal.",
              "Gran ciudad religiosa del muridismo y destino destacado de Senegal."),
    "cap-skirring": ("Beach resort in Lower Casamance.", "Destino de playa de la Baja Casamance."),
    "niokolo-koba": ("Large nature park in eastern Senegal, inscribed on the World Heritage List in 1981.",
                     "Gran parque natural del este de Senegal, inscrito en la lista del Patrimonio Mundial en 1981."),
    "bassari": ("Cultural landscape inscribed on the World Heritage List in 2012.",
                "Paisaje cultural inscrito en la lista del Patrimonio Mundial en 2012."),
    "dindefello": ("Waterfall of about 100 m in the Kédougou department (Bandafassi district), in the heart of the "
                   "landscapes of eastern Senegal.",
                   "Cascada de unos 100 m en el departamento de Kédougou (distrito de Bandafassi), en el corazón de "
                   "los paisajes del este de Senegal."),
    "ile-de-ngor": ("Small car-free island about 400 m off Ngor beach, a few minutes away by pirogue.",
                    "Pequeña isla sin coches a unos 400 m de la playa de Ngor, a pocos minutos en piragua."),
    "dakar-renaissance": ("Monumental landmark of Dakar, inaugurated in 2010.",
                          "Gran monumento de Dakar, inaugurado en 2010."),
    "musee-civilisations": ("Museum devoted to African civilisations and heritage.",
                            "Museo dedicado a las civilizaciones y los patrimonios africanos."),
    "musee-theodore-monod": ("One of the oldest art museums in West Africa, on Place Soweto in the Plateau, part of "
                             "IFAN.",
                             "Uno de los museos de arte más antiguos de África Occidental, en la plaza Soweto del "
                             "Plateau, vinculado al IFAN."),
    "phare-des-mamelles": ("Lighthouse from 1864 on top of one of the Mamelles hills, with one of the finest views of "
                           "Dakar.",
                           "Faro de 1864 en lo alto de una de las colinas de las Mamelles, con una de las mejores "
                           "vistas de Dakar."),
    "pointe-des-almadies": ("Rocky headland in the north-west of the Cap-Vert peninsula: the westernmost point of the "
                            "African continent.",
                            "Cabo rocoso al noroeste de la península de Cabo Verde: el punto más occidental del "
                            "continente africano."),
    "mosquee-divinite": ("White mosque on the ocean shore, at the foot of the Ouakam cliffs.",
                         "Mezquita blanca a orillas del océano, al pie de los acantilados de Ouakam."),
    "marche-kermel": ("Covered market in the Plateau: fruit, flowers, fish and crafts under a colonial-era metal hall.",
                      "Mercado cubierto del Plateau: frutas, flores, pescado y artesanía bajo una nave metálica de la "
                      "época colonial."),
    "marche-sandaga": ("Dakar's large historic downtown market: fabrics, shoes, electronics and spices, in the streets "
                       "of the Plateau.",
                       "El gran mercado histórico del centro de Dakar: telas, calzado, electrónica y especias, en las "
                       "calles del Plateau."),
    "soumbedioune": ("Bay on the Corniche with a crafts village and a fish market that comes alive when the pirogues "
                     "return.",
                     "Bahía de la Corniche con un pueblo artesanal y un mercado de pescado que se anima a la vuelta de "
                     "las piraguas."),
    "iles-de-la-madeleine": ("Senegal's smallest national park: volcanic islands off Dakar, reached by pirogue.",
                             "El parque nacional más pequeño de Senegal: islas volcánicas frente a Dakar, accesibles en "
                             "piragua."),
    "dakar-corniche": ("Dakar's iconic urban coastline.", "Litoral urbano emblemático de Dakar."),
    "grande-mosquee-dakar": ("Large mosque in the Médina, inaugurated in 1964, recognisable by its tall minaret.",
                             "Gran mezquita de la Medina, inaugurada en 1964, reconocible por su alto minarete."),
    "cathedrale-dakar": ("Dakar's cathedral, consecrated in 1936, in a style blending European and Sudano-Sahelian "
                         "influences.",
                         "Catedral de Dakar, consagrada en 1936, de un estilo que mezcla influencias europeas y "
                         "sudano-sahelianas."),
    "marche-hlm": ("Dakar's fabric market: wax, bazin and embroidered voile, with tailors nearby.",
                   "El mercado de telas de Dakar: wax, bazin y velos bordados, con sastres cerca."),
    "parc-de-hann": ("Large wooded park of about 60 hectares in the middle of Dakar, with a zoo and an ethnobotanical "
                     "garden.",
                     "Gran parque arbolado de unas 60 hectáreas en plena ciudad de Dakar, con un zoo y un jardín "
                     "etnobotánico."),
    "village-des-arts": ("Artists' studios on about 4 hectares, with the Léopold Sédar Senghor gallery, near the "
                         "Léopold Sédar Senghor stadium.",
                         "Talleres de artistas en unas 4 hectáreas, con la galería Léopold Sédar Senghor, cerca del "
                         "estadio Léopold Sédar Senghor."),
    "musee-senghor": ("Former home of the poet-president Léopold Sédar Senghor, now a museum, near the Corniche Ouest.",
                      "Antigua casa del presidente y poeta Léopold Sédar Senghor, hoy museo, cerca de la Corniche "
                      "Ouest."),
    "grand-theatre-national": ("Large performance hall in Dakar with 1,800 seats, at the Cyrnos junction and "
                               "Boulevard de l'Arsenal.",
                               "Gran sala de espectáculos de Dakar, con 1.800 plazas, en el cruce de Cyrnos y el "
                               "bulevar del Arsenal."),
    "langue-de-barbarie": ("National park of about 2,000 hectares at the mouth of the Senegal River, south of "
                           "Saint-Louis.",
                           "Parque nacional de unas 2.000 hectáreas en la desembocadura del río Senegal, al sur de "
                           "Saint-Louis."),
    "joal-fadiouth": ("Coastal destination known for Joal and the island of Fadiouth.",
                      "Destino costero conocido por Joal y la isla de Fadiouth."),
    "saly": ("Beach resort on the Petite-Côte.", "Estación balnearia de la Petite-Côte."),
    "toubacouta": ("Village in the Saloum Delta surrounded by mangroves and bolongs.",
                   "Localidad del delta del Saloum rodeada de manglares y bolongs."),
    "mar-lodj": ("Island in the Saloum Delta, between savannah and mangrove, reached by pirogue from Ndangane.",
                 "Isla del delta del Saloum, entre sabana y manglar, accesible en piragua desde Ndangane."),
    "ziguinchor": ("Main city of Casamance and the urban centre of the south.",
                   "Principal ciudad de Casamance y centro urbano del sur."),
    "oussouye": ("Town in Lower Casamance known for its Diola culture.",
                 "Localidad de la Baja Casamance conocida por su cultura diola."),
    "carabane": ("Historic island of Lower Casamance.", "Isla histórica de la Baja Casamance."),
    "kafountine": ("Large fishing village in Lower Casamance (Bignona department), with its beaches, pirogues and "
                   "fish smokehouses.",
                   "Gran pueblo pesquero de la Baja Casamance (departamento de Bignona), con sus playas, piraguas y "
                   "ahumaderos de pescado."),
    "kedougou": ("Town in the south-east, at the gateway to the hills of the Bassari Country, Dindéfello and the "
                 "Gambia River.",
                 "Ciudad del sureste, a las puertas de las colinas del País Bassari, de Dindéfello y del río Gambia."),
    "tambacounda": ("Large crossroads city in eastern Senegal, gateway to Niokolo-Koba park and eastern Senegal.",
                    "Gran ciudad de cruce de caminos del este de Senegal, puerta de entrada al parque del Niokolo-Koba "
                    "y al este del país."),
}

HEADINGS = {"en": ("Places to see", "Each link opens the full page in French: history, what to see, access and map."),
            "es": ("Lugares que visitar", "Cada enlace abre la ficha completa en francés: historia, qué ver, acceso y "
                   "mapa.")}


@lru_cache(maxsize=1)
def _names() -> dict[str, str]:
    data = json.loads((Path(__file__).resolve().parents[1] / "data" / "senegal_knowledge.json").read_text(encoding="utf-8"))
    return {str(p["id"]): str(p.get("name", "")).split("/")[0].strip() for p in data.get("places", [])}


def places_section(lang: str, topic: str) -> str:
    """Section « Lieux à voir » d'une page traduite, ou "" (autre langue, sujet sans lieux)."""
    if lang not in LANGS or topic not in PICKS:
        return ""
    from services.seo import place_href  # import ici : services.seo importe ce module de façon paresseuse

    names, index = _names(), LANGS.index(lang)
    items = "".join(
        f'<li><a href="{escape(place_href(pid))}" hreflang="fr">{escape(names[pid])}</a>: {escape(SUMMARIES[pid][index])}</li>'
        for pid in PICKS[topic] if pid in names and pid in SUMMARIES
    )
    if not items:
        return ""
    heading, note = HEADINGS[lang]
    return f"<section><h2>{escape(heading)}</h2><p>{escape(note)}</p><ul>{items}</ul></section>"
