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

# Lieux montrés par sujet : seulement des fiches sourcées (champ « sources », ou site de la liste UNESCO de la base,
# dont le résumé ne cite que l'année d'inscription), relecture Codex de #702. Pas deux fois le même lieu sur les
# deux pages de Dakar (contenu en double).
PICKS = {
    "things-to-do-in-senegal": ["goree", "saint-louis", "djoudj", "saloum", "niokolo-koba", "bassari", "dindefello",
                                "desert-de-lompoul", "reserve-de-bandia", "langue-de-barbarie", "reserve-de-fathala"],
    "things-to-do-in-dakar": ["ile-de-ngor", "musee-theodore-monod", "phare-des-mamelles", "pointe-des-almadies",
                              "marche-kermel", "marche-sandaga", "soumbedioune", "iles-de-la-madeleine"],
    "dakar-travel-guide": ["grande-mosquee-dakar", "cathedrale-dakar", "parc-de-hann", "village-des-arts",
                           "musee-senghor", "grand-theatre-national", "toubab-dialaw"],
    "senegal-travel-guide": ["mar-lodj", "pointe-de-sangomar", "kafountine", "mlomp", "enampore", "elinkine", "abene",
                             "podor", "gandiol", "keur-moussa", "kayar"],
}

# Traduction fidèle du résumé (« summary ») de chaque fiche.
SUMMARIES = {
    "goree": ('Historic island inscribed on the World Heritage List in 1978.',
        'Isla histórica inscrita en la lista del Patrimonio Mundial en 1978.'),
    "saint-louis": ('Historic island city inscribed on the World Heritage List in 2000.',
        'Ciudad histórica insular inscrita en la lista del Patrimonio Mundial en 2000.'),
    "djoudj": ('Major wetland and natural property inscribed on the World Heritage List in 1981.',
        'Gran humedal y bien natural inscrito en la lista del Patrimonio Mundial en 1981.'),
    "saloum": ('Delta of mangroves and islands, inscribed on the World Heritage List in 2011 as a cultural property.',
        'Delta de manglares e islas, inscrito en la lista del Patrimonio Mundial en 2011 como bien cultural.'),
    "niokolo-koba": ('Large nature park in eastern Senegal, inscribed on the World Heritage List in 1981.',
        'Gran parque natural del este de Senegal, inscrito en la lista del Patrimonio Mundial en 1981.'),
    "bassari": ('Cultural landscape inscribed on the World Heritage List in 2012.',
        'Paisaje cultural inscrito en la lista del Patrimonio Mundial en 2012.'),
    "dindefello": ('Waterfall of about 100 m in the Kédougou department (Bandafassi district), in the heart of the landscapes of eastern Senegal.',
        'Cascada de unos 100 m en el departamento de Kédougou (distrito de Bandafassi), en el corazón de los paisajes del este de Senegal.'),
    "desert-de-lompoul": ('Small desert of ochre dunes between Lompoul-sur-Mer and Kébémer, halfway between Dakar and Saint-Louis.',
        'Pequeño desierto de dunas ocres entre Lompoul-sur-Mer y Kébémer, a medio camino entre Dakar y Saint-Louis.'),
    "reserve-de-bandia": ('Private wildlife reserve of 3,500 hectares, 65 km from Dakar on the road to Mbour: giraffes, white rhinos, zebras and Derby elands.',
        'Reserva privada de fauna de 3.500 hectáreas, a 65 km de Dakar en la carretera de Mbour: jirafas, rinocerontes blancos, cebras y elands de Derby.'),
    "langue-de-barbarie": ('National park of about 2,000 hectares at the mouth of the Senegal River, south of Saint-Louis.',
        'Parque nacional de unas 2.000 hectáreas en la desembocadura del río Senegal, al sur de Saint-Louis.'),
    "reserve-de-fathala": ('Wildlife reserve of about 6,000 ha of protected forest, known for the Derby eland (western giant eland), 5 km from the Gambian border.',
        'Reserva de fauna de unas 6.000 ha de bosque protegido, conocida por el eland de Derby (eland gigante occidental), a 5 km de la frontera con Gambia.'),
    "ile-de-ngor": ('Small car-free island about 400 m off Ngor beach, a few minutes away by pirogue.',
        'Pequeña isla sin coches a unos 400 m de la playa de Ngor, a pocos minutos en piragua.'),
    "musee-theodore-monod": ('One of the oldest art museums in West Africa, on Place Soweto in the Plateau, part of IFAN.',
        'Uno de los museos de arte más antiguos de África Occidental, en la plaza Soweto del Plateau, vinculado al IFAN.'),
    "phare-des-mamelles": ('Lighthouse from 1864 on top of one of the Mamelles hills, with one of the finest views of Dakar.',
        'Faro de 1864 en lo alto de una de las colinas de las Mamelles, con una de las mejores vistas de Dakar.'),
    "pointe-des-almadies": ('Rocky headland in the north-west of the Cap-Vert peninsula: the westernmost point of the African continent.',
        'Cabo rocoso al noroeste de la península de Cabo Verde: el punto más occidental del continente africano.'),
    "marche-kermel": ('Covered market in the Plateau: fruit, flowers, fish and crafts under a colonial-era metal hall.',
        'Mercado cubierto del Plateau: frutas, flores, pescado y artesanía bajo una nave metálica de la época colonial.'),
    "marche-sandaga": ("Dakar's large historic downtown market: fabrics, shoes, electronics and spices, in the streets of the Plateau.",
        'El gran mercado histórico del centro de Dakar: telas, calzado, electrónica y especias, en las calles del Plateau.'),
    "soumbedioune": ('Bay on the Corniche with a crafts village and a fish market that comes alive when the pirogues return.',
        'Bahía de la Corniche con un pueblo artesanal y un mercado de pescado que se anima a la vuelta de las piraguas.'),
    "iles-de-la-madeleine": ("Senegal's smallest national park: volcanic islands off Dakar, reached by pirogue.",
        'El parque nacional más pequeño de Senegal: islas volcánicas frente a Dakar, accesibles en piragua.'),
    "grande-mosquee-dakar": ('Large mosque in the Médina, inaugurated in 1964, recognisable by its tall minaret.',
        'Gran mezquita de la Medina, inaugurada en 1964, reconocible por su alto minarete.'),
    "cathedrale-dakar": ("Dakar's cathedral, consecrated in 1936, in a style blending European and Sudano-Sahelian influences.",
        'Catedral de Dakar, consagrada en 1936, de un estilo que mezcla influencias europeas y sudano-sahelianas.'),
    "parc-de-hann": ('Large wooded park of about 60 hectares in the middle of Dakar, with a zoo and an ethnobotanical garden.',
        'Gran parque arbolado de unas 60 hectáreas en plena ciudad de Dakar, con un zoo y un jardín etnobotánico.'),
    "village-des-arts": ("Artists' studios on about 4 hectares, with the Léopold Sédar Senghor gallery, near the Léopold Sédar Senghor stadium.",
        'Talleres de artistas en unas 4 hectáreas, con la galería Léopold Sédar Senghor, cerca del estadio Léopold Sédar Senghor.'),
    "musee-senghor": ('Former home of the poet-president Léopold Sédar Senghor, now a museum, near the Corniche Ouest.',
        'Antigua casa del presidente y poeta Léopold Sédar Senghor, hoy museo, cerca de la Corniche Ouest.'),
    "grand-theatre-national": ("Large performance hall in Dakar with 1,800 seats, at the Cyrnos junction and Boulevard de l'Arsenal.",
        'Gran sala de espectáculos de Dakar, con 1.800 plazas, en el cruce de Cyrnos y el bulevar del Arsenal.'),
    "toubab-dialaw": ('Fishing village set against the cliff on the Petite-Côte, between Bargny and Popenguine, now a place for relaxation and culture.',
        'Pueblo de pescadores al pie del acantilado en la Petite-Côte, entre Bargny y Popenguine, convertido en un lugar de descanso y cultura.'),
    "mar-lodj": ('Island in the Saloum Delta, between savannah and mangrove, reached by pirogue from Ndangane.',
        'Isla del delta del Saloum, entre sabana y manglar, accesible en piragua desde Ndangane.'),
    "pointe-de-sangomar": ('Sand spit of about twenty kilometres at the mouth of the Saloum Delta, cut through by the ocean in 1987.',
        'Flecha de arena de una veintena de kilómetros en la salida del delta del Saloum, cortada por el océano en 1987.'),
    "kafountine": ('Large fishing village in Lower Casamance (Bignona department), with its beaches, pirogues and fish smokehouses.',
        'Gran pueblo pesquero de la Baja Casamance (departamento de Bignona), con sus playas, piraguas y ahumaderos de pescado.'),
    "mlomp": ('Diola village between Oussouye and Elinkine, known for its two-storey banco (mud) houses and its century-old kapok tree.',
        'Pueblo diola entre Oussouye y Elinkine, conocido por sus casas de dos plantas de banco (adobe) y su ceiba centenaria.'),
    "enampore": ('Village in Lower Casamance, between Ziguinchor and Oussouye, known for its large Diola impluvium house.',
        'Pueblo de la Baja Casamance, entre Ziguinchor y Oussouye, conocido por su gran casa diola de impluvio.'),
    "elinkine": ('Small fishing port at the mouth of the Casamance River, the departure point for Carabane island.',
        'Pequeño puerto pesquero en la desembocadura del río Casamance, punto de embarque hacia la isla de Carabane.'),
    "abene": ('Coastal village in Lower Casamance, north of Kafountine, known for its beaches and its percussion festival.',
        'Pueblo costero de la Baja Casamance, al norte de Kafountine, conocido por sus playas y su festival de percusión.'),
    "podor": ('Historic town of the Fouta-Toro, at the western tip of the Île à Morphil, about 215 km east of Saint-Louis.',
        'Ciudad histórica del Futa Toro, en el extremo oeste de la isla de Morphil, a unos 215 km al este de Saint-Louis.'),
    "gandiol": ('Area of the Grande-Côte south of Saint-Louis, near the mouth of the Senegal River, between market gardening, fishing and the Langue de Barbarie.',
        'Comarca de la Grande-Côte al sur de Saint-Louis, cerca de la desembocadura del río Senegal, entre huertas, pesca y la Langue de Barbarie.'),
    "keur-moussa": ('Benedictine monastery famous for its sung liturgy accompanied by the kora.',
        'Monasterio benedictino célebre por su liturgia cantada acompañada con la kora.'),
    "kayar": ('Large artisanal fishing port on the Grande-Côte, about 58 km north of Dakar.',
        'Gran puerto de pesca artesanal de la Grande-Côte, a unos 58 km al norte de Dakar.'),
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
