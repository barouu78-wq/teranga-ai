"""Mode autonome : réponse de secours quand l'IA est indisponible (panne, quota, délai dépassé).

Chaîne de repli : OpenAI, puis Claude si la clé Anthropic existe (voir services/backup_ai.py), puis
ce module : Teranga répond avec sa propre base vérifiée, sans appel réseau. Les faits sont repris
TELS QUELS (aucune reformulation, aucun fait ajouté) :

- le lieu ou le plat cité dans la question (data/senegal_knowledge.json) ;
- les prochaines fêtes du calendrier (services/events.py) quand la question en parle, avec le statut
  de la date : les dates lunaires restent marquées « estimée » ;
- les repères pratiques vérifiés qui correspondent (services/practical_facts.py : urgences, santé,
  argent, papiers…), 3 sujets au plus et un plafond de caractères, repère par repère ;
- les personnalités nommées (data/senegal_people.json), les dossiers d'histoire dont un mot-clé est cité
  (royaumes du Cayor, du Waalo…) et les phrases sûres en wolof ou en pulaar quand la question parle de ces
  langues (data/senegal_knowledge.json) : le même texte que celui donné à l'IA, sans rien y changer.

Quand rien ne correspond, `knowledge_fallback(..., always=True)` ne renvoie pas None mais un message
honnête (pas de réponse prête, jamais d'invention) avec les pages utiles du site, et les numéros
d'urgence seulement si la question touche à une urgence. Une urgence reçoit toujours ce message, même
sans `always` : jamais une erreur sèche quand quelqu'un a besoin d'un numéro. Texte brut : le chat
l'affiche tel quel.
"""

from __future__ import annotations

import datetime as _dt
import re
from collections import Counter

from services.events import _asked, french_date, upcoming_events
from services.guide_modes import detect_modes
from services.intelligence import refers_to_thread
from services.places import mentioned_places
from services.practical_facts import TOPICS, matching_topics
from services.senegal_knowledge import _fold
from services.seo import region_slug
from services.text import fold_text

MAX_TOPICS = 3  # sujets pratiques au plus (comme matching_topics)
MAX_CHARS = 3000  # caractères de repères au plus : on ajoute des repères entiers, jamais coupés
MAX_EVENTS = 3  # fêtes au plus
WHOLE_TOPIC_CHARS = 1200  # un sujet aussi court est repris en entier ; un sujet plus long est trié par pertinence

_INTRO = {
    "fr": "L'assistant IA est momentanément indisponible. Voici ce que je sais déjà :",
    "en": "The AI assistant is temporarily unavailable. Here is what I already know (in French):",
}
_OUTRO = {
    "fr": "Réessaie dans un moment pour une réponse complète et personnalisée.",
    "en": "Please try again in a moment for a complete answer.",
}

# Titre de chaque sujet de practical_facts.TOPICS (français, anglais). Un sujet ajouté plus tard sans titre ici
# s'affiche sous « Repères pratiques » : rien ne casse, mais on peut lui donner son titre.
_TITLES = {
    "urgences": ("Urgences et sécurité", "Emergencies and safety"),
    "sante": ("Santé", "Health"),
    "premiers_secours": ("Premiers secours", "First aid"),
    "argent": ("Argent et paiements", "Money and payments"),
    "arnaques": ("Arnaques à éviter", "Scams to avoid"),
    "mobile_money": ("Mobile money", "Mobile money"),
    "sim": ("Téléphone et internet", "Phone and internet"),
    "electricite": ("Électricité", "Electricity"),
    "heure": ("Heure", "Time"),
    "visa": ("Entrée au Sénégal (visa)", "Entering Senegal (visa)"),
    "saison": ("Saisons", "Seasons"),
    "entreprise": ("Créer une activité", "Starting a business"),
    "transport": ("Transports", "Getting around"),
    "foncier": ("Terrain et immobilier", "Land and property"),
    "vente": ("Vendre et fixer ses prix", "Selling and pricing"),
    "papiers": ("Papiers et état civil", "Papers and civil registry"),
    "factures": ("Électricité prépayée (Woyofal)", "Prepaid electricity (Woyofal)"),
    "protection": ("Santé et protection sociale", "Health cover and social protection"),
    "etudes": ("Études et bourses", "Studies and grants"),
    "langue": ("Langues", "Languages"),
    "joj": ("JOJ Dakar 2026", "Dakar 2026 Youth Olympic Games"),
    "teranga": ("Teranga", "Teranga"),
}
_DEFAULT_TITLE = ("Repères pratiques", "Practical facts")
_EVENTS_TITLE = ("Prochaines fêtes et événements", "Upcoming holidays and events")
_FACTS = {name: facts for name, _, facts in TOPICS}
# Mots de liaison et de question, sans valeur pour choisir un repère (texte sans accents, comme fold_text).
_STOP_WORDS = frozenset(
    "les des une aux que qui quoi dans pour avec sans mon mes ton tes son ses sur par est sont ont pas plus "
    "comment quel quelle quels quelles faire fait faut peut peux veux dois puis cas apres avant chez "
    "the and for with what how can are you that this from does have should where when which".split()
)

# Question de fêtes sans fête nommée (« quelles fêtes ? », « jours fériés ») : les prochaines du calendrier.
# Une fête privée (anniversaire, mariage…) n'est pas le calendrier national.
_GENERIC_EVENTS = re.compile(r"\bfetes?\b|\bferies?\b|\b(public|bank|national|religious) holidays?\b|\bupcoming (holidays?|feasts?)\b")
_PRIVATE_PARTY = re.compile(r"anniversaire|mariage|bapteme|soiree|birthday|wedding|\bparty\b")
# « L'Aïd » seul peut être la Korité ou la Tabaski : les deux sont montrées (mais pas « first aid »).
_AID = re.compile(r"(?<!first )\b(aid|eid)\b")
_STATUS = {
    "fr": ("date confirmée", "date estimée, à confirmer"),
    "en": ("confirmed date", "estimated date, to be confirmed"),
}

# Urgence que ni « urgences » ni « premiers_secours » (practical_facts) ne déclenchent : incendie, noyade,
# crise cardiaque, étouffement… Mots précis seulement : « saignant » (un steak) ou « étouffant » (la chaleur)
# n'en sont pas.
_URGENCY_WORDS = re.compile(
    r"\bincendie|\bau feu\b|\bprend feu\b|\bnoyade\b|\bnoye(e|s|es)?\b|\bse noie\b|\bhemorragi|crise cardiaque|"
    r"\betouff(e|ee|es|er|ement)\b|\bempoisonn|\boverdose\b|\bon fire\b|\bhouse fire\b|\bdrown|\bbleeding\b|"
    r"\bunconscious\b|heart attack|\bchoking\b|\bpoison|\bseizure\b"
)

_NO_ANSWER = {
    "fr": ("L'assistant IA est momentanément indisponible, et je n'ai pas de réponse prête pour cette question dans la "
           "base vérifiée du site. Je préfère ne rien inventer."),
    "en": ("The AI assistant is temporarily unavailable, and I have no ready answer to this question in the site's "
           "verified knowledge base. I would rather not make anything up."),
}
_EMERGENCY_TITLE = {"fr": "En cas d'urgence", "en": "In an emergency (text in French)"}
_PATHS_TITLE = {"fr": "Ces pages du site peuvent déjà aider :", "en": "These pages of the site may already help:"}
# Pages qui existent sur le site (routes/places.py, emergency.py, events.py, services/trip_planner.py).
_PATHS = (
    ("teranga-ai.fr/lieux", "Lieux à visiter au Sénégal, avec histoire, carte et photos",
     "Places to visit in Senegal, with history, map and photos"),
    ("teranga-ai.fr/urgences", "Urgences : numéros utiles, lisible hors connexion",
     "Emergencies: useful numbers, readable offline"),
    ("teranga-ai.fr/calendrier-fetes-senegal", "Calendrier des fêtes et événements",
     "Calendar of holidays and events"),
    ("teranga-ai.fr/trip-planner", "Planificateur de voyage (itinéraire jour par jour), à réessayer quand l'assistant sera revenu",
     "Trip planner (day-by-day itinerary), to try again once the assistant is back"),
)


MAX_PEOPLE = 2  # personnalités au plus
MAX_DOSSIER_CHARS = 1500  # pour les dossiers d'histoire repris : des parties entières, jamais coupées
MAX_DOSSIERS = 2  # dossiers à égalité (« Parle-moi du Fouta ») : chacun dans sa part de MAX_DOSSIER_CHARS
_PEOPLE_TITLE = ("Personnalités", "Notable people (text in French)")
_LANGUAGE_TITLES = {
    "wolof_phrases": ("Phrases utiles en wolof", "Useful Wolof phrases", "wo"),
    "pulaar_phrases": ("Phrases utiles en pulaar", "Useful Pulaar phrases", "pu"),
}
# Même déclencheur que le contexte de l'IA (services/senegal_knowledge.py) : la langue est nommée.
_LANGUAGE_ASKED = {
    "wolof_phrases": re.compile(r"(?<![a-z])wolof(?![a-z])"),
    "pulaar_phrases": re.compile(r"(?<![a-z])(pulaar|pular|peule?s?|peulh|haalpulaar|halpulaar|fouta|fuuta|futa|fulfulde)(?![a-z])"),
}
# Mot d'un nom qui est aussi un mot courant : seul, il ne désigne personne (« how tall is… »).
_COMMON_NAME_WORDS = frozenset({"tall"})


def _name_words(text: object) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", _fold(str(text or ""))))


def _people_text(message: str, people, lang: str) -> str:
    """Fiches des personnalités nommées dans la question, telles quelles (premier paragraphe, comme pour l'IA).

    Il faut au moins un mot du nom qui n'appartient qu'à cette personne (« Anta », « Senghor ») : « Diop » ou
    « El Hadji » seuls en désignent plusieurs, et ne suffisent pas."""
    entries = [(person, _name_words(person.get("name"))) for person in people or [] if isinstance(person, dict)]
    usage = Counter(word for _, words in entries for word in words)
    asked = _name_words(message)
    chosen = []
    for order, (person, words) in enumerate(entries):
        hits = asked & words
        if any(usage[word] == 1 and len(word) >= 3 and word not in _COMMON_NAME_WORDS for word in hits):
            chosen.append((-len(hits), order, person))
    lines = []
    for _, _, person in sorted(chosen, key=lambda item: item[:2])[:MAX_PEOPLE]:
        fiche = str(person.get("text", "")).split("\n", 1)[0].strip()
        period = f" ({person['period']})" if person.get("period") else ""
        lines.append(f"{person.get('name')}{period} : {fiche}")
    return _section(_PEOPLE_TITLE[1 if lang == "en" else 0], lines) if lines else ""


def _dossier_pattern(dossier: dict) -> re.Pattern | None:
    pattern = dossier.get("_match")  # préparé par load_senegal_knowledge
    if pattern is None and dossier.get("triggers"):
        triggers = sorted({_fold(t).strip() for t in dossier["triggers"] if _fold(t).strip()}, key=len, reverse=True)
        pattern = re.compile(r"(?<![a-z0-9])(?:" + "|".join(re.escape(t) for t in triggers) + r")(?![a-z0-9])")
    return pattern


def _dossiers_text(message: str, knowledge: dict) -> str:
    """Dossier d'histoire qui cite le plus de mots-clés distincts de la question : titre et premières parties entières.

    « fouta » est un mot-clé du royaume du Fouta-Toro comme du Fouta d'aujourd'hui : « les almamys du Fouta » cite
    deux mots du premier et l'emporte ; à égalité (« Parle-moi du Fouta »), les deux, chacun dans sa part de la limite."""
    folded = _fold(message)
    scored = []
    for dossier in knowledge.get("history_dossiers") or []:
        pattern = _dossier_pattern(dossier) if isinstance(dossier, dict) else None
        hits = len(set(pattern.findall(folded))) if pattern is not None else 0
        if hits:
            scored.append((hits, dossier))
    if not scored:
        return ""
    best = max(hits for hits, _ in scored)
    chosen = [dossier for hits, dossier in scored if hits == best][:MAX_DOSSIERS]
    budget = MAX_DOSSIER_CHARS // len(chosen)
    texts = []
    for dossier in chosen:
        kept, used = [], 0
        for section in dossier.get("sections") or []:
            if kept and used + len(section) > budget:
                break
            kept.append(str(section))
            used += len(section)
        if kept:
            texts.append(_section(f"Histoire — {dossier.get('title')}", kept))
    return "\n\n".join(texts)


def _phrases_text(message: str, knowledge: dict, lang: str) -> str:
    """Phrases sûres de la base (wolof, pulaar) quand la question nomme la langue : « Merci » = « Jërëjëf »."""
    folded = _fold(message)
    parts = []
    for key, (title_fr, title_en, column) in _LANGUAGE_TITLES.items():
        phrases = [item for item in knowledge.get(key) or [] if isinstance(item, dict) and item.get(column)]
        if not phrases or not _LANGUAGE_ASKED[key].search(folded):
            continue
        meaning = "en" if lang == "en" else "fr"
        lines = [f"{item[column]} = {item.get(meaning) or item.get('fr')}" for item in phrases]
        parts.append(_section(title_en if lang == "en" else title_fr, lines))
    return "\n\n".join(parts)


def _first_sentences(text: str, count: int = 2) -> str:
    parts = re.split(r"(?<=[.!?])\s+", str(text or "").strip())
    return " ".join(parts[:count]).strip()


def _place_text(place: dict) -> str:
    lines = [f"{place.get('name', '')} ({place.get('region', '')}) : {place.get('summary', '')}".strip()]
    history = _first_sentences(place.get("history", ""))
    if history and history not in lines[0]:
        lines.append(history)
    what = [item.strip() for item in str(place.get("what_to_see", "")).split(";") if item.strip()]
    if what:
        lines.append("À voir : " + ", ".join(what) + ".")
    if place.get("access"):
        lines.append("Comment y aller : " + str(place["access"]))
    return "\n".join(lines)


def _matched_dish(dishes, message: str) -> dict | None:
    folded = _fold(message)
    for dish in dishes or []:
        pattern = dish.get("_match") if isinstance(dish, dict) else None
        if pattern is not None and pattern.search(folded):
            return dish
    return None


def _section(title: str, lines) -> str:
    """Titre puis une puce par ligne (texte brut)."""
    return title + "\n" + "\n".join(f"• {line}" for line in lines)


def _ranked_facts(name: str, folded: str) -> list[str]:
    """Repères du sujet, dans l'ordre où on les garde. Aucun n'est modifié.

    Un sujet court est repris en entier. Un sujet long (arnaques, papiers, premiers secours…) regroupe des
    repères très différents : garder les premiers donnerait du paludisme pour une brûlure. On garde donc
    d'abord le repère « Cadre : » du sujet (précautions de santé, toujours utile), puis ceux dont le titre
    (avant « : ») ou le texte contiennent des mots de la question, les meilleurs d'abord. Si aucun mot ne
    les distingue, l'ordre du tableau est conservé."""
    facts = list(_FACTS[name])
    if sum(len(fact) for fact in facts) <= WHOLE_TOPIC_CHARS:
        return facts
    cadre = [fact for fact in facts if fact.startswith("Cadre :")]
    others = [fact for fact in facts if fact not in cadre]
    texts = {fact: fold_text(fact) for fact in others}
    titles = {fact: text.split(" : ", 1)[0][:80] for fact, text in texts.items()}

    def found(word: str, text: str) -> bool:
        return re.search(rf"\b{re.escape(word)}", text) is not None

    words = {w for w in re.findall(r"\w+", folded) if len(w) >= 3 and w not in _STOP_WORDS}
    # Dans le texte, un mot présent dans la moitié des repères ne distingue rien (« faux », « argent »).
    body_words = {w for w in words if sum(found(w, text) for text in texts.values()) <= len(others) // 2}

    def score(fact: str) -> int:
        return 3 * sum(found(w, titles[fact]) for w in words) + sum(found(w, texts[fact]) for w in body_words)

    scores = {fact: score(fact) for fact in others}
    top = max(scores.values(), default=0)
    # Les repères presque aussi pertinents que le meilleur (le reste du sujet ne répond pas à la question).
    relevant = sorted((fact for fact in others if top and 2 * scores[fact] > top), key=lambda fact: -scores[fact])
    return cadre + (relevant or others)


def _practical_text(message: str, lang: str) -> str:
    """Repères pratiques vérifiés de la question, tels quels : titre de sujet puis puces.

    3 sujets au plus (les plus précis d'abord, comme matching_topics). Sous le plafond de caractères, on
    garde les premiers repères de chaque sujet, un tour après l'autre, et on n'en coupe aucun."""
    folded = fold_text(message)
    names = matching_topics(message, MAX_TOPICS)
    ranked = {name: _ranked_facts(name, folded) for name in names}
    kept = {name: 0 for name in names}
    used = 0
    live = list(names)
    rank = 0
    while live:
        for name in tuple(live):
            facts = ranked[name]
            if rank >= len(facts) or (used and used + len(facts[rank]) > MAX_CHARS):
                live.remove(name)
                continue
            used += len(facts[rank])
            kept[name] = rank + 1
        rank += 1
    index = 1 if lang == "en" else 0
    return "\n\n".join(
        _section(_TITLES.get(name, _DEFAULT_TITLE)[index], ranked[name][: kept[name]]) for name in names if kept[name]
    )


def _event_line(event: dict, lang: str) -> str:
    when = french_date(event["start"]) + (f" au {french_date(event['end'])}" if event["end"] else "")
    status = _STATUS[lang][0 if event["confirmed"] else 1]
    return f"{event['name']} — {event['place']} : {when} ({status}). {event['tips']}"


def _events_text(message: str, lang: str, today: _dt.date | None) -> str:
    """Fêtes nommées dans la question, sinon les prochaines si elle parle des fêtes en général."""
    folded = _fold(message)
    upcoming = upcoming_events(today)
    chosen = [event for event in upcoming if _asked(event, folded)]
    if not chosen and _AID.search(folded):
        chosen = [event for event in upcoming if "Korité" in event["name"] or "Tabaski" in event["name"]]
    if not chosen and _GENERIC_EVENTS.search(folded) and not _PRIVATE_PARTY.search(folded):
        # « Les prochains jours fériés ? » : les fêtes seulement ; un événement sportif (JOJ) n'en est pas une.
        chosen = [event for event in upcoming if event["kind"] != "sport"]
    if not chosen:
        return ""
    return _section(_EVENTS_TITLE[1 if lang == "en" else 0], [_event_line(event, lang) for event in chosen[:MAX_EVENTS]])


def _is_urgent(message: str) -> bool:
    return "urgences" in matching_topics(message) or bool(_URGENCY_WORDS.search(_fold(message)))


def no_ready_answer(message: str, lang: str = "fr") -> str:
    """Quand rien ne correspond : le dire honnêtement, sans rien inventer, et indiquer les pages utiles.

    Les numéros d'urgence (repris de practical_facts) ne sont rappelés que si la question touche à une urgence."""
    lang = "en" if lang == "en" else "fr"
    index = 1 if lang == "en" else 0
    parts = [_NO_ANSWER[lang]]
    if _is_urgent(message):
        parts.append(_section(_EMERGENCY_TITLE[lang], _FACTS["urgences"][:2]))
    colon = " : " if lang == "fr" else ": "
    parts.append(_section(_PATHS_TITLE[lang], [f"{texts[index]}{colon}{path}" for path, *texts in _PATHS]))
    parts.append(_OUTRO[lang])
    return "\n\n".join(parts)


_CASAMANCE = re.compile(r"(?<![a-z])casamance(?![a-z])")
# « Basse-Casamance », « moyenne Casamance » : seulement la région de cette partie (relecture de #759).
_CASAMANCE_PART = re.compile(r"(?<![a-z])(basse|moyenne|haute)[\s-]*casamance(?![a-z])")
_CASAMANCE_TITLE = {"fr": ("Casamance", "Casamance : ses trois régions"),
                    "en": ("Casamance (text in French)", "Casamance: its three regions (text in French)")}


def _casamance_text(message: str, knowledge: dict, lang: str) -> str:
    """« Que faire en Casamance ? » : les régions dont le dossier se présente comme Basse-, Moyenne- ou
    Haute-Casamance (Ziguinchor, Sédhiou, Kolda), avec leurs textes tels quels et le lien vers leur guide.
    La Casamance n'est pas une région administrative : aucune réponse prête quand l'IA marche (quick_answers)."""
    folded = _fold(message)
    if not _CASAMANCE.search(folded):
        return ""
    asked_parts = {part.group(1) for part in _CASAMANCE_PART.finditer(folded)}
    lines = []
    for region in knowledge.get("regions") or []:
        dossier = region.get("regional_dossier") if isinstance(region, dict) else None
        identity = str((dossier or {}).get("identity") or "")
        parts = {part.group(1) for part in _CASAMANCE_PART.finditer(_fold(identity))}
        if not parts or not region.get("name") or (asked_parts and not parts & asked_parts):
            continue
        line = f"{region['name']} : {identity}"
        if region.get("highlights"):
            line += " À ne pas manquer : " + ", ".join(region["highlights"]) + "."
        lines.append(line + f" Guide : teranga-ai.fr/regions/{region_slug(region['name'])}")
    title = _CASAMANCE_TITLE["en" if lang == "en" else "fr"][len(lines) == 3]
    return _section(title, lines) if lines else ""


_MARKET_TITLE = ("Négocier au marché", "Bargaining at the market (text in French)")
_AI_INSTRUCTION = re.compile(r"\bne cite pas\b|\bdonne la méthode\b", re.I)


def _market_text(message: str, knowledge: dict, lang: str) -> str:
    """« Comment négocier au marché ? » : la fiche « markets_bargaining » de la base, telle quelle (savoir-vivre,
    méthode sans aucun prix, phrases wolof). Même détection que l'IA (services/guide_modes.py) : ni un loyer, ni un
    vol au marché, ni le marché du travail. L'entraînement (« joue le vendeur ») reste à l'IA : ici, la méthode."""
    if not detect_modes(message) & {"market", "market_practice"}:
        return ""
    module = (knowledge.get("knowledge_modules") or {}).get("markets_bargaining") or {}
    # « price_method » mêle une consigne pour l'IA (« Sans prix de référence fiable, ne cite pas de montant… ») et
    # des conseils au lecteur : seul le premier conseil qui n'est pas une consigne est repris (« Comparer dans deux
    # ou trois boutiques… ») ; le reste (taxis) sort du sujet.
    method = [str(item) for item in module.get("price_method") or [] if not _AI_INSTRUCTION.search(str(item))]
    lines = [str(item) for item in module.get("stable_knowledge") or []] + method[:1]
    phrases = [pair for pair in module.get("phrases_wolof") or [] if isinstance(pair, (list, tuple)) and len(pair) == 2]
    if phrases:
        lines.append("Phrases utiles en wolof : " + " ; ".join(f"« {wo} » = {fr}" for wo, fr in phrases) + ".")
    return _section(_MARKET_TITLE[1 if lang == "en" else 0], lines) if lines else ""


def _answer_parts(text: str, places, dishes, lang: str, today: _dt.date | None, people=(),
                  knowledge: dict | None = None) -> list[str]:
    """Lieu ou plat cité dans `text`, personnalités, histoire, phrases utiles, fêtes et repères pratiques qui
    correspondent (textes de la base, tels quels)."""
    knowledge = knowledge if isinstance(knowledge, dict) else {}
    extra = [_people_text(text, people, lang), _dossiers_text(text, knowledge), _phrases_text(text, knowledge, lang),
             _market_text(text, knowledge, lang)]
    found = mentioned_places(text, places or [], limit=1)
    by_id = {str(p.get("id")): p for p in places or [] if isinstance(p, dict)}
    body = ""
    if found:
        body = _place_text(by_id.get(found[0]["id"], found[0]))
    else:
        dish = _matched_dish(dishes, text)
        if dish:
            where = f" Où : {dish['where']}." if dish.get("where") else ""
            body = f"{dish.get('name')} : {dish.get('text')}{where}"
        else:
            body = _casamance_text(text, knowledge, lang)  # un lieu de Casamance nommé garde sa fiche seule
    return [part for part in (body, *extra, _events_text(text, lang, today), _practical_text(text, lang)) if part]


def knowledge_fallback(
    message: str, places, dishes=(), lang: str = "fr", *, always: bool = False, today: _dt.date | None = None,
    context: str = "", people=(), knowledge: dict | None = None,
) -> str | None:
    """Réponse tirée de la base du site : lieu ou plat cité, fêtes, repères pratiques qui correspondent.

    `context` est la question enrichie du sujet du fil (payload « contextual_query ») : quand la question seule
    ne donne rien et qu'elle renvoie au fil (« Comment y aller ? » après Gorée, « Et pour un incendie ? » après les
    urgences), la réponse vient du sujet de la conversation ; une question autonome ne le reprend pas (relecture
    Codex de #530). Renvoie None quand rien ne correspond, sauf si `always` est vrai ou si la question touche à une
    urgence : le message honnête de `no_ready_answer` est alors renvoyé. `today` fixe la
    date de référence du calendrier (tests)."""
    lang = "en" if lang == "en" else "fr"
    parts = _answer_parts(message, places, dishes, lang, today, people, knowledge)
    if not parts and context and fold_text(context) != fold_text(message) and refers_to_thread(message):
        parts = _answer_parts(context, places, dishes, lang, today, people, knowledge)
    if not parts:
        return no_ready_answer(message, lang) if always or _is_urgent(message) else None
    return f"{_INTRO[lang]}\n\n" + "\n\n".join(parts) + f"\n\n{_OUTRO[lang]}"
