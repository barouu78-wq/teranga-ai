"""Boutons de réponse tirés de la question finale de l'IA.

Quand une réponse finit par un choix net (« Tu préfères une soirée tranquille ou plutôt musique et sortie ? »), les
options deviennent les boutons sous la réponse : un appui suffit pour continuer, au lieu de suggestions génériques
(« Préciser ma demande », « Comparer »). Prudence d'abord : une formule de choix reconnue, deux ou trois options
courtes, sinon aucun bouton tiré de la réponse et les suggestions du serveur restent (services/intelligence.py).
"""
import re
from typing import Any

MAX_CHOICES = 3
MAX_CHOICE_WORDS = 8
MAX_CHOICE_CHARS = 40

# Formules qui annoncent un choix. La plus à gauche gagne : « Tu préfères X ou plutôt Y ? » garde « tu préfères ».
_LEAD_INS = (
    "tu préfères", "vous préférez", "tu préférerais", "vous préféreriez", "tu veux", "vous voulez",
    "tu voudrais", "vous voudriez", "tu cherches", "vous cherchez", "tu es plutôt", "vous êtes plutôt",
    "tu aimerais", "vous aimeriez", "ça te dit", "ça vous dit", "je te propose", "je vous propose", "plutôt",
    "would you prefer", "do you prefer", "would you rather", "do you want", "would you like",
    "are you looking for", "are you after", "rather",
)
_LEAD_IN = re.compile(r"(?<!\w)(" + "|".join(sorted(map(re.escape, _LEAD_INS), key=len, reverse=True)) + r")(?!\w)")
_SENTENCE_END = re.compile(r"(?<=[.!?…])\s+")
_LIST_COLON = re.compile(r":\s+")
# « X, Y ou Z », « X ou bien Y » : la virgule ou le « ou »/« or » séparent les options.
_SPLIT = {
    "ou": re.compile(r"\s*\bou\s+(?:bien\s+)?|\s*,\s*"),
    "or": re.compile(r"\s*\bor\s+|\s*,\s*"),
}
_QUESTION_WORD = re.compile(
    r"(?<!\w)(?:où|quoi|quel|quelle|quels|quelles|lequel|laquelle|lesquels|lesquelles|comment|combien|"
    r"what|which|where)(?!\w)", re.I)
# Pas un choix à appuyer : « Tu veux que je te donne les horaires ou les prix ? », « si tu veux… », et une option
# qui est une phrase ou une question (« tu pars quand ou avec qui ? », « quel moyen de transport préfères-tu »).
_NOT_A_CHOICE = re.compile(
    r"^(?:que\b|qu'|si\b|if\b|that\b|me to\b|tu\b|vous\b|je\b|j'|il\b|elle\b|on\b|you\b|i\b|we\b|"
    r"quel|lequel|laquelle|lesquel|comment\b|combien\b|pourquoi\b|quand\b|où\b|"
    r"what\b|which\b|how\b|why\b|when\b|where\b)", re.I)


def _final_question(reply: str) -> str:
    lines = [line.strip() for line in str(reply or "").replace("’", "'").splitlines() if line.strip()]
    if not lines or not lines[-1].endswith("?"):
        return ""
    return _SENTENCE_END.split(lines[-1])[-1]


def reply_choices(reply: str) -> list[str]:
    """Les deux ou trois options de la question finale de la réponse, ou [] si le choix n'est pas net."""
    question = _final_question(reply)
    match = _LEAD_IN.search(question.lower())
    # Sans formule de choix, des deux-points annoncent aussi la liste, s'ils suivent une question : « Tu viens d'où :
    # du Plateau, des Almadies… ? ». Pas « Dernière question : quel transport préfères-tu, le taxi ou le bus ? ».
    if not match and not _QUESTION_WORD.search(" ".join(_LIST_COLON.split(question)[:-1])):
        return []
    rest = question[match.end() if match else 0:].rstrip("?").strip(" ,:")
    # « Tu veux parler de quoi : un lieu à visiter, un plat… ? » : les choix suivent les deux-points. Seulement
    # suivis d'une espace : ceux d'une heure (« partir à 9:00 ou après le déjeuner ») ne coupent rien.
    rest = _LIST_COLON.split(rest)[-1].strip()
    connector = next((word for word in ("ou", "or") if re.search(rf"\b{word}\s", rest)), "")
    # Virgule juste avant « ou » : « Saint-Louis, plus calme, ou Saly » (précision) ou « X, Y, or Z » (liste) ?
    # Impossible à trancher sans comprendre la phrase : aucun bouton plutôt qu'une précision prise pour un choix.
    if not connector or re.search(rf",\s*{connector}\s", rest):
        return []
    choices = []
    for part in _SPLIT[connector].split(rest):
        option = re.sub(r"^plutôt\s+|\s+plutôt$|^rather\s+", "", part.strip(), flags=re.I).strip()
        if not option or _NOT_A_CHOICE.match(option):
            return []
        if len(option) > MAX_CHOICE_CHARS or len(option.split()) > MAX_CHOICE_WORDS:
            return []
        choices.append(option[0].upper() + option[1:])
    return choices if 2 <= len(choices) <= MAX_CHOICES else []


def ux_with_reply_choices(ux: dict[str, Any] | None, reply: str) -> dict[str, Any] | None:
    """Les indications d'interface de la réponse, avec les options de sa question finale comme boutons.

    Une copie : le dictionnaire du payload n'est jamais modifié. ``from_reply`` dit au client d'afficher les
    libellés tels quels (ils sont déjà dans la langue de la réponse)."""
    choices = reply_choices(reply)
    if not choices:
        return ux
    out = dict(ux) if ux else {"mode": "answer", "compact": True}
    out.update(followups=choices, show_followups=True, from_reply=True)
    return out
