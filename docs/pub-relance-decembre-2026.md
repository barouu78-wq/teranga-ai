# Relance des annonces : brouillons (décembre 2026)

Brouillons préparés le 6 décembre 2026. **Rien n'est créé, publié ni payé** : le propriétaire décide de chaque
campagne et de chaque montant. Toutes les promesses viennent des pages du site (`services/cv.py`,
`services/lettre.py`) : gratuit, sans compte, prêt en PDF, 12 modèles, lettre de motivation, « Teranga n'invente rien ».
Aucun chiffre d'utilisateurs, aucun témoignage, aucune durée précise (« quelques minutes », comme la page).

## 0. Avant tout : la campagne Google arrêtée

- « Teranga AI - Search - CV Sénégal » est **activée** (3 €/jour) mais n'a eu **aucune impression du 2 au 6 décembre**
  (Windsor, Google Ads). Dernier clic d'annonce vu dans les journaux du site : 1er décembre, 19 h 10 UTC.
- Google la classe « limitée », sans raison lisible par l'API. Cause la plus probable : paiement refusé ou crédit
  prépayé épuisé. **À vérifier par le propriétaire** : Google Ads → Facturation → Résumé.
- Résultat de la dernière semaine (26 nov. – 1er déc.) : 1 765 impressions, 91 clics, 18,04 €, 7 conversions, soit
  **2,58 € par conversion**. C'est la référence pour juger les autres essais.

## 1. Google Ads : groupe d'annonces « Lettre de motivation »

Les recherches « lettre de motivation » menaient à /cv (environ 15 clics, aucune conversion). La page
/lettre-de-motivation existe depuis le 4 décembre (#738) : un groupe à part dans la même campagne, même budget.

**Page d'arrivée** : `https://teranga-ai.fr/lettre-de-motivation`

**Mots-clés (expression exacte)** : « lettre de motivation », « lettre de motivation gratuite », « modèle lettre de
motivation », « lettre de motivation demande d'emploi », « demande d'emploi », « lettre de motivation sénégal ».

**À exclure dans le groupe CV** : les mêmes expressions, pour que chaque recherche aille à la bonne page.
**À exclure dans toute la campagne** : « jobii » (nom d'un concurrent, clics sans résultat).

**Annonce responsive : titres (30 caractères au plus)**

| # | Titre | Car. |
|---|---|---|
| 1 | Lettre de motivation gratuite | 29 |
| 2 | Ta demande d'emploi, prête | 26 |
| 3 | Pour l'emploi au Sénégal | 24 |
| 4 | Gratuit et sans compte | 22 |
| 5 | À partir de ton parcours | 24 |
| 6 | Réponds à une offre d'emploi | 28 |
| 7 | Teranga n'invente rien | 22 |
| 8 | Ta lettre en PDF | 16 |
| 9 | Avec ton CV, si tu en as un | 27 |

**Descriptions (90 caractères au plus)**

| # | Description | Car. |
|---|---|---|
| 1 | Colle l'offre, écris ton parcours en quelques phrases : ta lettre est prête à envoyer. | 86 |
| 2 | Lettre ou demande d'emploi pour le Sénégal, gratuite et sans compte. Copie ou PDF. | 82 |
| 3 | Teranga écrit à partir de ce que tu as vraiment fait. Rien d'inventé, tout se corrige. | 86 |
| 4 | Pas encore de CV ? Fais-le aussi gratuitement, puis ta lettre à partir de ton CV. | 81 |

**Mesure** : conversion « Lettre créée » à créer dans Google Ads (Outils → Conversions → Site web, catégorie
« Envoi de formulaire de prospect » ou « Autre »), puis son étiquette ajoutée à `GOOGLE_ADS_CONVERSIONS` sur Render
(`lettre:AW-…/…`) après « go Render ». **Prérequis** : la PR #743 doit être fusionnée et déployée. Avant elle, le
site ne reconnaît pas l'action `lettre` et l'étiquette n'aurait aucun effet. Avec elle, la conversion part
seulement après « Accepter », une fois par session.

## 2. Meta (Facebook + Instagram) : test d'une semaine sur le CV

### Objectif et mesure
- **Objectif Meta : Trafic, optimisé pour les clics sur le lien.** Le site n'a pas de pixel Meta (choix de
  confidentialité, CSP stricte) : Meta ne voit pas les CV créés.
- **Mesure côté site** : les lignes d'accès de gunicorn dans les journaux de Render (type `app`) gardent le référent
  complet, paramètres compris. Constat du 6 décembre 2026 : des `POST /api/cv` en 200 y portent le référent
  `https://teranga-ai.fr/cv?gad_source=…&gclid=…` des clics Google. Avec `utm_campaign=cv-test-dec26`, on compte :
  - **arrivées**, à peu près : `GET /static/cv.js` dont le référent contient `cv-test-dec26` (un fichier déjà en
    cache n'est pas redemandé) ;
  - **tentatives** : `/cv/etape/envoi` avec ce référent (un envoi du formulaire, **pas** un CV réussi) ;
  - **CV créés** : `POST /api/cv` en **200** avec ce référent. C'est le seul chiffre qui compte comme résultat.
  Les compteurs du tableau de bord (`stats`, `/cv/etape/…`) ne gardent pas la source : ils ne servent pas ici.
- **À vérifier le premier jour** : qu'au moins une ligne porte `cv-test-dec26`. Le navigateur intégré de
  Facebook ou d'Instagram pourrait retirer le référent. Sinon, couper le test et prévoir un compteur par source.
- **Comparaison** : coût par CV créé (dépense Meta ÷ `POST /api/cv` en 200 avec ce référent), à mettre face aux
  2,58 € par conversion de Google. L'agent `analyste` en fait le compte à la fin du test.

### Budget (à décider par le propriétaire)
Proposition : **3 € par jour pendant 7 jours, soit 21 € au plus**, comme la campagne Google. Le minimum journalier
accepté par Meta pour le Sénégal est à vérifier dans le Gestionnaire de publicités. Ne pas couper avant 5 jours,
sauf annonce refusée.

### Structure
- 1 campagne « Teranga CV · test déc. 2026 », objectif Trafic.
- **Ensemble A, ciblage large** (Advantage+ audience) : Sénégal, 18 ans et plus, langue français.
- **Ensemble B, intérêts** : Sénégal, 18-35 ans, intérêts du type « recherche d'emploi », « emploi », « carrière »
  (noms exacts à choisir dans le Gestionnaire).
- Budget partagé entre A et B (Advantage campaign budget).
- **Catégorie spéciale « Emploi »** : si Meta la demande pour une annonce de CV, l'âge et les intérêts ne sont plus
  réglables : garder alors seulement l'ensemble A.
- 3 annonces par ensemble (les trois angles ci-dessous).

### Les trois annonces

| Angle | Texte principal (accroche ≤ 125 car.) | Titre (≤ 40) | Description (≤ 30) | Bouton |
|---|---|---|---|---|
| **A1 · Pas de CV** | Pas encore de CV ? Écris quelques phrases sur ton parcours : Teranga le met en page, prêt en PDF. C'est gratuit. | Ton CV gratuit en quelques minutes | Prêt en PDF · Sénégal | En savoir plus |
| **A2 · CV + lettre** | Un CV clair pour l'emploi au Sénégal, avec ta lettre de motivation. 12 modèles, téléchargement en PDF, sans compte. | CV et lettre de motivation gratuits | 12 modèles · sans compte | En savoir plus |
| **A3 · Ton vrai parcours** | Stages, petits boulots, bénévolat : tout compte. Teranga met en valeur ce que tu as vraiment fait, sans rien inventer. | Ton vrai parcours, bien présenté | CV gratuit · Sénégal | En savoir plus |

### Liens suivis
```
https://teranga-ai.fr/cv?utm_source={{site_source_name}}&utm_medium=paid&utm_campaign=cv-test-dec26&utm_content=a1
```
(`a2`, `a3` pour les autres annonces ; Meta remplace `{{site_source_name}}` par fb, ig…)

### Visuels
Fabriqués avec les vrais écrans du site (skill `faire-une-video`, capture du serveur local, jamais de faux CV d'une
vraie personne : le nom d'exemple est fictif et le dit).

- **Vidéo 9:16, 15 s, sous-titres incrustés** (Reels, Stories) :
  - 0–3 s : « Pas de CV ? » en grand, puis le champ du parcours qui se remplit.
  - 3–9 s : le CV apparaît, on change de modèle (3 modèles en défilé).
  - 9–13 s : « Télécharger en PDF », puis la lettre de motivation.
  - 13–15 s : « Gratuit · teranga-ai.fr/cv ».
- **Image 1:1 et 4:5** (fil) : l'aperçu d'un CV d'exemple sur téléphone, titre « Ton CV gratuit, prêt en PDF ».

### Après le test
Garder l'ensemble et l'annonce au meilleur coût par CV créé ; couper le reste. Si le coût par CV dépasse nettement
celui de Google, revenir à Google seul.
