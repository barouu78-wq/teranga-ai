# Teranga AI pour Android et iPhone

Version de travail 0.8.0 · Expo SDK 58 · interface française

Le code mobile est indépendant du site Flask. Il réutilise la base publique du dépôt. Le projet de démonstration test-mobile reste intact. Seule la branche mobile-expo est concernée. Aucune modification du site ni de la fiche Google Play.

## Démarrage rapide sur Windows

Après la première mise à jour ci-dessous, double-cliquer sur `Teranga-Go.cmd` dans le dossier mobile pour tester le code déjà présent sur le PC. Équivalent PowerShell dans ce dossier : `node installer.cjs --rapide`. Le raccourci ne télécharge pas les changements GitHub. Fermer l’ancien tunnel avant de le lancer.

Avec des dépendances valides, ce mode garde les tests, le contrôle des versions, Expo Doctor et l’audit npm puis démarre le tunnel sans refaire les deux exports. Si des dépendances manquent, il repasse en mode complet. Pour valider une version avant compilation, utiliser `node installer.cjs --controle`.

## Mise à jour groupée sur le PC déjà configuré

Ouvrir une nouvelle fenêtre PowerShell et arrêter un éventuel ancien tunnel. Le bloc suivant repart du dépôt, même si la fenêtre précédente se trouvait dans un dossier de compilation temporaire.

```powershell
Set-Location "$HOME\TerangaMobile\mobile" -ErrorAction Stop
if ((git branch --show-current) -ne "mobile-expo") { throw "Branche incorrecte" }
git fetch origin mobile-expo
if ($LASTEXITCODE -ne 0) { throw "Téléchargement interrompu" }
git diff --quiet HEAD FETCH_HEAD -- app.json package-lock.json
if ($LASTEXITCODE -ne 0) { throw "Vérifier la configuration locale avant la mise à jour" }
git merge --ff-only FETCH_HEAD
if ($LASTEXITCODE -ne 0) { throw "Mise à jour interrompue" }
node installer.cjs --reprise
```

Le mode `--reprise` vérifie les dépendances directes avec npm ls et lance l’installation seulement en cas d’échec. La commande sans option conserve l’installation systématique. Le mode `--controle` exige les dépendances déjà installées et s’arrête après les exports, sans tunnel. Les commandes enfants ignorent APP_VARIANT, EAS_PROJECT_ROOT et EAS_NO_VCS, sans modifier la session PowerShell.

Le script lance dans l’ordre les tests, le contrôle des versions, Expo Doctor, l’audit npm avec arrêt au niveau élevé et les exports JavaScript Android et iOS. En mode reprise, le QR code Expo Go apparaît ensuite. Aucune compilation distante, signature ni publication. Un export ne produit ni APK ni application signée. Pour un simple redémarrage dans une fenêtre sans variables EAS temporaires, utiliser npm.cmd run tunnel.

Dans Services, tester le convertisseur hors connexion et les indications d’accès des 95 lieux renseignés. Les informations de transport restent indicatives. La météo appelle Open-Meteo pour la ville choisie et écarte les données de plus de deux heures. Vérifier la connexion, la coupure réseau et le changement de ville.

### Une seule fois, pour recevoir le verrou npm

Le dépôt contient maintenant le verrou et la configuration des icônes. Si le PC a déjà un fichier package-lock.json non suivi ou un app.json local lié à EAS, ne pas lancer de mise à jour aveugle.

1. Fermer les candidatures après enregistrement des copies souhaitées et arrêter le serveur Expo de ce projet. Vérifier la branche mobile-expo et les modifications locales. Sauvegarder app.json et package-lock.json hors du dépôt, puis vérifier les copies octet pour octet.
2. Télécharger origin/mobile-expo. Si le verrou est non suivi, le déplacer hors du dépôt. Mettre de côté la modification de app.json avec git stash push -- mobile/app.json depuis la racine. Conserver le stash.
3. Avancer uniquement par git merge --ff-only origin/mobile-expo. Réintégrer les champs locaux dans le nouveau app.json, notamment expo.extra.eas.projectId et expo.owner si présent. Conserver les nouvelles icônes et le plugin de démarrage. Comparer avec la sauvegarde et vérifier eas.cmd project:info.
4. Depuis mobile, exécuter npm.cmd ci puis npm.cmd test, npm.cmd run test:ecrans -- --runInBand et node installer.cjs --controle. Relancer le tunnel uniquement après succès. Si une étape échoue, arrêter et conserver les sauvegardes.

## Outils de contrôle

- `npm run lint` analyse le code avec ESLint et les règles d’Expo. Les erreurs bloquent, les avertissements sont à relire.
- `npm test` vérifie la logique. `npm run test:ecrans` affiche de vrais écrans avec Jest et Testing Library, sans téléphone.
- Les composants React Native sont chargés dans la préparation Jest avant le premier test, pour que leur compilation sans cache ne consomme pas son délai de cinq secondes. Les interactions et les assertions restent testées dans ce délai.
- GitHub lance ces contrôles, l’audit npm, Expo Doctor et les deux exports à chaque envoi qui touche `mobile/` (`.github/workflows/mobile.yml`).
- Après un changement du logo, `python scripts/images_site.py` redessine aussi `icone.png` et `icone-android.png`.
- Un nouveau paquet s’ajoute avec `npx expo install`, et `package-lock.json` est envoyé avec `package.json`.

## Premier essai sur Windows

Sur le PC équipé de Node.js LTS, npm, Git et @expo/ngrok, arrêter la démo précédente avec Ctrl+C. Dans PowerShell, exécuter chaque ligne séparément. Si une commande échoue, s’arrêter à cette ligne.

```powershell
Set-Location $HOME
git clone --branch mobile-expo --single-branch --depth 1 https://github.com/barouu78-wq/teranga-ai.git TerangaMobile
Set-Location .\TerangaMobile\mobile
npm.cmd install
npm.cmd test
npm.cmd run tunnel
```

Si le dossier existe, ne pas l’écraser. Pour reprendre sur la même branche sans modification locale, ouvrir le dossier mobile puis utiliser git pull --ff-only. Relancer npm.cmd install après un changement de dépendances. Le fichier package-lock.json est versionné. Utiliser npm ci pour une installation identique.

Sur iPhone, utiliser le même compte Expo que sur le PC et scanner le nouveau QR avec Appareil photo. Sur Android, ouvrir le lecteur QR dans Expo Go. Garder la fenêtre ouverte. Le tunnel utilise une URL publique temporaire. Ne pas partager le QR. Arrêter avec Ctrl+C après le test. Sur un réseau privé qui autorise la communication entre appareils, npm.cmd start évite le tunnel.

Pour rouvrir le projet après fermeture de la console, utiliser ces deux lignes.

```powershell
Set-Location "$HOME\TerangaMobile\mobile"
npm.cmd run tunnel
```

## Fonctionnement

- Services affiche directement les outils, sans sélecteur de couleurs. Seules les couleurs de la savane restent, de jour et de nuit ; un téléphone réglé sur une ancienne palette y revient en gardant son mode. Le logo baobab est une copie PNG du symbole sn-logo du site. Les illustrations de static sont copiées au démarrage. La lune et le soleil alternent entre thèmes clair et nuit. Ce choix reste sur le téléphone. Les PDF et les pages web gardent leurs propres couleurs. Toucher le profil pour ouvrir les quatre choix. Les raccourcis du guide réinitialisent la recherche et la région.
- L’accueil adapte deux questions à chaque profil. Le choix FR, EN ou WO fixe la langue des réponses. En anglais, les menus, messages et formulaires sont aussi traduits (src/english.js, clé = texte français, posée avec tr() de src/langue.js) ; un test signale tout texte oublié. Les fiches du guide, le CV et la lettre restent en français. En wolof, les menus restent en français tant qu’un locuteur n’a pas relu une traduction. Le profil et la langue de réponse sont enregistrés localement. Le profil personnalise les suggestions mobiles.
- La discussion utilise une interface React Native. Depuis l’accueil ou une fiche, la question est modifiable. La flèche d’accueil envoie le texte saisi directement. Les suggestions attendent une validation. Chaque combinaison de profil et de langue conserve en mémoire son brouillon d’accueil et jusqu’à 20 échanges. Reprendre la discussion restaure les textes et les fiches du guide, sans fichiers joints. Nouveau efface la discussion active en mémoire. Les profils ne sont pas des comptes privés. La fermeture de l’application termine la session. Les discussions ouvertes depuis les fiches sont indépendantes. Ces actions ne suppriment aucune donnée du serveur.
- À chaque envoi, une WebView invisible ouvre /csrf sur teranga-ai.fr puis récupère le jeton et transmet à /chat le texte, le profil, la langue et au plus 12 messages précédents. Le flux est affiché progressivement. Aucun secret fournisseur embarqué. En cas de coupure, le brouillon est restauré sans nouvel envoi automatique et le texte déjà reçu reste affiché, marqué « Réponse incomplète ». Une ville donnée en réponse à l’IA (« Dakar ») ne demande des photos que si l’échange précédent en montrait. Tous les envois passent par src/Session.jsx. Arrêter interrompt la lecture côté téléphone, sans garantie d’annuler le traitement distant.
- Photos charge à la demande les images du lieu dans la fiche. Galerie du site garde la page complète accessible. Les réponses peuvent afficher des sources HTTPS et jusqu’à quatre images via le relais du site.
- Le guide embarque les fiches du fichier data/senegal_knowledge.json. Le script preparer.js produit src/catalogue.json avant démarrage. Toute modification du contenu se fait dans la source commune, avec vérification des sources. Les photos et les cartes nécessitent une connexion.
- Les identifiants des favoris sont gardés sur cet appareil dans AsyncStorage. Le partage utilise la feuille système. Pour effacer une fiche, ouvrir le carnet, la sélectionner et la retirer.
- Planifier mon voyage et Itinéraire utilisent le même formulaire React Native. La génération passe par le serveur Teranga, avec partage du texte. Cinq circuits du site sont intégrés hors ligne. Les journées structurées peuvent être modifiées, réordonnées, ajoutées ou supprimées. Les dates, le résumé et les conseils ne sont pas recalculés. Tester la lecture, l’impression et le partage avec des données fictives. Ouvrir la carte en ligne à la demande transmet à OpenStreetMap le cadre des régions du voyage. Les services ont des écrans React Native. La galerie web reste facultative. Les cartes externes et les sources sont des liens sortants.

Dans Explorer → Lieux, tester Autour de moi, le refus de permission et les résultats à moins de 100 km. Les coordonnées du téléphone servent uniquement au calcul local. Dans Carnet, programmer puis annuler un rappel local. Vérifier la réception hors de l’application sur les deux plateformes.

## Voix et pièces jointes

Le micro demande la permission au démarrage de la dictée. Arrêter et transcrire envoie le son à /stt. Après 30 secondes ou passage en arrière-plan, confirmer la transcription ou annuler. Relire le brouillon puis envoyer. La lecture de la dernière réponse dépend des voix disponibles sur le téléphone. Elle ne démarre pas seule.

Le trombone accepte une photo convertie en JPEG ou un PDF ou DOCX de 2 Mo maximum. Saisir une question et vérifier le nom du fichier avant de valider. Le fichier est envoyé à /chat. Le sélecteur système peut conserver des copies en cache. Ne pas utiliser de données sensibles pour les tests.

## Vérifier la mise à jour 0.8.0
 
Depuis Accueil puis Services, tester les deux accès au voyage, la validation des dates, la génération, le partage et le retour. Vérifier les autres services sans ouverture automatique du navigateur.

Après la mise à jour groupée, vérifier ces parcours sur appareil.

- Sur Android et iOS, tester le refus du micro, la dictée, son annulation et la correction du brouillon. Vérifier la lecture et son arrêt. Tester photo, PDF et DOCX de démonstration, retrait avant envoi et rejet au-delà de 2 Mo. Vérifier que la question suivante ne renvoie pas le fichier.
- Activer le mode nuit, relancer et contrôler sa mémorisation. Tester le menu de profil, les quatre raccourcis et les grands caractères. Revenir au thème clair avec le soleil.
- Ouvrir la question AIBD, vérifier le brouillon sans page web, envoyer puis poser une deuxième question. Tester Arrêter, Nouveau et Retour. Couper la connexion pendant une demande et vérifier la restauration du texte.
- Sélectionner Diaspora et WO, fermer et rouvrir le projet. Retrouver les deux sélections puis revenir en FR.
- Ouvrir Explorer, Toutes les régions, Thiès et chercher Saly. Contrôler le repère sur la carte et les lieux proches dont Mbour. Les distances sont à vol d’oiseau et ne tiennent pas compte des routes ou des traversées. Trois résultats maximum dans un rayon de 50 km, sans les étapes précédentes.
- Dans Saly, ouvrir Photos puis Retour. Contrôler le lieu et l’attribution des visuels sur la page en ligne. Tester Demander à Teranga puis confirmer manuellement la question, vérifier la réponse, revenir à la fiche.
- Désactiver le réseau une fois le projet ouvert. Vérifier les fiches et les favoris, puis la possibilité de quitter la page web en cas d’erreur. Rétablir le réseau.

## Recette sur chaque plateforme

1. Vérifier la connexion avec npx.cmd expo whoami, installer les dépendances et lancer npm.cmd run verifier. Cette commande teste le guide, vérifie les versions, puis exporte le code pour Android et iOS. Un export ne valide ni une signature ni un appareil.
2. Tester les deux téléphones séparément. Noter le modèle, la version du système, le compte de test sans identifiants privés, le commit et les anomalies.
3. Vérifier que Salaam aleekum apparaît. Basculer entre les quatre profils. Vérifier le préremplissage en français, anglais et wolof. Contrôler que rien ne part à l’IA sans validation.
4. Explorer Dakar puis Gorée. Comparer les fiches, cartes et galeries de Saly et Dakar. Chercher Saint Louis sans tiret, un plat, un mot wolof et une requête sans résultat. Tester le retour Android et la fermeture sur iOS.
5. Ajouter deux favoris, relancer le projet, retrouver puis retirer une fiche. Annuler un partage. Une fois le guide chargé, couper le réseau et lire une fiche. Expo Go peut avoir besoin de la connexion pour un démarrage à froid.
6. Tester tous les liens, les erreurs réseau, le contraste, les grandes polices, VoiceOver et TalkBack sur petit écran. Rétablir la connexion après l’essai.
7. Lancer npm.cmd audit et qualifier chaque résultat. Éviter les mises à niveau forcées. Les alertes du prototype test-mobile doivent être évaluées séparément.

## Plan de reprise et critères de passage

| Étape | Travail et condition pour avancer |
| --- | --- |
| 1 · Inventaire | Conserver le dépôt, la base, les identifiants et la distribution Android existants. Archiver les références de déploiement, vérifier les sauvegardes et tester un retour arrière avant toute migration. |
| 2 · Socle mobile | Cette branche. Finir la recette ci-dessus, figer le verrou npm et obtenir deux tests réels concluants. Aucune diffusion en boutique à ce stade. |
| 3 · Assistant intégré | Définir un contrat mobile versionné avec le serveur. Conserver le CSRF web et les limites existantes. Tester authentification, flux de réponse, annulation, erreur réseau, reprise, quotas et mode dégradé. Aucune clé fournisseur sur le téléphone. |
| 4 · Coûts et qualité | Vérifier le plafond de 5 € par jour souhaité sur tous les fournisseurs et la voix. Le compteur de requêtes existant ne garantit pas une limite monétaire. Bloquer les dépassements avant appel. Mesurer délai du premier mot, coût, précision et absence d’invention sur les questions AIBD, Gorée, météo et tarifs. |
| 5 · Expérience locale | Compléter profils, préférences et interface FR/EN/WO avec relecture humaine. Vérifier noms, coordonnées, attribution et licences des images. Valider chaque résultat par lieu. Trier les données changeantes par source et fraîcheur. |
| 6 · Services natifs | Reprendre cartes, météo, transports, conversion, itinéraires puis voix, pièces jointes, historique effaçable, jeunesse, CV, emploi, hôtes et partenaires. Tester chaque fonction par profil avant de retirer son lien web. |
| 7 · Confidentialité | Inventaire des données, permissions minimales à la demande, rétention, suppression, consentement aux mesures, déclaration des partenaires et liens affiliés. Vérifier les journaux et tester la suppression sur téléphone partagé. |
| 8 · Préproduction | Tests unitaires et intégration mobile, contrôles Flask, sécurité, accessibilité et e2e web du dépôt avant PR. Examiner les changements avec le propriétaire. Tester les builds de développement et les versions signées sur appareils réels. |
| 9 · Distribution | L’ancienne app Android affiche le site. Vérifier la continuité de fr.teranga_ai, la signature Play, le code de version et la migration des données. Définir l’identifiant iOS et les droits Apple avant compilation. Tests internes puis fermés sur Play et TestFlight, validation des règles des boutiques au moment du dépôt. |
| 10 · Lancement | Après accord, déploiement progressif, suivi des plantages, latence, dépenses et retours. Prévoir arrêt du déploiement et correctif signé. Conserver le référencement, les pages web et les liens publics. |

## Traçabilité

Base de départ du dépôt au commit dcbb50508ab7c4a984fe094c68e0fe36c74ecb77. Références internes dans AGENTS.md, data/senegal_knowledge.json, templates/home.html, static/home.js et routes/places.py. Versions mobiles choisies à partir du [manifeste Expo SDK 58](https://github.com/expo/expo/blob/sdk-58/packages/expo/bundledNativeModules.json). Aucun changement de secret, de serveur ou de signature dans cette branche.

## Services mobiles 0.8.0

Le fichier src/services.json contient une copie hors ligne des fiches de services/seo.py (sections, guides, FAQ et questions diaspora), des liens de services/offres_emploi.py, des programmes de services/youth_opportunities.py et des contacts de routes/emergency.py. Actualiser cette copie si les sources évoluent. Les dates, critères et offres sont à confirmer auprès des organismes. Les liens externes demandent confirmation.

Après la mise à jour, lancer node installer.cjs depuis mobile pour installer aussi expo-print et expo-sharing. Préparer un CV et une lettre avec des données fictives, relire et partager le PDF. Vérifier également la recherche sans accents, les filtres des programmes, les fiches hors ligne et le retour depuis une question. Ne pas appeler les services de secours pour tester.

## Confidentialité mobile

La politique de confidentialité et les mentions légales s’ouvrent depuis Services → Confidentialité. Sous chaque réponse de la discussion, « Signaler cette réponse » envoie la question et la réponse à /api/report après confirmation.

Services → Confidentialité → Effacer mes données personnelles demande confirmation. Cette action vise les candidatures, les copies de discussions de tous les profils et langues, les favoris, l’itinéraire de voyage et les PDF temporaires de partage. Les réglages, les originaux et les documents déjà transmis ou exportés restent indépendants.

Au démarrage, les anciens enregistrements JSON sont chiffrés sur place (AES-256-GCM, clé dans Expo SecureStore). Une panne peut laisser des anciens enregistrements en clair. Relancer pour reprendre la migration. Ne pas désinstaller ni effacer les données pour tenter une réparation : sans la clé de cet appareil, les copies chiffrées ne sont pas récupérables. Le chiffrement ne bloque pas la consultation dans l’application ouverte.

Android : sauvegarde automatique désactivée dans la configuration native. Vérifier sur une nouvelle installation de test les refus de permissions et le partage avec des données fictives. Expo Go ne valide pas les permissions du binaire final.

## Calendrier et copie locale

L’itinéraire (créé, modifié ou circuit) est chiffré sur le téléphone et retrouvé à l’ouverture suivante du planificateur. « Supprimer cet itinéraire » l’efface. Les dates, envies et régions choisies ne sont pas gardées.

Dans le planificateur, essayer le calendrier et la saisie manuelle. Vérifier le retour entre 1 et 90 jours après le départ et le changement de mois.

Depuis la discussion de l’accueil, enregistrer volontairement une copie du texte dans le carnet. Une seule copie par profil et langue, limitée à 20 échanges, sans les fichiers joints. Le texte et les favoris sont chiffrés sur cet appareil avant écriture dans AsyncStorage. Les profils ne sont pas des comptes protégés. Ne pas enregistrer de données sensibles. Vérifier la relecture après redémarrage, le changement de langue et la suppression dans Carnet. Nouveau ne supprime pas cette copie.

## Essai interne séparé

Le profil EAS preview prépare Teranga Test avec l’identifiant provisoire fr.terangaai.preview sur Android et iOS. Le profil Android vise un APK interne. Aucun profil de publication ni envoi automatique. Le mode Expo Go garde sa configuration. Vérifier la disponibilité de l’identifiant iOS, les droits et la signature avant une compilation. Le projet EAS n’est pas lié par ces fichiers. Avant tout envoi, contrôler le contenu de l’archive du dépôt et la présence de data/senegal_knowledge.json et des deux images static/savane-mobile*.webp nécessaires à preparer.js.

L’écran de secours couvre les erreurs de rendu des composants enfants de Teranga. Il remonte l’accueil sans réexpédier une question. Les opérations réseau, gestionnaires de clic, erreurs natives ou de démarrage exigent leurs propres contrôles. Aucun rapport automatique à un service externe.

### Isoler les sources de Teranga Test

Depuis mobile, après npm install, exécuter `node essai.cjs`. Ce script régénère le catalogue et les deux paysages puis affiche le chemin d’un nouveau dossier temporaire. Il sélectionne les fichiers mobiles par nom et inclut le verrou npm local. Il faut mettre à jour la liste dans essai.cjs quand on ajoute un module ou une image. Les tests et les scripts de préparation restent dans le dépôt. La copie ne contient ni le serveur Flask ni le dossier Git.

Pour contrôler la copie, ouvrir une seconde fenêtre PowerShell dans le chemin affiché et lancer les commandes une par une. En cas d’erreur, s’arrêter à la première commande en échec.

```powershell
$env:APP_VARIANT = "preview"
npm.cmd ci
npx.cmd --yes expo-doctor
npm.cmd run export:android
npm.cmd run export:ios
```

La commande de préparation ne transmet aucun fichier. Les exports restent locaux. Pour une inspection EAS ultérieure, travailler dans cette copie, définir EAS_NO_VCS à 1 et EAS_PROJECT_ROOT au chemin absolu de la copie dans cette fenêtre. Contrôler l’archive avec eas build:inspect au stade archive et le profil preview avant toute compilation. Une connexion Expo peut être demandée. Relancer la préparation après chaque modification du projet. Ce dossier temporaire ne sert pas à conserver la configuration de signature.

### Vérifier le chat après la mise à jour

- Écrire une question à l’accueil, ouvrir le micro puis revenir sans enregistrer. Vérifier la saisie. Refaire le test avec le trombone et le retour système Android.
- Demander des renseignements sur Saly. Si la réponse contient une référence à Saly, ouvrir sa fiche et ses photos, puis revenir à la réponse. Vérifier que les détails proviennent du guide de Thiès. La fiche reste accessible à la reprise de la session en mémoire. La copie du carnet reste limitée au texte.
- Ouvrir une source Teranga dans la discussion. Pour un lien externe, essayer Annuler avant de vérifier l’ouverture volontaire. Vérifier les thèmes clair et sombre.
- Les changements nécessitent une nouvelle copie de test pour une future compilation. Un APK déjà généré conserve son code d’origine.

### Vérifier le CV et la lettre de motivation

Les six modèles sont dans src/cvModeles.js : le texte corrigé est lu une seule fois (poste, lieu, dates, tâches, compétences), puis habillé. Un CV qui dépasse à peine une page est réduit de 10 % au plus. Les 17 anciens modèles sont retirés : un document déjà enregistré garde son texte et prend un modèle proche. Les polices (SIL OFL 1.1, src/policesCv-LICENCE.txt) sont intégrées au PDF. Corniche et Kédougou s’inspirent des mises en page « Oblique » de salomonelli/best-resume-ever et « Gengar » de reactive-resume/reactive-resume (MIT), sans reprise de code.

- Depuis l’accueil, ouvrir chaque outil. Sans connexion, préparer un CV avec une formation seule, corriger l’aperçu puis revenir au formulaire. Écrire une lettre avec son propre texte. Reprendre le CV et vérifier que les corrections sont intactes.
- Les champs communs alimentent les prochaines préparations. Les aperçus existants restent indépendants. Les champs, les aperçus et les choix de modèle sont chiffrés sur le téléphone par Teranga et retrouvés si l’application se ferme. La photo et le fichier joint ne sont pas gardés. Quitter la candidature après confirmation efface ces brouillons. L’enregistrement volontaire conserve une copie du texte par type, son modèle et sa couleur sous forme chiffrée dans AsyncStorage. Les pièces jointes, le portrait et le formulaire sont exclus. Tester la reprise après redémarrage puis l’effacement de chaque copie. Les fichiers PDF partagés restent indépendants.
- Avec des données fictives, vérifier qu’une lettre fournie avec le CV s’ouvre sans deuxième demande. Modifier la lettre, revenir au CV puis rouvrir la lettre. Annuler une nouvelle rédaction et vérifier que les deux textes restent disponibles.
- Sur chaque plateforme, contrôler le retour depuis le sélecteur, le clavier et la dernière ligne d’un PDF de plusieurs pages. Vérifier que les remarques de relecture restent hors du PDF. Un fichier joint au CV est réservé à sa rédaction avec IA.
- Comparer les 6 modèles (Corniche, Kédougou, Saloum, Manjak, Gorée, Plateau), avec et sans photo, sur un exemple fictif puis sur un aperçu corrigé dans « Voir la mise en page ». Le rendu continu ne prédit pas la pagination. Vérifier le PDF partagé après un changement de modèle, puis contrôler que chaque document garde son propre style.
- En mode « Lettre guidée », saisir des phrases complètes. Les réponses et le texte libre restent locaux. Pour une rédaction avec IA, seuls le parcours, les points à mettre en avant, le poste, l’entreprise et l’offre alimentent la requête.

### Parcours de candidature sur appareil

Avec la version de test installée (fr.terangaai.preview) et [Maestro](https://github.com/mobile-dev-inc/maestro) disponible sur le poste de test, lancer depuis mobile :

```sh
maestro test .maestro/candidature.yaml
```

Utiliser un appareil de test sans brouillon en cours. Le scénario relance l’application sans effacer le stockage et utilise des données fictives. Il vérifie les deux aperçus et le choix du modèle, sans appel de rédaction ni partage. Pour vérifier le fonctionnement hors ligne, couper le réseau avant le lancement. Ce scénario ne cible ni Expo Go ni la version de production.

À contrôler séparément sur Android et iOS : ouvrir les liens /cv et /lettre-de-motivation depuis le chat, revenir à la question non envoyée, modifier le poste après création puis vérifier l’avertissement de partage. Les erreurs réseau ne provoquent pas de renvoi automatique.

### Contrôle rapide après mise à jour sur téléphone

Essayer sur Android et iOS avec des informations fictives. Les vérifications locales ne remplacent pas les essais des permissions, du clavier et des fonctions de partage.

| Écran | Manipulation | Résultat attendu |
|---|---|---|
| Services et thème | Ouvrir Services, passer en mode nuit puis relancer | Les outils apparaissent directement ; le mode jour ou nuit est conservé, aux couleurs de la savane |
| Accueil | Écrire un brouillon en Voyageur FR, passer à Diaspora puis WO et revenir | Chaque combinaison retrouve son propre texte |
| Discussion | Couper la connexion pendant une réponse puis revenir | La question reste disponible, sans renvoi automatique |
| Carnet | Copier un échange, changer de profil, revenir puis supprimer la copie et relancer | La copie reste limitée au profil et à la langue, puis disparaît après suppression |
| Explorer | Chercher Saly, ouvrir la fiche et ses photos, revenir, tester sans réseau | Bonne région et bonne fiche, état hors ligne lisible |
| Voyage | Créer un trajet, modifier les dates, annuler la nouvelle demande puis revoir et partager le premier trajet | Dates et texte d’origine, choix modifiés encore présents au retour |
| CV et lettre | Corriger une lettre puis changer de modèle et consulter le PDF | Texte corrigé, remarques de relecture absentes du PDF |
| Services | Saisir un montant, changer de ville pour la météo, tester une recherche sans accent | Conversion disponible hors ligne et météo de la ville choisie ou erreur explicite |
| Permissions | Refuser le micro et la position, annuler le choix de fichier | Retour possible, saisie intacte |

## Vérifier les cartes et la lecture sur téléphone

- Depuis l’accueil, ajouter Gorée au carnet avec le signet. Ouvrir la fiche et retirer le lieu. Vérifier le résultat dans Carnet après redémarrage.
- Ouvrir les photos d’un lieu puis revenir à la liste. Si la première photo est encore en cache et les données de la galerie ont moins de 24 h, la carte affiche la vignette et le crédit disponible. En mode avion, les autres cartes gardent leur repère sans télécharger d’image.
- Activer la réduction des animations dans les réglages du téléphone. Changer d’onglet, retoucher l’onglet actif et ouvrir une fiche. Vérifier que les transitions sont désactivées.
- Dans une longue conversation, remonter puis toucher « Aller en bas ». Vérifier que le bouton disparaît en fin de lecture et que le texte copié garde ses rubriques.

## Contenus repris du site

Les données de référence proviennent de la version dcbb505 du site. Les fiches et les questions fréquentes de services/seo.py complètent src/services.json, avec l’annuaire de services/youth_projects.py. Les circuits de services/itineraires.py utilisent les identifiants du catalogue et les régions de services/trip_planner.py. Ce sont des instantanés à réviser quand la source change. Les 15 styles web sont adaptés au générateur mobile à une colonne, en plus d’Atlas et Argile.

Vérifier sur téléphone le plein écran des photos, les filtres de l’annuaire et les liens des guides. Les options web complémentaires se trouvent dans Services → Version web intégrée. Les accès en ligne ne synchronisent pas automatiquement les données saisies dans les écrans natifs.

## Préparer une copie TestFlight sur Windows

Depuis le dossier mobile lié à EAS, vérifier le compte et le projet avec eas.cmd project:info. L’identifiant proposé fr.terangaai.mobile doit être disponible dans l’équipe Apple. Si la fiche existe, utiliser son identifiant exact comme argument de testflight.cjs.

```powershell
$copie = node testflight.cjs fr.terangaai.mobile
if ($LASTEXITCODE -ne 0 -or !$copie) { throw "Préparation interrompue" }
Set-Location -LiteralPath $copie -ErrorAction Stop
$env:APP_VARIANT = "testflight"
$env:EAS_NO_VCS = "1"
$env:EAS_PROJECT_ROOT = "$PWD"
npm.cmd ci
if ($LASTEXITCODE -ne 0) { throw "Installation interrompue" }
npx.cmd expo config --type public
```

Le profil testflight est créé uniquement dans cette copie autonome. Vérifier le nom, l’identifiant iOS et le lien EAS. Si le propriétaire confirme la compilation distante et son coût éventuel, utiliser dans cette copie `eas.cmd build --platform ios --profile testflight`. Vérifier l’équipe Apple et la signature dans EAS. Créer la fiche iOS correspondante dans App Store Connect si elle manque. L’envoi à Apple est une action séparée, avec `eas.cmd submit --platform ios --id ID_DE_COMPILATION_EAS` en remplaçant le dernier argument. Vérifier la conformité et l’accès du groupe interne TestFlight après traitement. Fermer cette console pour retrouver les variables habituelles.
