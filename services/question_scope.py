"""Choisir les repères utiles au chat. La conversation complète reste disponible pour le modèle."""
import re

from .guide_modes import detect_modes
from .intelligence import detect_location, refers_to_thread
from .practical_facts import matching_topics
from .senegal_knowledge import names_own_subject
from .text import fold_text


_LOCAL = re.compile(r"\b(?:senegal\w*|senegaal|teranga|cfa|fcfa|xof|wolof|pulaar|aibd|ninea|woyofal|campusen|magal|gamou|tabaski|korite|tamkharit|fouta|senegambie)\b")
_CODE = re.compile(
    r"\b(?:python|javascript|typescript|html|css|sql|java|programmation|programming|debugger|debogue\w*|"
    r"ecris un script|write a script|ecris du code|write code)\b"
)
_TRAVAIL = re.compile(
    r"\b(?:redige\w*|reformule\w*|traduis|traduire|corrige\w*|resous|resoudre|demontre|equations?|"
    r"poeme|dissertation|write|rewrite|translate|solve|proof|poem)\b"
)
_QUESTION = re.compile(
    r"^(?:explique|expliquez|pourquoi|comment fonctionne|c est quoi|qu est ce|quel(?:le)? est|"
    r"qui est|que signifie|explain|what (?:is|are)|how (?:do|does)|why|who is)\b"
)
# Un lieu explicite remplace le lieu hérité. Une comparaison ou un trajet qui nomme
# aussi le Sénégal conserve ses fiches. Le décalage avec Paris est un repère de la diaspora.
_AILLEURS = re.compile(
    r"\b(?:au monde|dans le monde|mondial\w*|worldwide|in the world|"
    r"japon|japan|bresil|brazil|canada|maroc|france|chine|china|etats unis|united states|"
    r"paris|londres|london|tokyo|abidjan|casablanca|new york|montreal|bamako)\b"
)
_LIEU_NOMME = re.compile(r"\b(?:à|au|aux|en|du|des|in|of|to)\s+[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{2,}\b")
_LOCAL_IMPLICITE = re.compile(
    r"\b(?:decalage|diaspora|depuis|retour|fuseau|visa pour venir|transfert|envoi|envoyer|"
    r"frontiere\w*|pays voisins?|heure de plus|difference de temps)\b"
)


def _local(message, knowledge, people):
    texte = fold_text(message)
    if _LOCAL.search(texte) or detect_location(message) or names_own_subject(knowledge, message):
        return True
    # Une personne peut être nommée par son seul nom de famille, comme Senghor.
    mots = set(re.findall(r"[a-z]{4,}", texte))
    return any(mots.intersection(fold_text(person["name"]).split()) for person in people if isinstance(person, dict) and person.get("name"))


def _sujet(message, knowledge, people):
    """Une demande autonome peut se passer des fiches locales, même après un séjour à Dakar."""
    texte = fold_text(message)
    if _local(message, knowledge, people):
        return ""
    if _CODE.search(texte):
        return "code"
    if _LOCAL_IMPLICITE.search(texte):
        return ""
    if _AILLEURS.search(texte) or _LIEU_NOMME.search(message):
        return "monde"
    if refers_to_thread(message) or matching_topics(message) or detect_modes(message):
        return ""
    if _TRAVAIL.search(texte) or _QUESTION.search(texte):
        return "general"
    return ""


def sujet_general(message, previous, knowledge, people):
    """Retourne le sujet et le début du fil utile aux outils. Aucun champ de profil envoyé par le client."""
    sujet = _sujet(message, knowledge, people)
    if sujet:
        return sujet, []
    if not (refers_to_thread(message) or len(message.split()) <= 2):
        return "", previous
    if _local(message, knowledge, people) or (not refers_to_thread(message) and matching_topics(message)):
        return "", previous
    for i in range(len(previous) - 1, -1, -1):
        turn = previous[i]
        if turn["role"] != "user":
            continue
        question = turn["content"]
        sujet = _sujet(question, knowledge, people)
        if sujet:
            return sujet, previous[i:]
        if not refers_to_thread(question) or detect_location(question):
            break
    return "", previous
