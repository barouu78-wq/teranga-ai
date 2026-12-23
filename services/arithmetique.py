"""Arithmétique exacte pour les demandes qui ne contiennent qu'un calcul."""
import operator
import re
from fractions import Fraction

_DEBUT = re.compile(
    r"^(?:calcule(?:r|z)?|combien (?:font|fait|vaut)|ça fait combien|calculate|what is|how much is)\b\s*:?\s*",
    re.IGNORECASE,
)
_NOMBRE = r"(?:[0-9]{1,3}(?: [0-9]{3})+|[0-9]+)(?:[.,][0-9]+)?"
_POURCENT = re.compile(rf"({_NOMBRE})\s*% *(?:de|of) +({_NOMBRE})", re.IGNORECASE)
_JETON = re.compile(rf"{_NOMBRE}|[^ ]")
_DATE = re.compile(
    r"[0-9]{1,2}([-/])[0-9]{1,2}\1(?:[0-9]{2}|[0-9]{4})"
    r"|[0-9]{4}([-/])[0-9]{1,2}\2[0-9]{1,2}"
)
# Écritures courantes qui ne demandent pas de calcul : 77-123-45-67 (téléphone), 2026-2027 (période).
_TELEPHONE = re.compile(r"(?=(?:[^0-9]*[0-9]){7})[0-9]{2,4}(?:[-/][0-9]{2,4}){2,}")
_INTERVALLE = re.compile(r"[0-9]{1,2}(?:-[0-9]{1,2}){1,2}")  # 9-18 (horaires), 18-25 (âges), 4-4-2
_DISPONIBILITE = re.compile(r"(?:5|6|7|24)/7")
_PERIODE = re.compile(r"(?:19|20)[0-9]{2} ?[-/] ?(?:19|20)[0-9]{2}")
_OPERATIONS = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv}
_PRIORITE = {"+": 1, "-": 1, "*": 2, "/": 2}


def _nombre(texte):
    nombre = texte.replace(" ", "").replace(",", ".")
    entier, _, fraction = nombre.partition(".")
    # « 1,250 » peut valoir 1,25 ou 1250 selon la convention de l'auteur.
    if len(nombre) > 18 or (len(fraction) == 3 and entier != "0"):
        raise ValueError
    return Fraction(nombre)


def _calcul(expression):
    pourcent = _POURCENT.fullmatch(expression)
    if pourcent:
        return _nombre(pourcent[1]) * _nombre(pourcent[2]) / 100
    jetons = _JETON.findall(expression.translate(str.maketrans("xX×÷−", "***/-")))
    if len(jetons) > 48:
        raise ValueError
    # Une petite grammaire fermée. On lit uniquement nombres, signes et parenthèses.
    it = iter(jetons)
    courant = next(it, "")
    operations = 0
    division_par_zero = False

    def lire(priorite=1):
        nonlocal courant, operations, division_par_zero
        signe = 1
        if courant in ("+", "-"):
            signe = -1 if courant == "-" else 1
            courant = next(it, "")
        if courant == "(":
            courant = next(it, "")
            valeur = lire()
            if courant != ")":
                raise ValueError
        else:
            valeur = _nombre(courant)
        valeur *= signe
        courant = next(it, "")
        while _PRIORITE.get(courant, 0) >= priorite:
            symbole = courant
            courant = next(it, "")
            droite = lire(_PRIORITE[symbole] + 1)
            # Même après une division par zéro, vérifier la syntaxe jusqu'au bout.
            if symbole == "/" and droite == 0:
                division_par_zero = True
            elif not division_par_zero:
                valeur = _OPERATIONS[symbole](valeur, droite)
            operations += 1
        return valeur

    valeur = lire()
    if courant or not operations:
        raise ValueError
    if division_par_zero:
        raise ZeroDivisionError
    return valeur


def _afficher(valeur, langue):
    # Garder la fraction réduite si la décimale serait arrondie.
    entier, reste = divmod(abs(valeur.numerator), valeur.denominator)
    chiffres = ""
    for _ in range(10):
        if not reste:
            break
        chiffre, reste = divmod(reste * 10, valeur.denominator)
        chiffres += str(chiffre)
    if reste:
        return str(valeur)
    separateur = "," if langue == "fr" else "."
    return ("-" if valeur < 0 else "") + str(entier) + (separateur + chiffres if chiffres else "")


def calcul_direct(message, langue):
    """Réserver au modèle toute consigne complémentaire, date, ambiguïté ou expression trop longue."""
    if len(message) > 160 or not re.search(r"[0-9]", message):
        return None
    texte = " ".join(message.split())
    expression = _DEBUT.sub("", texte).rstrip(" ?=")
    if _DATE.fullmatch(expression) or expression == "24/7":
        return None
    # « Calcule 2027-1960 » ou « 2027-1960 = » reste un calcul : la demande est explicite.
    explicite = expression != texte.rstrip(" ?=") or "=" in texte
    if not explicite and (_TELEPHONE.fullmatch(expression) or _PERIODE.fullmatch(expression)
                          or _DISPONIBILITE.fullmatch(expression)):
        return None
    # « 2x + 3 » peut contenir une inconnue et « 0x10 » un nombre hexadécimal.
    if re.search(r"[xX] *[+−-]|(?<![0-9.,])0[xX][0-9]", expression):
        return None
    if not re.fullmatch(r"[0-9 .,()+*/xX×÷−-]+", expression) and not _POURCENT.fullmatch(expression):
        return None
    try:
        valeur = _calcul(expression)
    except ValueError:
        return None
    except ZeroDivisionError:
        return "Division by zero is undefined." if langue == "en" else "La division par zéro est impossible."
    # « 9-18 » collé et négatif : un intervalle, pas une soustraction. « 9 - 18 » ou « Calcule 9-18 » reste calculé.
    if valeur < 0 and not explicite and _INTERVALLE.fullmatch(expression):
        return None
    resultat = _afficher(valeur, langue)
    return f"{expression.replace('*', '×')} = {resultat}"
