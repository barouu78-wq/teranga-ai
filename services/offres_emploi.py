"""Offres d'emploi (/offres-emploi) : des liens vers les sites sénégalais d'offres, rien de recopié.

Décision du propriétaire du 22 novembre 2026 : « on met juste leur lien », l'offre s'ouvre sur le site qui la publie.
Chaque site a été ouvert à la main le jour noté dans `verifie_le` (offres récentes, rien de payant vu pour postuler).
Écartés le 22 novembre 2026 : Go Africa Online (403 aux robots) et Option Carrière (vérification anti-robot) : non
vérifiables, donc absents. Un site qui demande à ne plus figurer ici est retiré sans discussion (skill offres-emploi).
"""

from __future__ import annotations

import json
import re
from html import escape
from urllib.parse import quote, urlencode

from services.site_layout import HEAD_ASSETS, site_footer, site_header, social_meta

SITES_EMPLOI = (
    {
        "nom": "Emploi Dakar", "domaine": "emploidakar.com",
        # Page d'accueil seulement : leurs conditions d'utilisation interdisent les liens profonds.
        "url": "https://www.emploidakar.com/",
        "description": "Offres d’emploi et de stages à Dakar et dans tout le Sénégal. Le site dit que postuler y est gratuit.",
        "verifie_le": "2026-11-22",
    },
    {
        "nom": "Senjob", "domaine": "senjob.com",
        "url": "https://www.senjob.com/sn/offres-d-emploi.php",
        "description": "Offres d’emploi et de stages, surtout à Dakar. Le site publie aussi pour d’autres pays d’Afrique de "
                       "l’Ouest : regarde la ville de l’offre.",
        "verifie_le": "2026-11-22",
    },
    {
        "nom": "Concoursn", "domaine": "concoursn.com",
        "url": "https://concoursn.com/",
        "description": "Concours, bourses, offres d’emploi et de stages, au Sénégal et ailleurs en Afrique : regarde le pays "
                       "de l’offre.",
        "verifie_le": "2026-11-22",
    },
    {
        "nom": "Guichet unique de l’ANPEJ", "domaine": "emploijeunes.sn", "public": True,
        "url": "https://emploijeunes.sn/",
        # Le 22 novembre 2026, sa page d'offres affichait « Aucune offre d'emploi en cours » : présenté comme service.
        "description": "Service public de l’Agence nationale pour la promotion de l’emploi des jeunes : inscription comme "
                       "demandeur d’emploi, orientation et formation.",
        "verifie_le": "2026-11-22",
    },
)

TITRE = "Offres d’emploi au Sénégal : où les trouver · Teranga AI"
DESCRIPTION = ("Les sites où trouver des offres d’emploi et de stages au Sénégal, vérifiés par Teranga. Prépare ton CV "
               "gratuit, puis postule directement sur leur site.")


# Conseils pour reconnaître une offre sérieuse (29 novembre 2026) : des réflexes, aucun fait sur un employeur.
BONNE_OFFRE = (
    "L’employeur est nommé, avec une adresse, un numéro ou un site que tu peux vérifier.",
    "Le poste, les missions et le type de contrat (CDI, CDD, stage) sont écrits clairement.",
    "Une date limite et une façon de postuler sont indiquées.",
    "Personne ne te demande d’argent, ni pour le dossier, ni pour une formation, ni pour un visa.",
)
MAX_METIER, MAX_VILLE = 60, 40


def nettoyer(valeur, maxi: int) -> str:
    """Texte tapé par le visiteur : espaces normalisés, caractères de contrôle retirés, longueur bornée."""
    texte = re.sub(r"[\x00-\x1f\x7f]", " ", str(valeur or ""))
    return " ".join(texte.split())[:maxi].strip()


def _plan(metier: str, ville: str) -> str:
    """Plan de candidature pour un métier (et une ville) : CV pour ce poste, conseil de Teranga, puis les sites."""
    ou = f" à {ville}" if ville else ""
    question = (f"Je cherche un emploi de {metier}{ou} au Sénégal. Où chercher les offres, et que mettre en avant "
                "dans mon CV pour ce poste ?")
    return (f'<section class="emploi-plan" aria-labelledby="emploi-plan-titre"><h2 id="emploi-plan-titre">'
            f'Ta candidature : {escape(metier)}{escape(ou)}</h2><ol>'
            f'<li><p>Un CV centré sur ce poste.</p><a class="cta primary" href="/cv?{escape(urlencode({"poste": metier}))}">'
            f'Faire mon CV pour ce poste</a></li>'
            f'<li><p>Des conseils pour ce métier, demandés à Teranga.</p><a class="cta" href="/?q={escape(quote(question))}">'
            f'Demander conseil à Teranga</a></li>'
            f'<li><p>Puis cherche « {escape(metier)} » dans le moteur de recherche des sites ci-dessous.</p></li>'
            f'</ol></section>')


def _carte(site: dict) -> str:
    etiquette = '<span class="emploi-public">Service public</span>' if site.get("public") else ""
    bouton = "Ouvrir le site" if site.get("public") else "Voir les offres"
    return (f'<li class="emploi-site"><h2>{escape(site["nom"])}{etiquette}</h2>'
            f'<p>{escape(site["description"])}</p>'
            f'<a class="cta" href="{escape(site["url"])}" target="_blank" rel="noopener noreferrer">{bouton}'
            f'<span class="emploi-domaine"> sur {escape(site["domaine"])}</span></a></li>')


def page_offres_emploi(site_url: str, metier: str = "", ville: str = "") -> str:
    url = site_url.rstrip("/") + "/offres-emploi"
    metier, ville = nettoyer(metier, MAX_METIER), nettoyer(ville, MAX_VILLE)
    # Une page par recherche ne doit pas entrer dans Google : la page canonique reste /offres-emploi.
    robots = '<meta name="robots" content="noindex,follow">' if metier else ""
    plan = _plan(metier, ville) if metier else ""
    conseils = "".join(f"<li>{escape(c)}</li>" for c in BONNE_OFFRE)
    donnees = json.dumps({
        "@context": "https://schema.org", "@type": "CollectionPage", "name": "Offres d’emploi au Sénégal", "url": url,
        "description": DESCRIPTION, "inLanguage": "fr",
    }, ensure_ascii=False).replace("</", "<\\/")
    cartes = "".join(_carte(s) for s in SITES_EMPLOI)
    return f"""<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(TITRE)}</title>
<meta name="description" content="{escape(DESCRIPTION)}">
<link rel="canonical" href="{escape(url)}">{robots}
{social_meta(TITRE, DESCRIPTION, url, site_url)}
<script type="application/ld+json">{donnees}</script>
{HEAD_ASSETS}</head><body class="emploi-page">
{site_header("/offres-emploi")}
<main class="emploi-main">
<h1>Offres d’emploi au Sénégal</h1>
<p class="emploi-intro">Les offres sont publiées sur ces sites&nbsp;: le bouton ouvre leur page et tu postules chez eux.
Ces sites ne sont pas partenaires de Teranga.</p>
<div class="emploi-cv"><p><strong>Ton CV d’abord.</strong> Un CV clair, prêt en PDF, fait gratuitement sur Teranga.</p>
<a class="cta primary" href="/cv">Faire mon CV gratuit</a></div>
<form class="emploi-recherche" action="/offres-emploi" method="get">
<p><strong>Quel poste cherches-tu&nbsp;?</strong> Teranga prépare ta candidature.</p>
<label for="emploiMetier">Métier</label>
<input id="emploiMetier" name="metier" type="text" maxlength="{MAX_METIER}" value="{escape(metier)}" required placeholder="Ex. comptable, vendeuse, chauffeur" autocomplete="off">
<label for="emploiVille">Ville (facultatif)</label>
<input id="emploiVille" name="ville" type="text" maxlength="{MAX_VILLE}" value="{escape(ville)}" placeholder="Ex. Dakar, Thiès, Ziguinchor" autocomplete="address-level2">
<button class="cta" type="submit">Préparer ma candidature</button>
</form>
{plan}
<ul class="emploi-sites">{cartes}</ul>
<section class="emploi-bonne-offre"><h2>Reconnaître une bonne offre</h2><ul>{conseils}</ul>
<p>Avant d’envoyer ton CV, reprends les mots de l’annonce qui décrivent ce que tu as vraiment fait.</p></section>
<div class="emploi-alerte" role="note"><p><strong>Ne paie jamais pour obtenir un emploi.</strong> Une vraie offre ne demande
ni frais de dossier, ni formation payante obligatoire, ni argent pour un visa. Vérifie l’entreprise (site, adresse,
numéro) avant d’envoyer tes pièces d’identité.</p></div>
<p class="emploi-note">Liens vérifiés le 22 novembre 2026.
Un site qui ne souhaite plus figurer ici est retiré sur simple demande.</p>
</main>
{site_footer("fr")}
</body></html>"""
