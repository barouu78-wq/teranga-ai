"""Repère « teranga » : ce que veut dire le mot.

Sources (lues le 10 décembre 2026) :
- Wikipédia, « Teranga (Sénégal) » (https://fr.wikipedia.org/wiki/Teranga_(S%C3%A9n%C3%A9gal)) : « teranga », parfois
  écrit « teraanga », est un mot wolof qui peut se traduire par « hospitalité » ; notion de respect, d'hospitalité
  et d'accueil qui appartient à la culture du Sénégal en général et à celle des Wolofs en particulier.
- Wiktionnaire, « teranga » (https://fr.wiktionary.org/wiki/teranga) : nom wolof, « l'hospitalité » ; employé aussi
  en français du Sénégal (« la teranga »). L'étymologie qu'il propose (« teer », accueillir) y est marquée
  « référence nécessaire » : elle n'est pas reprise.
Seulement une question sur le mot : le nom du site (« Teranga AI », « Teranga Hôtes »), un hôtel ou les « Lions de la
Teranga » (surnom de l'équipe nationale de football) ne déclenchent rien.
"""

_WORD = r"\bteraa?nga\b(?! (?:ai|hotes?)\b)"
_MEANING = r"(?:veut dire|voulait dire|signifi\w*|\bsens\b|definition|\bmean\w*|c est quoi|qu est ce)"

TOPICS = (
    ("teranga",
     rf"{_MEANING}\W+(?:\w+\W+){{0,4}}?{_WORD}|{_WORD}\W+(?:\w+\W+){{0,5}}?{_MEANING}|"
     rf"(?<!lions de )\bla {_WORD}",
     ("Teranga (parfois écrit teraanga) : mot wolof qui se traduit par « hospitalité ». Il désigne une notion de "
      "respect, d'hospitalité et d'accueil propre à la culture du Sénégal, et à celle des Wolofs en particulier ; "
      "en français du Sénégal, on parle aussi de « la teranga ».",)),
)
SPECIFIC_FIRST = ("teranga",)
