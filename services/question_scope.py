"""Choisir les repères utiles au chat. La conversation complète reste disponible pour le modèle."""
import re

from .guide_modes import detect_modes
from .intelligence import continues_plan, detect_intent, detect_location, infer_senegal_context, refers_to_thread
from .practical_facts import matching_topics
from .senegal_knowledge import classify_domain, names_own_subject
from .text import fold_text
from .weather import _names_unknown_place


_LOCAL = re.compile(r"\b(?:senegal\w*|senegaal|teranga|cfa|fcfa|xof|wolof|pulaar|aibd|ninea|woyofal|campusen|magal|gamou|tabaski|korite|tamkharit|fouta|senegambie)\b")
_CODE = re.compile(
    r"\b(?:python|javascript|typescript|html|css|sql|java|programmation|programming|debugger|debogue\w*|"
    r"ecris un script|write a script|ecris du code|write code)\b"
)
_PHOTO_TECHNIQUE = re.compile(
    r"\b(?:compresser|retoucher|redimensionner|modifier|recadrer|convertir|prendre|traiter|"
    r"compress|edit|resize|crop|convert|take)\b.{0,50}\b(?:images?|photos?|pictures?)\b"
)
_TRAVAIL = re.compile(
    r"\b(?:redige\w*|reformule\w*|traduis|traduire|corrige\w*|resous|resoudre|demontre|equations?|"
    r"poeme|dissertation|une histoire pour|un conte|un resume|derivee|combien font|"
    r"tableau excel|write|rewrite|translate|solve|proof|poem|a story for)\b"
)
_QUESTION = re.compile(
    r"^(?:explique|expliquez|pourquoi|comment (?:fonctionne|faire)|que sais tu|c est quoi|qu est ce|quel(?:le)? est|"
    r"qui est|que signifie|explain|can you help|what (?:is|are)|how (?:do|does|to)|why|who is)\b"
)
# Un lieu explicite remplace le lieu hérité. Une comparaison ou un trajet qui nomme
# aussi le Sénégal conserve ses fiches. Le décalage avec Paris est un repère de la diaspora.
_AILLEURS = re.compile(
    r"\b(?:au monde|dans le monde|coupe du monde|mondial\w*|worldwide|in the world|"
    r"japon|japan|bresil|brazil|canada|maroc|france|chine|china|etats unis|united states|"
    r"paris|londres|london|tokyo|abidjan|casablanca|new york|montreal|bamako)\b"
)
_LIEU_NOMME = re.compile(r"\b(?:au|aux|en|du|in|of|to)\s+[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}\b")
_LOCAL_IMPLICITE = re.compile(
    r"\b(?:decalage|diaspora|depuis|retour|fuseau|visa pour venir|transfert|envoi|envoyer|"
    r"frontiere\w*|pays voisins?|heure de plus|difference de temps)\b"
)


def _local(message, knowledge, people):
    texte = fold_text(message)
    if _LOCAL.search(texte) or detect_location(message) or names_own_subject(knowledge, message):
        return True
    if infer_senegal_context([], message).get("place"):
        return True
    # Une personne peut être nommée par son seul nom de famille, comme Senghor.
    mots = set(re.findall(r"[a-z]{4,}", texte))
    return any(mots.intersection(fold_text(person["name"]).split()) for person in people if isinstance(person, dict) and person.get("name"))


def _sujet(message, knowledge, people, *, has_previous):
    """Une demande autonome peut se passer des fiches locales, même après un séjour à Dakar."""
    texte = fold_text(message)
    if _local(message, knowledge, people):
        return ""
    if _CODE.search(texte) or _PHOTO_TECHNIQUE.search(texte):
        return "technique"
    if _LOCAL_IMPLICITE.search(texte):
        return ""
    if _AILLEURS.search(texte) or _LIEU_NOMME.search(message):
        return "monde"
    if detect_intent(message) == "weather" and _names_unknown_place(message):
        return "monde"
    if refers_to_thread(message) or matching_topics(message):
        return ""
    if _TRAVAIL.search(texte):
        return "general"
    # « À un enfant » ne peut pas modifier le nombre de voyageurs au premier tour.
    if has_previous and continues_plan(message):
        return ""
    if detect_modes(message) or classify_domain(message) != "general":
        return ""
    if _QUESTION.search(texte) or re.search(r"\b(?:actualites sur|derniers resultats|latest news|latest results)\b", texte):
        return "general"
    return ""


def sujet_general(message, previous, knowledge, people):
    """Retourne le sujet et le début du fil utile aux outils. Aucun champ de profil envoyé par le client."""
    questions = [i for i, turn in enumerate(previous) if turn["role"] == "user"]
    sujet = _sujet(message, knowledge, people, has_previous=bool(questions))
    if sujet:
        return sujet, []
    if not (refers_to_thread(message) or len(message.split()) <= 2):
        return "", previous
    if _local(message, knowledge, people) or matching_topics(message):
        return "", previous
    for i in reversed(questions):
        question = previous[i]["content"]
        sujet = _sujet(question, knowledge, people, has_previous=i != questions[0])
        if sujet:
            return sujet, previous[i:]
        if not refers_to_thread(question) or detect_location(question):
            break
    return "", previous
