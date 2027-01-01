"""Contrôle des photos de lieux (data/photos_lieux.json, relu le 31 décembre 2026 sur Wikimedia Commons).

La recherche d'images renvoyait des photos d'autres lieux (Notre-Dame de Paris pour la cathédrale de Dakar, Wassu en
Gambie pour Wanar). Par identifiant de lieu :
- « choisies » : photos vérifiées, servies à la place de la recherche ;
- « illustration » : aucune photo vérifiée, la savane du site est montrée et annoncée comme une illustration ;
- « exclues » : fichiers à retirer des résultats de la recherche.
"""

import json
from pathlib import Path
from urllib.parse import unquote

_DATA = json.loads((Path(__file__).resolve().parents[1] / "data" / "photos_lieux.json").read_text(encoding="utf-8"))

ILLUSTRATION = {
    "url": "",
    "display_url": "/static/savane-mobile.webp",
    "alt": "Illustration de savane avec des baobabs",
    "credit": "Illustration, pas encore de photo vérifiée de ce lieu",
    "artist": "",
    "license": "",
    "page_url": "",
    "illustration": True,
}


def curated_images(place_id):
    """Images décidées pour ce lieu, ou None si la recherche habituelle doit répondre."""
    if place_id in _DATA["illustration"]:
        return [dict(ILLUSTRATION)]
    chosen = _DATA["choisies"].get(place_id)
    return [dict(item) for item in chosen] if chosen else None


def without_excluded(place_id, images):
    """Résultats de la recherche sans les fichiers connus pour ne pas montrer ce lieu."""
    excluded = _DATA["exclues"].get(place_id)
    if not excluded:
        return images
    return [
        item for item in images
        if unquote(str(item.get("page_url") or "")).rpartition("/wiki/File:")[2].replace("_", " ") not in excluded
    ]
