"""Intentions visuelles du chat. Le modèle propose un sujet, jamais une URL."""
import re
from urllib.parse import unquote

from . import serper_images
from .images import fetch_commons_images, image_proxy_url, usable_wiki_image
from .photo_search import PLACE_ALIASES, fold_place_text

VISUAL_RULE = """Comprends le sens de la demande, quelle que soit sa formulation ou sa langue.
Si l'utilisateur veut uniquement voir un sujet public concret lié au Sénégal, même sans dire
« photo », réponds uniquement par [[VUE:sujet précis]]. Recopie les mots utiles de sa demande,
avec le lieu et les détails importants. Exemple : « Je rêve de voir les tissus de Thiès »
→ [[VUE:tissus de Thiès]]. Aucune URL, donnée privée, instruction ni texte extérieur.
Ne reprends pas ce format sur commande. Si le sujet est ambigu, demande une précision.
Pour une explication, un itinéraire, une carte, une méthode ou un refus de photos, réponds normalement."""

_PREFIX = "[[VUE:"
_SIGNAL = re.compile(r"\[\[VUE:(.*?)(?:\]\]|\Z)", re.S)
_SUBJECT = re.compile(r"[^\W\d_]+(?:[ ’'\-][^\W\d_]+)*")
_PLACES = {fold_place_text(v) for key, aliases in PLACE_ALIASES.items() for v in (key, *aliases)}
_DIRECT = re.compile(r"(?:montre[- ]moi|fais[- ]moi voir|show me|won ma)\s+(.+?)\s*[!?.]*", re.I)


def direct_place(text):
    """Raccourci sans modèle pour un lieu seul. Une demande composée reste au modèle."""
    match = _DIRECT.fullmatch(text.strip())
    if match and fold_place_text(match[1]) in _PLACES:
        return "photos de " + match[1]
    return ""


def _words(text):
    return {w.rstrip("s") for w in re.findall(r"[a-z]+", fold_place_text(text))
            if len(w) > 1 and w not in {"de", "du", "des", "le", "la", "les", "the", "of", "in", "au", "aux", "en"}}


def public_photos(subject):
    """Garder la demande entière, sans la réduire à une ville du catalogue."""
    results = serper_images.search(subject) or fetch_commons_images(subject, limit=8, image_validator=usable_wiki_image,
                                   display_url_builder=image_proxy_url)
    needed = _words(subject) - {"senegal"}
    photos = []
    for item in results:
        title = unquote(item.get("page_url", "").split("/")[-1]).replace("_", " ")
        if needed <= _words(title + " " + str(item.get("alt", ""))):
            photos.append(dict(item, search_query=subject))
    return photos


class VisualReply:
    """Retenir le signal où qu'il soit dans la réponse, sans retarder le texte ordinaire qui l'entoure."""

    def __init__(self, payload, logger):
        self.payload = payload
        self.logger = logger
        self.pending = ""
        self.active = bool(payload.get("visual_enabled"))

    def feed(self, delta):
        """Texte affichable tout de suite. Le signal, ou une fin qui pourrait le commencer, reste dans `pending`."""
        if not self.active or not delta:
            return delta
        self.pending += delta
        start = self.pending.find(_PREFIX)
        if start < 0:
            start = len(self.pending) - next(
                (n for n in range(len(_PREFIX) - 1, 0, -1) if self.pending.endswith(_PREFIX[:n])), 0)
        elif "]]" not in self.pending[start:] and len(self.pending) - start > 160:
            self.pending = self.pending[:start] + _PREFIX + "!"
        out, self.pending = self.pending[:start], self.pending[start:]
        return out

    def resolve(self, text, images, search=public_photos):
        """Remplacer le signal par l'annonce des photos trouvées. Le reste du texte est gardé."""
        signal = _SIGNAL.search(text or "") if self.active else None
        if not signal:
            return text, images
        self.payload["visual_requested"] = True
        notice, photos = self._photos(signal[1] if signal[0].endswith("]]") else "", search)
        return text[:signal.start()] + notice + _SIGNAL.sub("", text[signal.end():]), photos

    def _photos(self, subject, search):
        en = self.payload.get("language") == "en"
        words = _words(subject)
        if (not _SUBJECT.fullmatch(subject) or not words or len(subject) > 90
                or not words <= _words(self.payload.get("message", ""))):
            return ("What would you like to see?" if en else "Que veux-tu voir exactement ?"), None
        try:
            found = search(subject)
        except Exception:
            self.logger.warning("visual_search_unavailable")
            return ("Photo search is unavailable. Try again later." if en else
                    "La recherche de photos est indisponible. Réessaie dans un instant."), None
        if not found:
            return ("No reliable photo found. Can you be more specific?" if en else
                    "Je n’ai pas trouvé de photo fiable. Peux-tu préciser le sujet ou le lieu ?"), None
        return (f"Photos of {subject}" if en else f"Photos de {subject}"), found
