"""Photos choisies à l'avance : galeries Flickr (data/galeries.json) et contrôle des photos Wikimedia.

Galeries : photos libres de Flickr trouvées avec Openverse, choisies à l'œil le 2 janvier 2027, servies sans recherche.
Une galerie d'au moins trois photos remplace la recherche ; plus courte, elle passe devant.

Contrôle Wikimedia (data/photos_lieux.json, relu le 31 décembre 2026).

La recherche d'images renvoyait des photos d'autres lieux (Notre-Dame de Paris pour la cathédrale de Dakar, Wassu en
Gambie pour Wanar). Par identifiant de lieu :
- « choisies » : photos vérifiées, servies à la place de la recherche ;
- « illustration » : aucune photo vérifiée, la savane du site est montrée et annoncée comme une illustration ;
- « exclues » : fichiers à retirer des résultats de la recherche.
"""

import json
import re
from pathlib import Path
from urllib.parse import unquote

from .photo_search import fold_place_text

_FOLDER = Path(__file__).resolve().parents[1] / "data"
_DATA = json.loads((_FOLDER / "photos_lieux.json").read_text(encoding="utf-8"))
GALERIES = {key: value for key, value in json.loads((_FOLDER / "galeries.json").read_text(encoding="utf-8")).items() if key != "note"}
COMPLETE = 3  # à partir de trois photos choisies, aucune recherche
_FLICKR = re.compile(r"(https://live\.staticflickr\.com/\d{1,10}/\d{1,14}_[0-9a-f]{6,16})(?:_[bn])?\.jpg")
_KNOWN = {
    _FLICKR.fullmatch(item["url"])[1]
    for group in GALERIES.values() for items in group.values() for item in items
}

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


def gallery_photo(src):
    """L'adresse, si c'est une photo de nos galeries (toutes tailles), sinon \"\" : le relais ne sert rien d'autre de Flickr."""
    match = _FLICKR.fullmatch(str(src or ""))
    return match[0] if match and match[1] in _KNOWN else ""


def gallery(place_id="", title=""):
    """Photos Flickr choisies pour ce lieu, sinon pour ce sujet (région, plat, thème)."""
    key = subject_key(title)
    found = GALERIES["lieux"].get(place_id) or GALERIES["sujets"].get(key) or GALERIES["sujets"].get(key.removesuffix("s")) or []
    return [dict(item) for item in found]


def subject_key(title):
    """« Dakar Sénégal », « Thiès (Sénégal) » → « dakar », « thies » ; « Sénégal » seul reste un sujet."""
    folded = re.sub(r"[()]", " ", fold_place_text(title))
    return " ".join(re.sub(r" senegal ?$", "", " ".join(folded.split())).split())


def curated_images(place_id, with_gallery=True):
    """Images décidées pour ce lieu, ou None si la recherche habituelle doit répondre.

    `with_gallery=False` : sans la galerie Flickr, pour le chat qui la place lui-même d'après les lieux nommés."""
    own = gallery(place_id)
    chosen = (own if with_gallery else []) + [dict(item) for item in _DATA["choisies"].get(place_id) or []]
    if len(chosen) >= COMPLETE or place_id in _DATA["choisies"]:
        return chosen
    return [dict(ILLUSTRATION)] if place_id in _DATA["illustration"] and not own else None


def without_excluded(place_id, images):
    """Résultats de la recherche sans les fichiers connus pour ne pas montrer ce lieu."""
    excluded = _DATA["exclues"].get(place_id)
    if not excluded:
        return images
    return [
        item for item in images
        if unquote(str(item.get("page_url") or "")).rpartition("/wiki/File:")[2].replace("_", " ") not in excluded
    ]
