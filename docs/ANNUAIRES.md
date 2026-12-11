# Inscrire Teranga AI dans les annuaires d'outils

Préparé le 30 novembre 2026 avec le skill `directory-submissions`, à la demande du propriétaire. **C'est le propriétaire
qui s'inscrit** : l'agent ne crée aucun compte, n'envoie aucun formulaire et ne paie rien. Une option payante (« fast
track », « featured ») est refusée par défaut. Aucun avis contre une récompense, aucun échange de badge ou de lien.

Pourquoi : une fiche publiée est une occasion d'être découvert, et elle peut donner un lien vers teranga-ai.fr. Rien ne
garantit qu'elle sera explorée par Google ou reprise par un assistant IA, et certains liens gratuits sont marqués
`nofollow` (sans valeur directe pour le classement). Le site est jeune : peu de sites parlent encore de lui.

## 1. Les 10 annuaires, dans l'ordre

Vérifiés le 30 novembre 2026, par lecture de leur page d'inscription. Un annuaire peut changer ses conditions : relire
la page avant de s'inscrire, et ne rien payer.

| # | Annuaire | Lien d'inscription | Gratuit ? | Compte | Texte à utiliser |
|---|---|---|---|---|---|
| 1 | Future Tools (outils d'IA) | https://www.futuretools.io/submit-a-tool | Aucun prix affiché | Non (e-mail et contrôle anti-robot) | Anglais : `summary_160`, catégorie « Chat » |
| 2 | directory.llmstxt.cloud (fichiers llms.txt) | https://directory.llmstxt.cloud/submit | Oui, offre « Standard » (1 à 3 mois d'attente, lien `nofollow`) ; refuser le « Fast track » à 29 $ | Non (e-mail) | Catégorie « AI » ; adresse du site seulement |
| 3 | llmstxt.site | https://llmstxt.site/submit | Aucun prix affiché | Non (e-mail) | Fichier : https://teranga-ai.fr/llms.txt (pas de llms-full.txt) |
| 4 | llms.txt hub | https://llmstxthub.com/submit | Non indiqué | Oui (GitHub ou e-mail) | Anglais : `summary_100` |
| 5 | Startup Stash | https://startupstash.com/get-listed/ | Oui, « Apply for a free listing » (quelques semaines) ; refuser les offres à 299 $ et plus | E-mail professionnel | Anglais : `description_500` |
| 6 | NewTools.site | https://newtools.site/submit | Oui, première inscription gratuite (24 à 48 h) | Oui | Anglais : `description_500`, logo 512×512, image 1200×630 |
| 7 | Good AI Tools | https://goodaitools.com/get-started | Non indiqué : s'arrêter si c'est payant | Oui (Google ou compte) | Anglais : `description_500` |
| 8 | SaaSHub | https://www.saashub.com/services/submit | Aucun prix affiché | Oui | Anglais. **Risque de refus** : SaaSHub refuse les produits « qui ne sont pas en anglais » ; Teranga est d'abord en français, avec des pages en anglais |
| 9 | There's An AI For That | depuis https://theresanaiforthat.com | **À vérifier par vous** (page fermée aux robots ; l'inscription y est souvent payante) | — | Anglais : `description_500` |
| 10 | AlternativeTo | depuis https://alternativeto.net | **À vérifier par vous** (lien d'ajout non trouvé sans compte) | Oui | Anglais : `summary_160` |

Plus tard, quand l'appli Android sera publique et qu'une vidéo de démonstration existera : **Product Hunt** (préparation
de trois semaines, voir le skill). Pages fermées aux robots le 30 novembre, à regarder par vous : Toolify, F6S, Indie
Hackers.

## 2. Le kit : les mêmes faits partout

| Champ | Valeur |
|---|---|
| Nom | Teranga AI |
| Site | https://teranga-ai.fr |
| Prix | Gratuit, sans compte |
| Langues | Français, anglais, wolof |
| Catégories | AI assistant, Chatbot, Travel, Career / Resume, Education |
| Confidentialité | https://teranga-ai.fr/confidentialite |
| Mentions légales | https://teranga-ai.fr/mentions-legales |
| À propos | https://teranga-ai.fr/a-propos |
| Logo carré | https://teranga-ai.fr/icon-512.png (512×512) |
| Image de partage | https://teranga-ai.fr/og.png (1200×630) |
| Captures (téléphone) | `docs/google-play/capture-1-accueil.png` à `capture-4-fiche-lieu.png` (780×1560) |
| llms.txt | https://teranga-ai.fr/llms.txt |
| E-mail de contact | MANQUANT : une adresse de contact du projet, pas une adresse personnelle |
| Date de lancement | MANQUANT |
| Appli Android | Ne pas l'annoncer : sa fiche Google Play n'est pas encore publique (le 30 novembre, seul le lien de test existe) |

## 3. Les textes à copier

Limites de caractères vérifiées.

**`tagline_40`** (29 caractères)
```
Free AI assistant for Senegal
```

**`tagline_60`** (51 caractères)
```
Free AI assistant for Senegal, with a free CV maker
```

**`summary_100`** (91 caractères)
```
Free AI assistant for Senegal: place guides, practical tips, a CV maker and a trip planner.
```

**`summary_160`** (148 caractères)
```
Free AI assistant for Senegal in French, English and Wolof: 98 place guides, checked practical tips, a free CV maker and a trip planner. No account.
```

**`description_500`** (481 caractères, anglais)
```
Teranga AI is a free AI assistant dedicated to Senegal, for residents, the diaspora and travellers. Ask in French, English or Wolof: it explains places (98 detailed guides), everyday procedures, money and emergency numbers, with checked practical tips and links to official sources. A free CV maker turns your background or an old CV into a clear CV and, with a job offer, a cover letter, without inventing anything. A trip planner builds a day-by-day itinerary. No account needed.
```

**`description_fr_500`** (497 caractères, pour un annuaire en français)
```
Teranga AI est un assistant IA gratuit consacré au Sénégal, pour les habitants, la diaspora et les voyageurs. Posez vos questions en français, en anglais ou en wolof : lieux (98 fiches détaillées), démarches, argent, numéros d'urgence, avec des repères vérifiés et les sources officielles. Un outil de CV gratuit transforme votre parcours ou un ancien CV en CV clair et, avec une offre, en lettre de motivation, sans rien inventer. Un planificateur prépare l'itinéraire jour par jour. Sans compte.
```

Chaque fait vient du site : 98 fiches de lieux (`data/senegal_knowledge.json`), trois langues (accueil), CV et lettre
sans rien inventer (`services/cv.py`), planificateur (`/trip-planner`), sans compte. Aucun nombre d'utilisateurs, aucune
note, aucun avis.

## 4. Après chaque inscription

Noter ici la date, l'annuaire, l'état (envoyé, publié, refusé, payant donc abandonné) et le lien de la fiche. Une fois la
fiche publiée, l'agent peut vérifier le lien vers teranga-ai.fr (méthode « Verify the Actual Backlink » du skill).

| Date | Annuaire | État | Lien de la fiche |
|---|---|---|---|
| | | | |
