"""Lightweight intent and context extraction for Teranga AI.

The engine is deterministic and now resolves short follow-ups from recent
conversation context without changing the user's original query.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any
from .senegal_knowledge import REGION_ALIASES, REGION_HIGHLIGHTS, WOLOF_CITY_NAMES, WOLOF_PLACE_NAMES, classify_domain, french_city_names, source_domains
from .web_policy import should_use_web
from .validation import sanitize_text


_INTENT_PATTERNS = {
    "trip_planning": (
        "voyage", "trip", "itineraire", "itinéraire", "programme",
        "sejour", "séjour", "vacances", "planifier", "planning",
    ),
    # « temps » seul est exclu : « combien de temps » n'est pas une question météo.
    # « chaud » seul est exclu : « le mafé est trop chaud » parle d'un plat (voir _INTENT_REGEXES).
    "weather": ("meteo", "météo", "weather", "quel temps", "temps qu'il fait", "il fait chaud", "fait-il",
                "pleut", "pleuvoir", "pluie", "pluies", "orage", "orages", "chaleur",
                "temperature", "température", "previsions", "prévisions", "forecast", "rain", "raining"),
    "health": ("santé", "sante", "vaccination", "hôpital", "hopital", "pharmacie", "urgence", "samu", "maladie"),
    # « car » seul est exclu : c'est surtout la conjonction (« je suis fatigué car j'ai mal dormi ») ;
    # le car (bus) est reconnu par _INTENT_REGEXES.
    "transport": (
        "transport", "bus", "taxi", "cars", "car rapide", "ndiaga ndiaye", "aeroport", "aéroport",
        "airport", "ter", "train",
    ),
    "restaurant": ("restaurant", "manger", "eat", "cuisine", "plat", "plats"),
    "photos": (
        "photo", "photos", "image", "images", "visuel", "visuels",
        "montre-moi", "montre moi", "a quoi ressemble", "à quoi ça ressemble",
    ),
    "culture": ("culture", "tradition", "histoire", "history", "musique"),
    "project": ("projet", "business", "entreprise", "entreprendre", "entrepreneur", "activité", "activite", "commerce", "lancer", "vendre", "clients", "clientèle", "clientele"),
    "career": ("emploi", "travail", "job", "cv", "recrutement", "carrière", "carriere", "embauche", "métier", "metier"),
    "education": ("formation", "étudier", "etudier", "école", "ecole", "université", "universite", "apprendre", "cours", "étudiant", "etudiant"),
    "finance": ("argent", "financement", "budget", "revenus", "salaire", "épargne", "epargne", "investir", "crédit", "credit", "prêt", "pret"),
}

_LOCATION_ALIASES = {
    "dakar": ("dakar", *WOLOF_PLACE_NAMES),
    "goree": ("goree", "gorée", "ile de goree", "île de gorée"),
    "saint-louis": ("saint-louis", "saint louis"),
    "lac rose": ("lac rose", "lake retba", "retba"),
    "casamance": ("casamance",),
    "senegal": ("senegal", "sénégal"),
}


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFD", str(text or "").lower())
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


_NORMALIZED_INTENT_PATTERNS = {
    intent: tuple(_normalize(pattern) for pattern in patterns)
    for intent, patterns in _INTENT_PATTERNS.items()
}
# Mots ambigus reconnus seulement dans leur sens utile (texte sans accents) : la chaleur du temps (« il fait trop
# chaud », « c'est chaud à Dakar en ce moment ? ») et le car précédé d'un article ou d'un verbe (« prendre le car »).
_INTENT_REGEXES = {
    "weather": re.compile(
        r"(?<!\w)(?:fai\w*|fera\w*) (?:tres |trop |si |aussi |vraiment )?chaud(?!\w)|"
        r"(?<!\w)chaude?s? (?:a|au|en|ce|cette|aujourd|demain|la nuit|le soir)(?!\w)"
    ),
    "transport": re.compile(r"(?<!\w)(?:le|un|en|du|au|ce|par|quel|quelle|prendre|prends|prend|pris) car(?!\w)|\bgare routiere\b"),
}
# Vacances, voyage ou séjour qui ne sont pas un projet (texte sans accents) : un souhait, un retour ou un titre
# administratif. « bonnes vacances ! » ou « titre de séjour » lançaient le planificateur et le modèle complexe.
_NOT_A_TRIP = re.compile(
    r"(?<!\w)(?:bon(?:ne)?s? (?:vacances|voyage|sejour|route)|"
    r"(?:fini|finis|termine|terminees?|rentre|rentree|rentrer|retour|revenu|revenue|reviens|apres) "
    r"(?:de |des |mes |les |nos |ses |tes )?vacances|"
    r"(?:titre|carte|permis|autorisation|visa) de sejour)(?!\w)"
)
_NORMALIZED_LOCATION_ALIASES = {
    location: tuple(_normalize(alias) for alias in aliases)
    for location, aliases in _LOCATION_ALIASES.items()
}

_CONTEXT_CITIES = (
    "dakar", "thies", "thiès", "mbour", "saly", "somone", "touba",
    "kaolack", "fatick", "saint-louis", "saint louis", "louga", "matam",
    "podor", "richard-toll", "ziguinchor", "cap skirring", "kolda",
    "sedhiou", "sédhiou", "tambacounda", "kedougou", "kédougou",
    "rufisque", "pikine", "guediawaye", "guédiawaye", "diamniadio",
    "ngor", "yoff", "ouakam", "alhadies", "almalies", "almaties",
    "almadies", "aibd", "goree", "gorée", "lac rose", "saloum", "casamance",
)
_CONTEXT_REGIONS = (
    "dakar", "thiès", "thies", "diourbel", "fatick", "kaolack", "kaffrine",
    "tambacounda", "kédougou", "kedougou", "kolda", "sédhiou", "sedhiou",
    "ziguinchor", "saint-louis", "louga", "matam",
)
_CONTEXT_ALIASES = {
    "aeroport blaise diagne": "aibd", "aéroport blaise diagne": "aibd",
    "ile de goree": "goree", "île de gorée": "goree",
    "goree": "goree", "gorée": "goree", "lac rose": "lac rose",
    "alhadies": "almadies", "almalies": "almadies", "almaties": "almadies",
    **WOLOF_PLACE_NAMES,
    **WOLOF_CITY_NAMES,
}


def is_place_followup(message: str, place: str) -> bool:
    """Un lieu seul après la relance, sans trajet ni comparaison."""
    match = re.fullmatch(r"(?:et a|and in) +(.+)", _normalize(message).strip(" .!?"))
    if not match or not place:
        return False
    name = match.group(1)
    return _CONTEXT_ALIASES.get(name, name) == _normalize(place)


def _contains_term(text: str, term: str) -> bool:
    if " " in term or "-" in term:
        return term in text
    return bool(re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text))

_CONTEXT_INTENT_GROUPS = {
    "weather": ("meteo", "météo", "pluie", "temperature", "température", "vent", "chaleur"),
    "health": ("sante", "santé", "vaccination", "hopital", "hôpital", "pharmacie", "urgence", "samu", "maladie"),
    "transport": ("trajet", "itineraire", "itinéraire", "taxi", "bus", "ferry", "vol", "aeroport", "aéroport", "transport", "route"),
    "food": ("restaurant", "manger", "repas", "plat", "ceebu", "thiéb", "yassa", "mafe", "dibi"),
    "price": ("prix", "tarif", "cout", "coût", "combien", "budget", "fcfa", "cfa"),
    "travel": ("voyage", "visiter", "séjour", "sejour", "tourisme", "vacances", "plage", "goree", "gorée"),
    "admin": ("visa", "passeport", "formalites", "formalités", "demarche", "démarche", "document"),
    "money": ("change", "taux", "euro", "dollar", "livre sterling", "orange money", "wave", "transfert"),
    "culture": ("culture", "histoire", "langue", "wolof", "pulaar", "tradition", "musique", "teranga"),
    "news": ("actualite", "actualités", "news", "nouveau", "nouvelle", "aujourd'hui", "demain"),
    "project": ("projet", "business", "entreprise", "entreprendre", "entrepreneur", "activité", "activite", "commerce", "clients", "vendre", "lancer"),
    "career": ("emploi", "travail", "job", "cv", "recrutement", "carriere", "carrière", "embauche", "metier", "métier"),
    "education": ("formation", "étudier", "etudier", "école", "ecole", "université", "universite", "apprendre", "cours", "étudiant", "etudiant"),
    "finance": ("argent", "financement", "budget", "revenus", "salaire", "épargne", "epargne", "investir", "crédit", "credit", "prêt", "pret"),
}


# Remerciement ou adieu seul : le message ne demande rien. « oui merci » / « non merci » répondent
# à une proposition (ils ne sont donc pas ici), et « merci, et le prix ? » contient une question.
_ACKNOWLEDGEMENT = re.compile(
    r"^(?:(?:super|parfait|genial|top|nickel|excellent|great|perfect)\s+)?"
    r"(?:(?:un\s+)?(?:grand|gros)\s+merci|mille\s+mercis|merci|thanks?|thank\s+you|thx|jerejef|(?:a\s+)?jaa?raama)"
    r"(?:\s+(?:beaucoup|bien|infiniment|encore|bcp|mille\s+fois|a\s+toi|a\s+vous|pour\s+tout|"
    r"pour\s+(?:ton|votre)\s+aide|pour\s+la\s+reponse|so\s+much|a\s+lot|very\s+much))*$"
    r"|^(?:au\s+revoir|a\s+bientot|a\s+plus(?:\s+tard)?|bonne\s+(?:journee|soiree|nuit|continuation)|"
    r"bye|ciao|goodbye|good\s+night|see\s+you)$"
)


# Mots (sans accents) qui renvoient au tour précédent : « Combien ça coûte ? », « Précise », « Une autre ? ».
# Liste volontairement courte : un mot ambigu (« y », « ce », « plus », « comment ») laisserait une question
# autonome reprendre le sujet du fil.
_BACK_REFERENCES = frozenset({
    "ca", "cela", "ceci", "celui", "celle", "ceux", "celles", "lui", "leur", "leurs", "ici",
    "aussi", "encore", "autre", "autres", "meme", "pareil", "ensuite",
    "precise", "precisez", "detaille", "detaillez", "developpe", "developpez", "continue", "continuez",
    "poursuis", "reprends", "resume", "repete",
    "that", "this", "it", "there", "also", "again", "same", "other", "another", "details",
})


def is_acknowledgement(message: str) -> bool:
    """Vrai pour un remerciement ou un adieu seul (« merci », « Merci beaucoup ! », « à bientôt »).

    Un tel message ne reprend ni le sujet, ni les contraintes, ni la recherche web du fil : sans
    cela, « merci » après une demande de séjour relançait le plan, et après une question de
    prix, une recherche web."""
    text = re.sub(r"[^a-z0-9' ]+", " ", _normalize(message))
    text = re.sub(r"\s+", " ", text).strip()
    return bool(text) and len(text) <= 60 and bool(_ACKNOWLEDGEMENT.match(text))


# Début d'une relance courte qui ne se comprend qu'avec le tour précédent (texte sans accents) : « Et pour le
# budget ? », « Ça coûte combien ? », « Qu'en est-il de Saly ? ».
_SHORT_FOLLOW_UP = re.compile(r"^(?:et|ca|cela|ce sujet|pour le budget|qu'en est-il)\b")
# Même idée, plus large, pour reconnaître la retouche d'un plan (apostrophes déjà remplacées par des espaces).
_FOLLOW_UP_OPENER = re.compile(
    r"^(?:et|and|plutot|sinon|mais|alors|puis|aussi|finalement|ca|cela|ceci|ce sujet|pour le budget|qu en est il|"
    r"what about|how about)\b"
)

# Ce qui fait d'un message une retouche du plan en cours, même sans renvoi explicite au tour précédent
# (texte sans accents) : durée ou moment chiffré, étape, budget, voyageurs, ajustement, ordre de modifier.
_COUNT = r"(?:\d+|une?|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|quinze|vingt)"
_ORDINAL = (r"(?:premier|premiere|deuxieme|second|seconde|troisieme|quatrieme|cinquieme|sixieme|septieme|huitieme|"
            r"neuvieme|dixieme|dernier|derniere|\d+(?:e|eme|er|ere|nd|rd|th|st))")
_PERIOD = r"(?:jours?|journees?|nuits?|soirs?|soirees?|matins?|matinees?|semaines?|week[- ]?ends?|mois|days?|nights?|weeks?|months?)"
_TRAVELLERS = (r"(?:adultes?|personnes?|enfants?|bebes?|amis|ados?|people|persons|adults?|kids|children)")
_EDIT_VERBS = (
    r"(?:ajoute\w*|rajoute\w*|remplace\w*|retire\w*|enleve\w*|supprime\w*|decale\w*|deplace\w*|echange\w*|inverse\w*|"
    r"reduis\w*|reduire|raccourci\w*|allonge\w*|rallonge\w*|prolonge\w*|garde\w*|conserve\w*|mets?|mettre|change\w*|"
    r"modifie\w*|ajuste\w*|adapte\w*|refais|recommence|add|remove|replace|swap|shorten|extend|keep|drop|change|"
    r"adjust|make|redo)"
)
_PLAN_EDIT = re.compile("|".join((
    rf"\b{_COUNT}\s+{_PERIOD}\b",  # « 3 jours », « deux semaines »
    rf"\b{_ORDINAL}\s+{_PERIOD}\b",  # « le deuxième jour », « la dernière nuit »
    r"\b(?:jour|journee|nuit|day|night|etape|step)\s+" + _COUNT + r"\b",  # « jour 2 », « étape 3 »
    r"\b(?:le|du|au|chaque)\s+(?:matin|soir|midi|apres midi|journee|matinee|soiree)\b",  # « le soir »
    r"\b(?:budget|itineraire|programme|planning|plans?|etapes?|escales?)\b",
    rf"\b{_COUNT}\s+{_TRAVELLERS}\b",  # « pour deux personnes »
    r"\b(?:en|pour|avec|with|for)\s+(?:(?:mes|mon|ma|nos|les|des|la|le|my|our)\s+)?"
    r"(?:famille|family|couple|groupe|group|amis|enfants?|bebes?|kids|children|parents|ados?)\b",
    r"\b(?:avec|pour|with|for|budget|environ|about|max|maximum|moins de)\s+(?:de\s+)?\d[\d .,]*\s*"
    r"(?:fcfa|cfa|f cfa|francs?|euros?|eur|dollars?|usd|k)\b",  # un nouveau budget
    r"\b(?:plutot|au lieu de|a la place|instead|rather|trop|too|moins cher|plus cher|moins couteux|economique|"
    r"pas cher|plus court|plus long|plus rapide|plus tranquille|plus detendu|cheaper|shorter|longer|version)\b",
    r"^(?:(?:peux|peut|pouvez)[- ]?(?:tu|vous|on)\s+|(?:tu|vous)\s+(?:peux|pouvez)\s+|"
    r"(?:s il (?:te|vous) plait|stp|please|can you|could you)\s+)?" + _EDIT_VERBS + r"\b",  # « Ajoute… », « Remplace… »
)))


def continues_plan(message: str) -> bool:
    """Vrai si le message poursuit le tour précédent : relance, renvoi (« ça », « précise »), message très court,
    ou retouche d'un plan (« Mets plutôt 3 jours », « Détaille le deuxième jour », « Et pour deux personnes ? »).

    Faux pour une question qui a son propre sujet et ne renvoie à rien (« Que veut dire teranga ? ») : le plan
    d'un séjour demandé plus haut ne la transforme pas en plan."""
    text = _normalize(message).replace("'", " ")
    words = re.findall(r"[a-z0-9]+", text)
    if len(words) <= 2:
        return True  # « Et demain ? », « Pourquoi ? » : elliptique
    if len(words) <= 8 and (_FOLLOW_UP_OPENER.match(text) or any(word in _BACK_REFERENCES for word in words)):
        return True
    return bool(_PLAN_EDIT.search(text))


def starts_new_subject(message: str, *, own_subject: bool) -> bool:
    """Vrai si le message ouvre un nouveau sujet : il nomme le sien (`own_subject` : lieu, plat, dossier, langue,
    repère pratique national) et ne renvoie pas au tour précédent.

    Les fiches de la base (lieux, régions, personnalités, dossiers) sont alors choisies sur ce message seul : sans
    cela, « c est quoi le yassa » après Kédougou puis Podor recevait les fiches de ces deux lieux et le dossier du
    Fouta-Toro. Une relance (« Et à Podor ? », « Ça coûte combien à Saly ? »), un renvoi (« Précise l'histoire »)
    ou une retouche du plan (« Ajoute une journée au Djoudj ») garde le fil, comme un message sans sujet propre
    (« Combien de temps faut-il pour la visite ? » après Gorée)."""
    if not own_subject or refers_to_thread(message):
        return False
    return not _PLAN_EDIT.search(_normalize(message).replace("'", " "))


def refers_to_thread(message: str) -> bool:
    """Vrai si le message renvoie au tour précédent : relance courte (« Et pour un incendie ? »), mot de renvoi
    (« Combien ça coûte ? ») ou renvoi au lieu du fil (« Comment y aller ? », « on mange quoi là-bas ? »).

    Faux pour une question autonome (« Quel logiciel de comptabilité pour mon garage ? ») : elle ne reprend pas
    le sujet du fil."""
    text = _normalize(message).replace("'", " ")
    words = re.findall(r"[a-z0-9]+", text)
    if len(words) <= 8 and (_FOLLOW_UP_OPENER.match(text) or any(word in _BACK_REFERENCES for word in words)):
        return True
    # Renvoi au lieu du fil (« faut-il un visa pour y aller ? », « on mange quoi là-bas ? ») : le fil reste, même
    # si la question nomme aussi un lieu (« combien de temps pour y aller depuis saly ? » garde le lac Rose et Saly).
    return len(words) <= 12 and bool(_PLACE_BACK_REFERENCE.search(text) or _LA_ALONE.search(str(message or "").casefold()))


# Renvois au lieu du tour précédent (texte sans accents, apostrophes en espaces). « y » compte, sauf dans
# « il y a » / « y en a » qui n'est pas un renvoi (« y a t il un hôpital ? »). « là » seul se lit avant la
# suppression des accents, pour ne pas le confondre avec l'article « la ».
_PLACE_BACK_REFERENCE = re.compile(r"\by\b(?! (?:a|avait|aura|aurait|en a|compris)\b)|\bla[ -]?bas\b|\bsur place\b")
# « là » en tête de phrase (« Là, parlons de Dakar ») ouvre la phrase, il ne désigne pas le lieu du fil.
_LA_ALONE = re.compile(r"(?<=\w )là(?![\w-])")


def detect_language(text: str) -> str:
    normalized = _normalize(text)
    english_markers = ("hello", "please", "where", "what", "how", "why", "travel", "visit", "want", "can", "could", "would")
    tokens = set(normalized.split())
    if any(word in tokens for word in english_markers) or normalized.startswith(("i ", "we ", "can ")):
        return "en"
    if any(word in normalized.split() for word in ("nanga", "jamm", "fan", "lan")):
        return "wo"
    if any(word in normalized.split() for word in ("hol", "ko", "mi")) and "senegal" not in normalized:
        return "ff"
    return "fr"


# « ouvrir un restaurant », « monter une boutique », « lancer mon activité » :
# créer une activité prime sur le sujet de l'activité (restaurant, commerce…).
_BUSINESS_CREATION = re.compile(
    r"(?<!\w)(ouvrir|creer|lancer|monter|demarrer|fonder|open|start|launch)\s+"
    r"(un|une|mon|ma|mes|son|sa|a|an|my)\s+"
)


def detect_intent(text: str) -> str:
    normalized = _normalize(text)
    if _BUSINESS_CREATION.search(normalized) and not re.search(r"(?<!\w)(compte|account|porte|fenetre|carte|session)(?!\w)", normalized):
        return "project"
    normalized = _NOT_A_TRIP.sub(" ", normalized)
    for intent, patterns in _NORMALIZED_INTENT_PATTERNS.items():
        if any(re.search(r"(?<!\w)" + re.escape(pattern) + r"(?!\w)", normalized) for pattern in patterns):
            return intent
        extra = _INTENT_REGEXES.get(intent)
        if extra is not None and extra.search(normalized):
            return intent
    return "general_information"


def detect_location(text: str) -> str | None:
    # « Ndar », « Tuubaa » : mots entiers seulement (pas « standard », relecture Codex de #659).
    normalized = french_city_names(_normalize(text))
    for location, aliases in _NORMALIZED_LOCATION_ALIASES.items():
        if any(alias in normalized for alias in aliases):
            return location
    for region, aliases in REGION_ALIASES.items():
        if any(_normalize(alias) in normalized for alias in aliases):
            return _normalize(region)
    for places in REGION_HIGHLIGHTS.values():
        for place in places:
            if _normalize(place) in normalized:
                return _normalize(place)
    return None


def _recent_user_messages(history: list[dict[str, Any]] | None, limit: int = 6) -> list[str]:
    messages: list[str] = []
    for item in reversed(history or []):
        if not isinstance(item, dict) or item.get("role") != "user":
            continue
        content = str(item.get("content") or "").strip()
        if content:
            messages.append(content)
        if len(messages) >= limit:
            break
    return messages


def _without_current_turn(history: list[dict[str, Any]] | None, message: str) -> list[dict[str, Any]] | None:
    """L'historique sans la copie de la question en cours.

    Le site envoie la question deux fois : dans `message` et en dernier élément de `history` (static/home.js).
    Comptée deux fois, ses mots pesaient double dans le choix des lieux (« taxi aibd dakar combien » : 8 lieux
    au lieu de 2). Seul le dernier élément est retiré, s'il vient de l'utilisateur et a le même texte.
    Réservé au texte du contexte (`contextual_query`) : retirée aussi des tours relus par `build_intent_context`,
    la copie manquait et « Et pour manger ? » après la météo devenait une question météo.
    """
    if not isinstance(history, list) or not history:
        return history
    last = history[-1]
    if (
        isinstance(last, dict)
        and str(last.get("role", "")).lower() == "user"
        and " ".join(str(last.get("content") or "").split()) == " ".join(str(message or "").split())
    ):
        return history[:-1]
    return history


def contextual_query(history: list[dict[str, Any]] | None, message: str, max_history_items: int = 12, max_message_length: int = 2000) -> str:
    """Build an internal context query from recent user turns."""
    parts: list[str] = []
    history = _without_current_turn(history, message)
    if isinstance(history, list):
        for item in history[-max_history_items:]:
            if not isinstance(item, dict) or str(item.get("role", "")).lower() != "user":
                continue
            content = sanitize_text(item.get("content", ""), 900)
            if content:
                parts.append(content)
    current = str(message or "").strip()[:max_message_length]
    recent = parts[-4:]
    if current:
        recent.append(current)
    return " | ".join(recent)[-5000:]


def infer_senegal_context(history: list[dict[str, Any]] | None, message: str) -> dict[str, Any]:
    """Resolve Senegal places, intents and planning constraints from recent turns."""
    context_query = contextual_query(history, message)
    text_value = _normalize(context_query)
    # Lieux cités, en mots entiers (« touba » ≠ « toubab »), avec leur position :
    # le lieu retenu est le plus récemment mentionné, pas le dernier d'une liste fixe.
    mentions: list[tuple[int, str]] = []
    for term in (*_CONTEXT_CITIES, *_CONTEXT_REGIONS, *_CONTEXT_ALIASES):
        norm = _normalize(term)
        canonical = _CONTEXT_ALIASES.get(term, norm)
        for match in re.finditer(r"(?<![a-z0-9])" + re.escape(norm) + r"(?![a-z0-9])", text_value):
            mentions.append((match.end(), canonical))
    mentioned = {name for _, name in mentions}
    found_cities = [x for x in _CONTEXT_CITIES if x in mentioned]
    found_regions = [x for x in _CONTEXT_REGIONS if x in mentioned]
    intent_text = _NOT_A_TRIP.sub(" ", text_value)
    intents = [name for name, terms in _CONTEXT_INTENT_GROUPS.items() if any(_contains_term(intent_text, term) for term in terms)]
    # Relance courte qui a son propre sujet (« Et pour manger ? » après la météo) : le lieu du fil reste, mais pas
    # son sujet. Sans cela, le modèle lisait « Intentions détectées : weather, food » pour une question de repas.
    # Le prix et le moment (« Et le prix ? », « Et demain ? ») précisent le sujet du fil sans le remplacer.
    current_text = _normalize(message)
    if history and len(current_text.split()) <= 8 and _SHORT_FOLLOW_UP.match(current_text):
        own_intents = [name for name, terms in _CONTEXT_INTENT_GROUPS.items() if any(_contains_term(current_text, term) for term in terms)]
        if set(own_intents) - {"price", "news"}:
            intents = own_intents
    currency_amounts = re.findall(
        r"(?<![\w])(?:\d[\d\s.,]*)\s*(?:fcfa|f cfa|cfa|€|euros?|dollars?|\$)",
        text_value,
    )
    # Un nombre sans devise n'est un budget que si l'utilisateur parle de budget :
    # « 2 adultes » ou « j'ai 25 ans » ne sont pas des montants.
    amounts = re.findall(
        r"(?<![\w])\d[\d\s.,]*(?!\s*(?:jour|jours|semaine|semaines|nuit|nuits|ans?|adultes?|personnes?|enfants?|h|heures?|km|min)\b)",
        text_value,
    ) if re.search(r"\bbudget\b", text_value) else []
    budget = (currency_amounts[-1] if currency_amounts else amounts[-1].strip() if amounts else "")
    duration_match = re.search(r"\b(\d+)\s*(jour|jours|semaine|semaines|nuit|nuits)\b", text_value)
    duration = duration_match.group(0) if duration_match else ""
    adults_match = re.search(r"\b(\d+)\s*(?:adultes?|personnes?)(?:\s*\+\s*(\d+)\s*enfants?)?\b", text_value)
    children_match = re.search(r"\b(\d+)\s*enfants?\b", text_value)
    adults = int(adults_match.group(1)) if adults_match else None
    children = int(adults_match.group(2)) if adults_match and adults_match.group(2) else (
        int(children_match.group(1)) if children_match else None
    )
    if "en famille" in text_value and children is None:
        children = 1

    constraints = []
    if budget:
        constraints.append("budget=" + budget)
    if duration:
        constraints.append("durée=" + duration)
    if adults is not None:
        constraints.append("adultes=" + str(adults))
    if children is not None:
        constraints.append("enfants=" + str(children))
    if "avec mes enfants" in text_value or "en famille" in text_value:
        constraints.append("famille")
    if "ce soir" in text_value:
        constraints.append("ce soir")
    if "demain" in text_value:
        constraints.append("demain")
    place = max(mentions, key=lambda item: item[0])[1] if mentions else ""
    return {
        # La demande courante seule : `should_use_planner` s'en sert quand elle n'a aucun lien avec le fil.
        "message": str(message or ""),
        "standalone_request": bool(history) and bool(str(message or "").strip()) and not continues_plan(message),
        "place": place,
        "has_place": bool(found_cities or found_regions),
        "query": text_value,
        "intents": intents[:4],
        "constraints": constraints[:8],
        "budget": budget,
        "duration": duration,
        "adults": adults,
        "children": children,
        "context_source": "conversation" if history and message and len(text_value) > len(_normalize(message)) else "current_message",
    }


def should_use_planner(context: dict[str, Any]) -> bool:
    """Detect a multi-step planning request without forcing web search.

    Un plan demandé plus haut dans le fil ne suit pas une question qui a son propre sujet et ne renvoie à rien
    (« Que veut dire teranga ? ») : seule sa demande compte. Une retouche du plan (« Mets plutôt 3 jours »,
    « Détaille le deuxième jour », « Et pour deux personnes ? ») le continue (voir `continues_plan`)."""
    if context.get("standalone_request"):
        context = infer_senegal_context([], str(context.get("message") or ""))
    intents = set(context.get("intents", []))
    query = _NOT_A_TRIP.sub(" ", str(context.get("query", "")))
    planning_terms = (
        "planifie", "programme", "organise", "itineraire", "itinéraire",
        "journee", "journée", "sejour", "séjour", "vacances", "weekend",
        "week-end", "pendant", "pour 2 jours", "pour 3 jours", "pour 4 jours",
        "pour 5 jours", "pour une semaine", "budget",
    )
    planning_intents = {"travel", "transport", "food", "project", "career", "education", "finance"}
    decision_intents = {"project", "career", "education", "finance"}
    has_planning_signal = bool(context.get("duration")) or bool(context.get("budget")) or any(
        term in query for term in planning_terms
    )
    return (
        bool(intents.intersection(planning_intents))
        and (
            has_planning_signal
            or (
                bool(intents.intersection(decision_intents))
                and any(
                    term in query
                    for term in ("étape", "etape", "plan", "organise", "lancer", "trouver", "préparer", "preparer")
                )
            )
        )
    )


# Contraintes chiffrées d'une décision (budget, durée, voyageurs). « ce soir » et « demain » sont des moments :
# « Où dîner ce soir et que faire demain ? » n'a rien d'une décision à plusieurs critères.
_DECISION_CONSTRAINTS = ("budget=", "durée=", "adultes=", "enfants=", "famille")
# Mots qui annoncent à eux seuls une demande complexe : comparer, choisir, peser le pour et le contre, optimiser, étapes.
_DEEP_TERMS = re.compile(
    r"\b(?:compar(?:e|er|ez|atif)|difference|choisir|choix|avantages|inconvenients|optimise|versus|vs|etapes?)\b"
)
# Mots ambigus : ils ouvrent aussi des questions simples (« Pourquoi le lac Rose est-il rose ? », « Où trouver un
# plan de Dakar ? », « Qui organise le Magal ? »). Ils ne comptent qu'avec un second signe de complexité.
_AMBIGUOUS_TERMS = re.compile(r"\b(?:quel est le meilleur|pourquoi|comment faire|plan|organis(?:e|er)|priorites?)\b")
# Second signe : démarche à plusieurs temps, ou choix entre des options.
_MULTI_STEP_MARKERS = re.compile(r"\b(?:ordre|demarches?|procedure|formalites|delais?|couts?)\b|\bentre\b.+\b(?:et|ou)\b")


def should_use_deep_reasoning(context: dict[str, Any]) -> bool:
    """Detect requests where extra reasoning is useful beyond trip planning.

    Le modèle complexe est plus lent et plus cher : il est réservé aux demandes à plusieurs critères (plusieurs
    contraintes chiffrées), aux comparaisons et choix, aux démarches à étapes. Un mot ambigu (« pourquoi »,
    « comment faire », « plan »…) ne suffit pas seul."""
    query = _normalize(str(context.get("query") or ""))
    intents = set(context.get("intents") or [])
    constraints = [c for c in (context.get("constraints") or []) if str(c).startswith(_DECISION_CONSTRAINTS)]
    complex_intents = {"travel", "transport", "price", "money", "admin", "food", "project", "career", "education", "finance"}
    decision_intents = {"project", "career", "education", "finance"}
    decision = bool(intents.intersection(decision_intents))
    return (
        len(constraints) >= 2
        or (len(intents.intersection(complex_intents)) >= 2)
        or (decision and bool(constraints))
        or bool(_DEEP_TERMS.search(query))
        or (bool(_AMBIGUOUS_TERMS.search(query)) and (bool(constraints) or decision or bool(_MULTI_STEP_MARKERS.search(query))))
    )


def build_planner_data(context: dict[str, Any]) -> dict[str, Any]:
    """Build a deterministic brief for plans and their budgets."""
    budget_raw = context.get("budget", "")
    budget_match = re.search(r"(\d[\d\s.,]*)", budget_raw or "")
    budget_amount = None
    if budget_match:
        raw = re.sub(r"[\s.,]", "", budget_match.group(1))
        try:
            budget_amount = int(raw)
        except ValueError:
            budget_amount = None
    duration_raw = context.get("duration", "")
    duration_days = None
    duration_match = re.search(r"(\d+)", duration_raw or "")
    if duration_match:
        try:
            duration_days = int(duration_match.group(1))
        except ValueError:
            duration_days = None
    if "semaine" in duration_raw:
        duration_days = duration_days * 7 if duration_days is not None else 7
    return {
        "place": context.get("place", ""),
        "duration": duration_raw,
        "duration_days": duration_days,
        "budget_raw": budget_raw,
        "budget_fcfa": budget_amount,
        "intents": context.get("intents", []),
        "constraints": context.get("constraints", []),
        "adults": context.get("adults"),
        "children": context.get("children"),
        "family": "famille" in context.get("constraints", []),
    }

def build_structured_memory(context: dict[str, Any]) -> dict[str, Any]:
    """Return a bounded memory snapshot, separating temporary context from explicit preferences."""
    temporary = {}
    for key in ("place", "budget", "duration", "adults", "children"):
        value = context.get(key)
        if value not in (None, "", []):
            temporary[key] = value

    constraints = list(context.get("constraints") or [])
    if constraints:
        temporary["constraints"] = constraints[:8]
    if "famille" in constraints:
        temporary["family"] = True

    # Only explicit preference language becomes a durable candidate. In this
    # layer it is never persisted; callers may choose whether to retain it.
    query = _normalize(str(context.get("query") or ""))
    preference_patterns = (
        r"\bje prefere\b(.{0,120})",
        r"\bje préfère\b(.{0,120})",
        r"\bj aime\b(.{0,120})",
        r"\bj'aime\b(.{0,120})",
        r"\bje veux toujours\b(.{0,120})",
        r"\bi prefer\b(.{0,120})",
        r"\bi like\b(.{0,120})",
        r"\bi always want\b(.{0,120})",
    )
    durable_candidates = []
    for pattern in preference_patterns:
        match = re.search(pattern, query)
        if match:
            value = re.sub(r"\s+", " ", match.group(1)).strip(" .,:;")
            if value:
                durable_candidates.append(value[:120])
    result = dict(temporary)
    result["temporary"] = temporary
    result["durable_candidates"] = durable_candidates[:2]
    result["source"] = "recent_conversation"
    return result


def build_agent_plan(context: dict[str, Any], intent_context: dict[str, Any]) -> dict[str, Any]:
    """Build a small, deterministic execution plan for complex requests."""
    domain = str(intent_context.get("domain") or "general")
    needs_web = bool(intent_context.get("needs_web_search"))
    planner = should_use_planner(context)
    steps: list[dict[str, Any]] = []

    if needs_web:
        steps.append({"id": "fresh_check", "action": "verify_current_information", "required": True})
    else:
        steps.append({"id": "local_context", "action": "use_structured_senegal_knowledge", "required": True})

    if context.get("place"):
        steps.append({"id": "place", "action": "anchor_answer_to_place", "required": True})

    if planner:
        steps.append({"id": "plan", "action": "build_ordered_plan", "required": True})

    if context.get("budget") or context.get("duration") or context.get("adults") is not None or context.get("children") is not None:
        steps.append({"id": "constraints", "action": "respect_detected_constraints", "required": True})

    if domain in {"business", "employment", "education", "administration", "travel", "transport"} and needs_web:
        steps.append({"id": "sources", "action": "prefer_authoritative_sources", "required": True})

    steps.append({"id": "answer", "action": "respond_with_concrete_next_steps", "required": True})
    return {
        "enabled": bool(planner or needs_web or len(steps) > 2),
        "domain": domain,
        "steps": steps[:7],
        "requires_fresh_verification": needs_web,
        "requires_user_confirmation": False,
    }


# Suggestions avec un lieu (« Prix à Dakar ») : seulement une ville ou une île, écrite avec majuscule et accents.
# « Que faire ensuite ? à senegal » ou « Options à casamance » étaient mal formés. Sans lieu, la suggestion reste une
# relance courte du fil, qui garde le lieu de la question précédente.
_NOT_A_TOWN = {"Delta du Saloum", "Ferlo", "Djoudj", "Niokolo-Koba", "Pays Bassari", "Haute-Casamance",
               "Moyenne-Casamance", "Cap Skirring"}
_FOLLOWUP_TOWNS = {
    _normalize(name): name
    for name in (*REGION_ALIASES, *(place for places in REGION_HIGHLIGHTS.values() for place in places))
    if name not in _NOT_A_TOWN
}


def build_ux_hints(intent_context: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    """Return compact conversation UX hints so the client can adapt without extra buttons."""
    intent = str(intent_context.get("intent") or "general_information")
    place = str(intent_context.get("location") or context.get("place") or "").strip()
    followups: list[str] = []
    labels = {
        "trip_planning": ("Budget", "Transport", "Programme détaillé"),
        "transport": ("Itinéraire", "Prix", "Alternative"),
        "restaurant": ("Options", "Prix", "Localiser"),
        "project": ("Plan d'action", "Budget", "Opportunités"),
        "career": ("Offres", "CV", "Plan d'action"),
        "education": ("Formations", "Conditions", "Plan d'apprentissage"),
        "finance": ("Budget", "Financement", "Comparer"),
        "weather": ("Demain", "Cette semaine", "Prévisions"),
        "photos": ("Plus de photos", "Localiser", "Que voir ?"),
    }
    followups.extend(labels.get(intent, ("Préciser ma demande", "Comparer", "Que faire ensuite ?")))
    town = _FOLLOWUP_TOWNS.get(_normalize(place))
    if town and intent != "photos":
        # « Préciser ma demande » remet le curseur dans la zone de saisie (static/home.js) : jamais de lieu ajouté.
        # Une suggestion en question (« Que faire ensuite ? ») non plus.
        followups = [
            f"{item} à {town}"
            if item not in {"Comparer", "Préciser ma demande"} and " à " not in item and not item.endswith("?")
            else item
            for item in followups
        ]
    mode = "action" if intent in {"trip_planning", "transport", "restaurant", "project", "career", "education", "finance"} else "answer"
    if intent_context.get("needs_images"):
        mode = "visual"
    elif intent_context.get("needs_web_search"):
        mode = "fresh"
    return {
        "mode": mode,
        # Le client s'en sert pour proposer une action intégrée (plan de projet).
        "intent": intent,
        "followups": followups[:3],
        "show_followups": True,
        "compact": True,
    }


def build_intent_context(text: str, history: list[dict[str, Any]] | None = None, *, resolved_context: dict[str, Any] | None = None) -> dict[str, Any]:
    message = str(text or "").strip()
    current_intent = detect_intent(message)
    current_location = detect_location(message)
    recent_users = _recent_user_messages(history)
    resolved_intent = current_intent
    resolved_location = current_location
    context_source = "current_message"
    # Le début doit être un mot entier : « ça » (normalisé « ca ») ne doit pas faire d'une question qui commence
    # par « Ca… » (« Casamance : quelle saison ? », « Capitale du Sénégal ? ») une relance du tour précédent.
    is_short_follow_up = len(message.split()) <= 8 and bool(_SHORT_FOLLOW_UP.match(_normalize(message)))
    words = re.findall(r"[a-z0-9]+", _normalize(message).replace("'", " "))
    # Message elliptique (« Et demain ? », « Demain ? », « Encore ») : il ne se comprend qu'avec le tour
    # précédent. Une question complète qui n'a simplement pas d'intention reconnue (« Quelle langue
    # parle-t-on au Sénégal ? » après la météo) n'est pas un suivi.
    elliptical = is_short_follow_up or len(words) <= 2
    # Renvoi au tour précédent, plus large : « Combien ça coûte ? », « Précise le deuxième jour ».
    refers_back = elliptical or (len(words) <= 8 and any(word in _BACK_REFERENCES for word in words))
    if recent_users:
        # On reprend le sujet précédent pour une vraie relance (« Et pour le budget ? »), pas pour
        # toute question : « Où manger à Dakar ? » après la météo reste une question de restaurant.
        # Une question sans intention reconnue ne reprend celle du fil que si elle est elliptique
        # (« Et demain ? », « Demain ? ») : sinon une question de prix ou d'horaires après la météo
        # devenait une question météo (prévision injectée à la place de la recherche web).
        if resolved_intent == "general_information":
            inherits_intent = is_short_follow_up or (len(words) <= 2 and classify_domain(message) == "general")
        else:
            inherits_intent = is_short_follow_up
        if inherits_intent:
            for previous in recent_users:
                previous_intent = detect_intent(previous)
                if previous_intent != "general_information":
                    resolved_intent = previous_intent
                    context_source = "conversation"
                    break
        if resolved_location is None:
            for previous in recent_users:
                previous_location = detect_location(previous)
                if previous_location is not None:
                    resolved_location = previous_location
                    context_source = "conversation"
                    break
    context_data = resolved_context if resolved_context is not None else infer_senegal_context(history, message)
    context_query = str(context_data.get("query") or "") or contextual_query(history, message)
    if resolved_intent in {"health"}:
        domain = resolved_intent
    elif resolved_intent != current_intent:
        domain = classify_domain(context_query)  # suivi : le sujet du fil (« Et demain ? » après la météo)
    elif current_intent != "general_information":
        # La question a son propre sujet : un sujet plus ancien du fil ne le remplace pas. Sinon
        # « Où manger à Dakar ? » après la météo restreignait la recherche web à anacim.sn.
        domain = classify_domain(message)
    else:
        own_domain = classify_domain(message)
        # Sans sujet propre, seul un message qui renvoie au tour précédent garde le domaine du fil.
        domain = own_domain if own_domain != "general" or not refers_back else classify_domain(context_query)
    # La recherche web et le raisonnement approfondi ne reprennent le fil que pour un message qui s'y
    # réfère : « Quelle langue parle-t-on au Sénégal ? » après une question de prix n'est pas un
    # prix, et après « Pourquoi… ? » elle n'a pas besoin du modèle complexe.
    standalone = bool(recent_users) and not refers_back
    fresh = should_use_web(message, "" if standalone else context_query)
    if standalone:
        deep_query = message
        # Ses propres contraintes (« 5 jours avec 300000 FCFA »), pas celles d'un tour ancien.
        deep_constraints = infer_senegal_context([], message).get("constraints", []) if context_data.get("constraints") else []
    else:
        deep_query = context_query
        deep_constraints = context_data.get("constraints", [])
    return {
        "intent": resolved_intent,
        "domain": domain,
        "location": resolved_location,
        "language": detect_language(message),
        "needs_web_search": fresh,
        "needs_images": resolved_intent == "photos",
        "needs_deep_reasoning": should_use_deep_reasoning({
            "query": deep_query,
            "intents": [resolved_intent],
            "constraints": deep_constraints,
        }),
        "preferred_sources": source_domains(domain),
        "has_context": bool(recent_users),
        "context_source": context_source,
        "query": message,
        "normalized_query": _normalize(message),
        "memory": build_structured_memory(context_data),
        "ux_hints": build_ux_hints({
            "intent": resolved_intent,
            "location": resolved_location,
            "needs_web_search": fresh,
            "needs_images": resolved_intent == "photos",
        }, context_data),
    }
