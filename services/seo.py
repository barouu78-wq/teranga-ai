from flask import Response
import json
from html import escape
from urllib.parse import quote

from services.site_layout import HEAD_ASSETS, asset_url, body_tag, site_footer, site_header
import os

SITE_URL = os.getenv("SITE_URL", "https://teranga-ai.fr").rstrip("/")

SEO_PAGES = {
    "senegal": {
        "title": "Guide Sénégal : Dakar, Gorée, 14 régions | Teranga AI",
        "description": "Guide pratique du Sénégal : Dakar, Gorée, météo, où manger, AIBD. Assistant gratuit en français, anglais et wolof.",
        "h1": "Guide du Sénégal",
        "intro": "Teranga AI aide à s'orienter au Sénégal : une question, une réponse courte. Horaires et tarifs se vérifient le jour J.",
        "sections": [
            ("Que demander", "Météo Dakar, ferry Gorée, trajet AIBD, ceebu jen, quartiers pour manger, les 14 régions."),
            ("Repères", "14 régions. Dakar pour l'arrivée. Saint-Louis, Lac Rose, Petite Côte, Touba, Casamance au sud."),
            ("Langues", "Français, anglais et wolof."),
        ],
        "faq": [
            ("Teranga AI est-il gratuit ?", "Oui. Aucune inscription n'est obligatoire."),
            ("Ça marche dans quelle langue ?", "Français, anglais et wolof."),
        ],
        "related": [("meteo-dakar", "Météo Dakar"), ("visiter-goree", "Gorée"), ("regions-senegal", "14 régions")],
    },
    "meteo-dakar": {
        "title": "Météo Dakar aujourd'hui : chaleur, vent, ciel | Teranga AI",
        "description": "Météo Dakar du jour. Demandez à Teranga AI les conditions avant Gorée, Ngor ou l'aéroport AIBD.",
        "h1": "Météo Dakar",
        "intro": "Le temps à Dakar change vite. Demandez la météo à Dakar aujourd'hui pour une réponse courte.",
        "sections": [
            ("Questions utiles", "Météo Dakar aujourd'hui, demain à Ngor, vérifier avant le ferry Gorée."),
            ("Saisons", "Saison sèche plutôt novembre-mai, pluies souvent de juin à octobre. Ce sont des repères, pas une prévision."),
            ("Ensuite", "Ajoutez un lieu : plage, île, AIBD. Teranga peut enchaîner avec une carte."),
        ],
        "faq": [
            ("La météo est-elle en direct ?", "L'assistant peut chercher les conditions récentes. Précisez aujourd'hui ou demain."),
            ("Et hors Dakar ?", "Oui : Saint-Louis, Saly, Ziguinchor, Cap Skirring."),
        ],
        "related": [("visiter-goree", "Gorée"), ("restaurants-dakar", "Où manger"), ("senegal", "Guide")],
    },
    # Page unique de Gorée en français : /lieux/goree y renvoie sa canonique et /fr/goree-island y redirige
    # (PLACE_CANONICAL_PATHS, FR_EQUIVALENTS). Sources (relevé du 22 novembre 2026) : billet en ligne et tarif adulte,
    # au-senegal.com/goree-reservez-desormais-votre-billet-de-chaloupe-en-ligne,18591.html ; taxe communale,
    # au-senegal.com/chaloupe-de-goree,322.html ; Maison des Esclaves, au-senegal.com/maison-des-esclaves,2782.html ;
    # musée historique, routard.com (fort d'Estrées).
    "visiter-goree": {
        "title": "Visiter Gorée : chaloupe, billet en ligne, que voir | Teranga AI",
        "description": "Visiter Gorée depuis Dakar : chaloupe de 20 minutes, billet en ligne, prix à prévoir, "
                       "Maison des Esclaves, Castel et conseils pour une demi-journée.",
        "h1": "Visiter l'île de Gorée",
        "intro": "À environ 20 minutes de chaloupe de Dakar, Gorée est une petite île sans voitures, inscrite au "
                 "patrimoine mondial de l'UNESCO en 1978 et lieu de mémoire de la traite atlantique. Comment y aller, "
                 "ce qu'il faut prévoir et ce qu'il faut voir.",
        "sections": [
            ("Acheter son billet en ligne", "Depuis le 29 octobre 2026, le Port autonome de Dakar vend les billets de "
             "la chaloupe en ligne sur dakargoree.sn : on choisit le trajet (Dakar-Gorée ou Gorée-Dakar), la date et un "
             "départ disponible, on paie par carte bancaire, Wave ou Orange Money, puis on embarque avec le QR code reçu. "
             "Pratique le week-end et pendant les vacances, quand l'affluence est forte."),
            ("Prix à prévoir", "La plateforme officielle affiche 1 500 FCFA par adulte ; le tarif dépend du statut "
             "(Sénégalais, résident, non-résident), vérifiez le vôtre au moment de réserver. Ajoutez la taxe communale "
             "de Gorée (500 FCFA par personne, à régler avant d'embarquer) et la visite guidée de la Maison des Esclaves "
             "(1 000 FCFA). Montants relevés en novembre 2026, à vérifier sur place."),
            ("Que voir", "La Maison des Esclaves et sa « porte du voyage sans retour » ; le Castel, point haut de l'île, "
             "avec la vue sur Dakar ; le musée historique de l'IFAN dans le fort d'Estrées ; les ruelles sans voitures et "
             "les ateliers d'artistes. Une demi-journée suffit pour l'essentiel, une journée laisse le temps de la plage."),
            ("Conseils", "Évitez le lundi : la Maison des Esclaves et le musée historique sont fermés. Si un guide vous "
             "propose ses services à l'arrivée, fixez le prix avant la visite. La Maison des Esclaves est un lieu de "
             "mémoire : tenue correcte et silence. Ruelles pavées et escaliers : l'île est difficile en fauteuil roulant."),
        ],
        "faq": [
            ("Peut-on acheter le billet de la chaloupe en ligne ?", "Oui, depuis le 29 octobre 2026, sur dakargoree.sn : "
             "choix du départ, paiement par carte, Wave ou Orange Money, embarquement avec un QR code."),
            ("Combien coûte la traversée ?", "La plateforme officielle affiche 1 500 FCFA par adulte ; le tarif dépend "
             "du statut. Comptez aussi 500 FCFA de taxe communale. À vérifier au moment de réserver."),
            ("Une demi-journée suffit-elle ?", "Oui pour la Maison des Esclaves, le Castel et le musée. Une journée laisse "
             "le temps de la plage et des ateliers."),
            ("Quel jour éviter ?", "Le lundi : la Maison des Esclaves et le musée historique sont fermés."),
        ],
        "related": [("meteo-dakar", "Météo"), ("restaurants-dakar", "Manger à Dakar"), ("senegal", "Guide")],
    },
    "restaurants-dakar": {
        "title": "Où manger à Dakar : Plateau, Médina, Almadies, Ngor | Teranga AI",
        "description": "Où manger à Dakar par quartier : Plateau, Médina, Almadies, Ngor, Ouakam. Ceebu jen, yassa, marchés.",
        "h1": "Où manger à Dakar",
        "intro": "On mange à Dakar par quartier, pas par meilleur resto unique. Demandez un quartier. Teranga oriente sans inventer une enseigne fermée.",
        "sections": [
            ("Quartiers", "Plateau : centre. Médina : cuisine du quotidien. Almadies et Ngor : mer. Ouakam : mix résidentiel."),
            ("Plats", "Ceebu jen, yassa, mafé, dibi. Précisez Casamance ou Saint-Louis pour une spécialité régionale."),
            ("Marchés", "Demandez près de... plutôt qu'un classement."),
        ],
        "faq": [
            ("Y a-t-il des notes Google ?", "Non. L'assistant situe le quartier et le type de plat."),
            ("Hors Dakar ?", "Saint-Louis, Saly, Ziguinchor, Cap Skirring."),
        ],
        "related": [("specialites-senegal", "Spécialités"), ("visiter-goree", "Gorée"), ("meteo-dakar", "Météo")],
    },
    # Contenu tiré des fiches « dishes » de data/senegal_knowledge.json (déjà sourcées) ; aucune donnée nouvelle.
    "specialites-senegal": {
        "title": "Spécialités du Sénégal : ceebu jën, yassa, mafé | Teranga AI",
        "description": "Cuisine sénégalaise : ceebu jën, yassa, mafé, caldou, mbaxal, desserts au mil et boissons "
                       "(bissap, bouye, café Touba). Ce qu'on mange, quand et où.",
        "h1": "Spécialités du Sénégal",
        "intro": "Riz, poisson, mil et arachide : la cuisine sénégalaise change selon la côte, le Saloum et la Casamance. "
                 "Les plats, desserts et boissons à connaître, et où les goûter.",
        "sections": [
            ("Le plat national", "Le ceebu jën (thiéboudienne) : riz cuit dans un bouillon de poisson et de tomate, poisson "
             "farci au « roof » et légumes. Le riz croustillant du fond de la marmite s'appelle le xoon. Inscrit au "
             "patrimoine culturel immatériel de l'UNESCO en 2021, associé à Saint-Louis, il se mange souvent à midi dans "
             "un grand plat partagé."),
            ("Plats par région", "Saint-Louis : ceebu jën. Saloum (Kaolack, Fatick) : mbaxal, riz à l'arachide et au niébé. "
             "Casamance : caldou, poisson au citron, et yassa. Partout : mafé à la pâte d'arachide, soupou kandja au gombo, "
             "ceebu yapp à la viande."),
            ("Dans la rue et le soir", "Le dibi, mouton grillé au feu de bois, s'achète le soir dans les dibiteries. En "
             "en-cas : fataya et pastels (chaussons frits) et accara, beignets de niébé servis avec une sauce pimentée."),
            ("Desserts et fêtes", "Thiakry (mil et lait caillé sucré) et lakh se mangent frais. Le thiéré, couscous de mil, "
             "est le plat de la nuit de Tamxarit ; le ngalakh, au mil, à l'arachide et au pain de singe, est préparé par "
             "les familles chrétiennes pour le Vendredi saint."),
            ("Boissons", "L'attaya, thé vert à la menthe servi en trois tournées ; le café Touba au poivre de Guinée ; le "
             "bissap (hibiscus), le bouye (pain de singe) et le jus de gingembre, très frais."),
        ],
        "faq": [
            ("Quel est le plat national du Sénégal ?", "Le ceebu jën (thiéboudienne), riz au poisson inscrit au patrimoine "
             "culturel immatériel de l'UNESCO en 2021."),
            ("Que boire au Sénégal ?", "L'attaya (thé à la menthe), le café Touba, le bissap, le bouye et le jus de gingembre."),
            ("Quel plat goûter en Casamance ?", "Le caldou, poisson au citron et aux oignons, et le yassa."),
            ("Où manger sénégalais à Dakar ?", "Par quartier : la Médina pour la cuisine du quotidien, le Plateau, les "
             "Almadies ou Ngor au bord de la mer. Le guide « Où manger à Dakar » détaille chaque quartier."),
        ],
        "related": [("restaurants-dakar", "Où manger"), ("regions-senegal", "Régions"), ("senegal", "Guide")],
    },
    "france-senegal": {
        "title": "Sénégal et France : voyage, diaspora, démarches | Teranga AI",
        "description": "Teranga AI accompagne les personnes au Sénégal et en France : voyage, Dakar, AIBD, démarches, culture, langues et vie de la diaspora.",
        "h1": "Sénégal ↔ France",
        "intro": "Un assistant pensé pour les personnes qui vivent au Sénégal, voyagent entre le Sénégal et la France, ou gardent un lien avec le pays.",
        "sections": [
            ("Pour le Sénégal", "Dakar, AIBD, transport, météo, régions, gastronomie, culture et informations pratiques."),
            ("Pour la France", "Questions de voyage, préparation du séjour, repères culturels, langues et informations utiles pour la diaspora sénégalaise."),
            ("Langues", "Français, anglais et wolof, selon la demande."),
        ],
        "faq": [
            ("Teranga AI fonctionne-t-il depuis la France ?", "Oui. Le service est accessible sur le web depuis la France comme depuis le Sénégal."),
            ("Peut-on préparer un voyage au Sénégal ?", "Oui. Demandez les formalités, le transport, les lieux, la météo ou les repères utiles ; les informations changeantes sont à vérifier."),
        ],
        "related": [("senegal", "Guide du Sénégal"), ("regions-senegal", "14 régions"), ("meteo-dakar", "Météo Dakar")],
    },
    "diaspora-senegalaise": {
        "title": "Diaspora sénégalaise : France ↔ Sénégal | Teranga AI",
        "description": "Assistant pour la diaspora sénégalaise en France et ailleurs : démarches, voyage, régions, culture, langues et vie pratique au Sénégal.",
        "h1": "Diaspora sénégalaise",
        "intro": "Teranga AI aide à garder un lien pratique avec le Sénégal : préparer un voyage, comprendre une démarche, retrouver une région ou découvrir une spécialité.",
        "sections": [
            ("Depuis la France", "Préparez un séjour au Sénégal, recherchez des repères sur Dakar et les régions, ou posez une question sur la culture et les langues."),
            ("Au Sénégal", "Transport, météo, gastronomie, lieux, cartes et informations pratiques selon le contexte."),
            ("Une réponse adaptée", "Précisez votre ville, votre région ou votre situation pour obtenir une réponse plus pertinente."),
        ],
        "faq": [
            ("L'assistant est-il réservé aux voyageurs ?", "Non. Il s'adresse aussi aux résidents, à la diaspora et aux commerçants."),
            ("Peut-on parler wolof ?", "Oui, Teranga AI propose le wolof en plus du français et de l'anglais. Le pulaar est en cours d'amélioration et n'est pas encore proposé dans l'interface."),
        ],
        "related": [("demarches-senegal", "Démarches"), ("senegal", "Guide du Sénégal"), ("france-senegal", "France ↔ Sénégal")],
    },
    "a-propos": {
        "title": "À propos de Teranga AI : assistant numérique du Sénégal",
        "description": "Découvrez Teranga AI, assistant numérique consacré au Sénégal : informations pratiques, voyage, culture, langues et vie quotidienne.",
        "h1": "À propos de Teranga AI",
        "intro": "Teranga AI est un assistant numérique pensé autour du Sénégal et accessible depuis le Sénégal, la France et la diaspora.",
        "sections": [
            ("Un assistant pour le Sénégal", "Teranga AI aide à trouver des repères sur Dakar, les régions, les transports, la météo, la culture, la gastronomie et les langues."),
            ("Pour plusieurs publics", "Voyageurs, résidents, diaspora et commerçants peuvent poser leurs questions en français, anglais ou wolof."),
            ("Partenariats et soutien", "Teranga AI peut travailler avec des entreprises, médias, acteurs du tourisme, écoles et écosystèmes tech. Un soutien peut prendre la forme d’un pilote, d’un partenariat, d’une mise en relation ou d’un financement du développement."),
            ("Informations à vérifier", "Pour les horaires, tarifs, formalités et autres informations susceptibles de changer, Teranga AI peut rechercher des sources récentes et invite à vérifier les informations officielles.")
        ],
        "faq": [
            ("Teranga AI est-il accessible depuis le Sénégal ?", "Oui, le service est accessible sur le web depuis le Sénégal."),
            ("Quelles langues sont disponibles ?", "Français, anglais et wolof. Le pulaar est en cours d'amélioration.")
        ],
        "related": [("senegal", "Guide du Sénégal"), ("france-senegal", "France ↔ Sénégal"), ("diaspora-senegalaise", "Diaspora sénégalaise")]
    },
    "presse": {
        "title": "Presse et médias : Teranga AI au Sénégal",
        "description": "Informations presse sur Teranga AI : présentation, usages, langues et ressources pour les médias sénégalais.",
        "h1": "Presse et médias",
        "intro": "Cette page rassemble les informations essentielles pour présenter Teranga AI dans un article, une émission ou une publication numérique.",
        "sections": [
            ("Pour les partenaires", "Les médias, entreprises et organisations peuvent demander une présentation du projet, proposer un pilote ou contribuer à sa visibilité. Le kit média présente les usages et ressources disponibles."),
            ("Présentation courte", "Teranga AI est un assistant numérique consacré au Sénégal. Il répond aux questions pratiques sur les villes, régions, voyage, transport, culture, gastronomie, météo et langues."),
            ("Présentation longue", "Pensé pour les personnes au Sénégal et pour la diaspora, Teranga AI permet de poser une question en français, anglais ou wolof. Pour les informations changeantes, l'assistant peut rechercher des sources récentes."),
            ("Contact presse", "Pour une demande média, une interview ou une démonstration, écrivez-nous depuis le <a href=\"/offres-partenaires#demande\">formulaire de contact</a> : nous répondons par téléphone, WhatsApp ou e-mail. Ne reprenez pas une information sensible sans la vérifier."),
        ],
        "faq": [
            ("Teranga AI est-il un média ?", "Non. Teranga AI est un service d'assistance numérique ; les informations journalistiques doivent être attribuées à leurs sources."),
            ("Peut-on utiliser Teranga AI pour préparer un reportage ?", "Oui, comme outil de recherche et de préparation, avec vérification des informations auprès des sources originales."),
        ],
        "related": [("offres-partenaires", "Devenir partenaire"), ("a-propos", "À propos"), ("senegal", "Guide du Sénégal"), ("france-senegal", "France ↔ Sénégal")],
    },
    "media-kit": {
        "title": "Kit média Teranga AI : logo, présentation et ressources",
        "description": "Kit média Teranga AI pour journalistes, créateurs et partenaires : présentation, identité et ressources de communication.",
        "h1": "Kit média Teranga AI",
        "intro": "Une fiche simple pour présenter Teranga AI de manière cohérente sur un site, un média, une newsletter ou les réseaux sociaux.",
        "sections": [
            ("Partenariat", "Le kit peut servir de base à une présentation auprès d’un média, d’un partenaire, d’un incubateur ou d’un financeur intéressé par l’IA et les usages numériques au Sénégal."),
            ("Nom", "Teranga AI"),
            ("Description courte", "Assistant numérique du Sénégal, accessible depuis le Sénégal et la diaspora, en français, anglais et wolof."),
            ("Usages", "Voyage, Dakar, AIBD, transport, météo, régions, culture, gastronomie, langues et informations pratiques."),
            ("Lien officiel", '<a href="%s/">%s/</a>' % (SITE_URL, SITE_URL)),
            ("Logo et visuels", "<a href=\"/icon.svg\" download>Logo (SVG)</a> · <a href=\"/icon-512.png\" download>Logo (PNG 512 px)</a> · <a href=\"/og.png\" download>Visuel de partage (PNG 1200 × 630)</a>. Ne pas déformer ni recolorer le logo."),
        ],
        "faq": [
            ("Peut-on reprendre la description courte ?", "Oui, en conservant le nom Teranga AI et en renvoyant vers le site officiel."),
            ("Les réponses de Teranga AI remplacent-elles les sources officielles ?", "Non. Les informations administratives, juridiques, tarifaires ou très récentes doivent être vérifiées auprès des sources compétentes."),
        ],
        "related": [("offres-partenaires", "Devenir partenaire"), ("a-propos", "À propos"), ("presse", "Presse"), ("senegal", "Guide du Sénégal")],
    },
    "regions-senegal": {
        "title": "14 régions du Sénégal : villes et carte | Teranga AI",
        "description": "Les 14 régions du Sénégal : Dakar, Thiès, Saint-Louis, Ziguinchor, Tambacounda. Villes et Casamance.",
        "h1": "Les 14 régions du Sénégal",
        "intro": "Teranga situe une région, une ville et un trajet, avec photo ou carte si le lieu est connu.",
        "sections": [
            ("Liste", "Dakar, Thiès, Diourbel, Fatick, Kaolack, Kaffrine, Tambacounda, Kédougou, Kolda, Sédhiou, Ziguinchor, Saint-Louis, Louga, Matam."),
            ("Zones", "Ouest : Dakar-Thiès. Nord : Saint-Louis, Louga, Matam. Sud / Casamance : Ziguinchor, Sédhiou, Kolda."),
            ("À demander", "Présente la Casamance. Où est Saint-Louis. Comment aller à Ziguinchor."),
        ],
        "faq": [
            ("Combien de régions ?", "14 régions administratives."),
            ("La Casamance est-elle une région ?", "C'est le Sud, sur Ziguinchor, Sédhiou et Kolda."),
        ],
        "related": [("senegal", "Guide"), ("specialites-senegal", "Cuisine"), ("visiter-goree", "Gorée")],
    },

    "dakar": {
        "title": "Dakar : quartiers, transport, que voir | Teranga AI",
        "description": "Guide de Dakar : AIBD, quartiers, transport, météo, Gorée, restaurants et repères pratiques pour habitants et voyageurs.",
        "h1": "Dakar",
        "intro": "Teranga AI vous aide à préparer ou comprendre Dakar : arrivée à AIBD, déplacements, quartiers, météo, gastronomie et sorties.",
        "sections": [
            ("Arriver à Dakar", "Demandez un itinéraire depuis AIBD, un repère sur les transports ou les informations utiles pour votre arrivée. Les horaires et tarifs doivent être vérifiés le jour du trajet."),
            ("Quartiers et sorties", "Plateau, Médina, Almadies, Ngor, Ouakam et d'autres quartiers peuvent être abordés selon votre besoin : manger, dormir, se déplacer ou découvrir la ville."),
            ("Dakar et Gorée", "Pour une visite de Gorée, demandez les repères sur le ferry, la météo et les points d'intérêt. Les horaires de traversée sont à vérifier avant le départ."),
            ("Météo et vie pratique", "Demandez la météo du jour, une tenue adaptée, un trajet ou une information pratique. Pour les données qui changent, Teranga AI recherche des informations récentes lorsque nécessaire.")
        ],
        "faq": [
            ("Comment aller de AIBD à Dakar ?", "Demandez votre destination ou votre quartier et Teranga AI peut rechercher les options de transport récentes."),
            ("Quels quartiers de Dakar peut-on explorer ?", "Plateau, Médina, Almadies, Ngor, Ouakam et d'autres quartiers peuvent être décrits selon votre activité."),
            ("Peut-on préparer une journée à Dakar ?", "Oui. Indiquez votre point de départ, le temps disponible et vos centres d'intérêt.")
        ],
        # visiter-dakar et assistant-ia-dakar n'étaient liées par aucune page : elles ne sont
        # plus atteignables que par le plan du site tant qu'elles ne figurent pas ici.
        "related": [("meteo-dakar", "Météo Dakar"), ("visiter-goree", "Visiter Gorée"), ("restaurants-dakar", "Restaurants Dakar"), ("visiter-dakar", "Visiter Dakar"), ("assistant-ia-dakar", "Assistant IA Dakar"), ("senegal", "Guide du Sénégal"), ("joj-dakar-2026", "JOJ Dakar 2026")]
    },
    "pour-les-entreprises": {
        "title": "Teranga AI pour les entreprises au Sénégal et en France",
        "description": "Teranga AI pour hôtels, restaurants, commerces, agences, tourisme et entreprises : assistant Sénégal, visibilité digitale et parcours clients.",
        "h1": "Teranga AI pour les entreprises",
        "intro": "Un assistant numérique consacré au Sénégal, pensé pour créer un point d’entrée simple entre vos clients et les informations utiles.",
        "sections": [
            ("Hôtels, restaurants et tourisme", "Aidez vos clients à trouver des repères sur Dakar, les transports, la météo, les quartiers, les spécialités et les lieux à visiter."),
            ("Commerçants et services", "Utilisez Teranga AI comme point de découverte pour les questions fréquentes : horaires à vérifier, itinéraires, langues, produits, services et informations pratiques."),
            ("Entreprises et partenaires", "Nous pouvons étudier un pilote, une intégration, une campagne de visibilité ou un partenariat éditorial avec des acteurs au Sénégal et en France."),
            ("Un bouton Teranga AI sur votre site", "Ajoutez une ligne à votre site : <code class=\"snippet\">&lt;script src=\"https://teranga-ai.fr/widget.js\" data-partner=\"votre-nom\" data-lang=\"fr\" defer&gt;&lt;/script&gt;</code>Un bouton « Une question sur le Sénégal ? » ouvre Teranga AI pour vos visiteurs, sans lire ni transmettre aucune donnée de votre site. Options : data-lang (fr, en, wo), data-position (right, left), data-question (question pré-remplie)."),
            ("Une présence qui se partage", "Le site, les pages thématiques, les réseaux sociaux, les médias et les annuaires peuvent relayer Teranga AI. L’objectif est de construire une présence cohérente, sans spam ni fausses affiliations.")
        ],
        "faq": [
            ("Peut-on travailler avec Teranga AI ?", "Oui. Les entreprises, médias, acteurs du tourisme et organisations peuvent proposer un pilote ou un partenariat."),
            ("Le service vise-t-il uniquement Dakar ?", "Non. Le contenu et les pages couvrent le Sénégal, avec un axe particulier sur Dakar et les besoins de la diaspora."),
            ("Peut-on proposer Teranga AI à des clients ?", "Oui, comme outil d’information et d’orientation, en gardant une vérification des informations sensibles ou changeantes.")
        ],
        "related": [("offres-partenaires", "Devenir partenaire"), ("partenaires", "Partenaires"), ("presse", "Presse"), ("media-kit", "Kit média"), ("france-senegal", "France ↔ Sénégal")]
    },
    "partenaires": {
        "title": "Partenaires Teranga AI : Sénégal, France et diaspora",
        "description": "Partenariats Teranga AI avec médias, tourisme, entreprises, associations, écoles et acteurs tech au Sénégal et en France.",
        "h1": "Partenaires",
        "intro": "Teranga AI cherche des partenaires qui veulent améliorer l’accès aux informations pratiques sur le Sénégal et développer des usages numériques utiles.",
        "sections": [
            ("Médias et créateurs", "Articles, interviews, newsletters, émissions, vidéos et contenus pédagogiques peuvent présenter le service avec un lien vers le site officiel."),
            ("Tourisme et hôtellerie", "Hôtels, agences, guides, restaurants et acteurs du tourisme peuvent explorer des parcours d’information pour leurs visiteurs."),
            ("Entreprises et écosystèmes tech", "Incubateurs, écoles, entreprises numériques et réseaux professionnels peuvent proposer des démonstrations, pilotes ou collaborations."),
            ("Sénégal ↔ France", "Les acteurs de la diaspora et les réseaux franco-sénégalais peuvent contribuer à faire connaître un assistant accessible depuis les deux pays.")
        ],
        "faq": [
            ("Comment proposer un partenariat ?", "Remplissez le <a href=\"/offres-partenaires#demande\">formulaire de demande</a> en une minute : votre organisation, votre ville, votre idée et un moyen de vous recontacter."),
            ("Teranga AI accepte-t-il les mises en avant payantes ?", "Les modalités commerciales doivent être définies au cas par cas et présentées clairement aux utilisateurs."),
            ("Peut-on utiliser le logo et le kit média ?", "Oui pour présenter Teranga AI, en conservant une description exacte et un lien vers le site officiel.")
        ],
        "related": [("offres-partenaires", "Devenir partenaire"), ("pour-les-entreprises", "Pour les entreprises"), ("presse", "Presse"), ("media-kit", "Kit média"), ("a-propos", "À propos")]
    },
    "assistant-senegal": {
        "title": "Assistant Sénégal : voyage, Dakar, infos pratiques | Teranga AI",
        "description": "Assistant Sénégal en ligne : questions sur Dakar, voyage, transport, météo, culture, cuisine, régions et vie pratique, en français, anglais et wolof.",
        "h1": "Assistant Sénégal",
        "intro": "Teranga AI est un assistant numérique consacré au Sénégal. Posez une question sur Dakar, un trajet, une région, la météo, la culture ou la vie pratique.",
        "sections": [
            ("Voyage et déplacements", "Préparez un séjour au Sénégal, demandez des repères sur AIBD, Dakar, Gorée, les transports, les quartiers et les régions."),
            ("Vie pratique", "Posez une question sur la météo, les spécialités, les langues, les services ou une situation du quotidien. Pour les informations changeantes, les sources récentes doivent être vérifiées."),
            ("Pour le Sénégal et la diaspora", "Le service est accessible depuis le Sénégal, la France et ailleurs. Vous pouvez préciser votre ville, votre région ou votre contexte pour obtenir une réponse plus ciblée."),
        ],
        "faq": [
            ("Quelles langues peut-on utiliser ?", "Teranga AI propose le français, l'anglais et le wolof."),
            ("Peut-on préparer un voyage au Sénégal ?", "Oui. Demandez des informations sur les lieux, transports, météo, culture et repères pratiques, puis vérifiez les informations susceptibles de changer."),
        ],
        "related": [("senegal", "Guide du Sénégal"), ("france-senegal", "Sénégal ↔ France"), ("meteo-dakar", "Météo Dakar"), ("regions-senegal", "14 régions")],
    },

    "ia-senegal": {
        "title": "IA au Sénégal : intelligence artificielle et usages | Teranga AI",
        "description": "Découvrez comment utiliser l'intelligence artificielle au Sénégal pour apprendre, travailler, créer, traduire et gagner du temps avec Teranga AI.",
        "h1": "IA au Sénégal",
        "intro": "Teranga AI rend l'IA plus simple à découvrir et à utiliser pour les personnes au Sénégal, en France et dans la diaspora.",
        "sections": [
            ("Pour apprendre et travailler", "Rédaction, résumé, traduction, recherche d'idées, analyse de documents, programmation et préparation de projets."),
            ("Pour les usages locaux", "Questions sur Dakar, les régions, les transports, le voyage, la culture, la gastronomie et la vie pratique."),
            ("Plusieurs modèles", "Teranga AI réunit plusieurs modèles d'IA dans une même expérience. Les capacités et informations disponibles peuvent évoluer.")
        ],
        "faq": [
            ("Comment utiliser l'IA au Sénégal ?", "Vous pouvez utiliser Teranga AI en ligne pour poser des questions, rédiger, traduire, analyser et préparer des projets."),
            ("L'IA peut-elle aider pour des questions sur le Sénégal ?", "Oui. Teranga AI est conçu autour de nombreux usages liés au Sénégal ; les informations sensibles ou changeantes doivent être vérifiées.")
        ],
        "related": [("assistant-senegal", "Assistant Sénégal"), ("dakar", "Dakar"), ("france-senegal", "Sénégal ↔ France")]
    },
    "assistant-ia-dakar": {
        "title": "Assistant IA Dakar : transport, sorties, vie pratique",
        "description": "Assistant IA pour Dakar : transport, AIBD, Gorée, météo, sorties, quartiers, restaurants et questions pratiques.",
        "h1": "Assistant IA Dakar",
        "intro": "Posez une question sur Dakar et obtenez une réponse adaptée à votre situation, votre quartier, votre budget ou votre programme.",
        "sections": [
            ("Transport et arrivée", "Demandez comment organiser un trajet depuis AIBD, entre quartiers ou vers Gorée. Les horaires et tarifs se vérifient le jour du déplacement."),
            ("Sorties et tourisme", "Préparez une journée, un week-end ou une visite selon vos centres d'intérêt : culture, plage, gastronomie, histoire ou famille."),
            ("Vie quotidienne", "Demandez une explication, une traduction, une idée de programme ou une aide à la rédaction en lien avec votre quotidien à Dakar.")
        ],
        "faq": [
            ("Que peut-on demander à l'assistant IA de Dakar ?", "Transport, météo, tourisme, sorties, gastronomie, traduction, rédaction et informations pratiques."),
            ("Peut-il préparer une journée à Dakar ?", "Oui. Indiquez votre point de départ, le temps disponible, votre budget et vos centres d'intérêt.")
        ],
        "related": [("dakar", "Dakar"), ("meteo-dakar", "Météo Dakar"), ("restaurants-dakar", "Restaurants Dakar"), ("visiter-goree", "Visiter Gorée")]
    },
    "transport-dakar": {
        "title": "Transport à Dakar : taxis, bus, TER, BRT | Teranga AI",
        "description": "Guide pratique du transport à Dakar : trajets, taxis, bus et déplacements depuis AIBD. Vérifiez les horaires et tarifs actuels.",
        "h1": "Transport à Dakar",
        "intro": "Préparez vos déplacements à Dakar avec Teranga AI. Donnez votre point de départ, votre destination et l'heure souhaitée.",
        "sections": [
            ("Dans Dakar", "Selon le trajet, plusieurs solutions peuvent être pertinentes : taxi, transport collectif ou véhicule avec chauffeur. Les disponibilités et tarifs doivent être vérifiés."),
            ("Depuis AIBD", "L'aéroport Blaise Diagne se trouve à Diass, à l'extérieur de Dakar. Indiquez votre quartier ou destination pour préparer le trajet."),
            ("Vers Gorée", "Pour Gorée, le trajet implique le ferry depuis Dakar. Vérifiez les horaires et conditions de traversée avant de partir.")
        ],
        "faq": [
            ("Comment préparer un trajet à Dakar ?", "Indiquez votre départ, votre destination, l'heure et vos contraintes de budget ou de confort."),
            ("Les prix sont-ils fixes ?", "Non. Les prix et disponibilités peuvent changer ; vérifiez les informations actuelles avant le déplacement.")
        ],
        "related": [("aibd-dakar", "AIBD → Dakar"), ("dakar", "Dakar"), ("meteo-dakar", "Météo Dakar"), ("visiter-goree", "Gorée")]
    },
    "aibd-dakar": {
        "title": "AIBD vers Dakar : comment rejoindre la capitale | Teranga AI",
        "description": "Comment aller de l'aéroport AIBD à Dakar : préparez votre trajet selon votre quartier, votre heure d'arrivée et vos contraintes.",
        "h1": "AIBD → Dakar",
        "intro": "L'aéroport international Blaise Diagne (AIBD) est situé à Diass. Teranga AI peut vous aider à préparer la suite de votre trajet vers Dakar.",
        "sections": [
            ("Avant le départ", "Préparez votre destination exacte à Dakar, votre heure d'arrivée et le nombre de voyageurs. Cela permet de comparer les options pertinentes."),
            ("Arrivée à l'aéroport", "Les services et horaires peuvent évoluer. Vérifiez les informations auprès des opérateurs et sources officielles avant votre trajet."),
            ("Besoin d'un itinéraire", "Demandez à Teranga AI une proposition adaptée à votre quartier, votre budget et votre heure d'arrivée.")
        ],
        "faq": [
            ("AIBD est-il à Dakar ?", "Non. L'aéroport Blaise Diagne est situé à Diass, dans la région de Thiès, à l'extérieur de Dakar."),
            ("Peut-on préparer son trajet avec Teranga AI ?", "Oui. Indiquez votre heure d'arrivée et votre destination finale pour obtenir des repères à vérifier avant le départ.")
        ],
        "related": [("transport-dakar", "Transport Dakar"), ("dakar", "Dakar"), ("meteo-dakar", "Météo Dakar")]
    },
    # JOJ Dakar 2026 : dates et sites du site officiel olympics.com (rubrique Dakar 2026), relevés le 31 octobre 2026.
    # Aucun logo, anneau ni mascotte (marques du CIO) ; aucun prix ni horaire : le programme est sur le site officiel.
    "joj-dakar-2026": {
        "title": "JOJ Dakar 2026 : dates, sites et guide pratique | Teranga AI",
        "description": "JOJ Dakar 2026, du 31 octobre au 13 novembre : les sites de Dakar, Diamniadio et Saly, comment s'y rendre et où trouver le programme officiel.",
        "h1": "JOJ Dakar 2026 : le guide pratique",
        "intro": "Les Jeux Olympiques de la Jeunesse (JOJ) Dakar 2026 ont lieu du 31 octobre au 13 novembre 2026. Ce sont les premiers Jeux Olympiques de la Jeunesse organisés en Afrique, sur trois sites : Dakar, Diamniadio et Saly.",
        "sections": [
            ("Dakar", "La Corniche Ouest accueille les festivités et les animations pour les jeunes. La natation se dispute à la piscine olympique de la Tour de l'Œuf, l'athlétisme au stade Iba Mar Diop."),
            ("Diamniadio", "Diamniadio accueille le village olympique et la cérémonie d'ouverture, au stade Abdoulaye Wade. Les sports en salle (judo, escrime, gymnastique, tennis de table…) ont lieu au Dakar Arena et au centre des expositions. Depuis Dakar, le TER va jusqu'à Diamniadio."),
            ("Saly", "Sur la Petite Côte, la plage de Saly accueille les sports de plage et les sports nautiques, comme le beach-volley, la voile et le triathlon."),
            ("Programme et billets", "Le programme du jour, les billets et les conditions d'accès sont sur le <a href=\"%s\" target=\"_blank\" rel=\"noopener noreferrer\">site officiel des JOJ Dakar 2026</a>. Teranga AI ne vend pas de billets." % "https://www.olympics.com/en/dakar-2026"),
            ("Vos trajets avec Teranga AI", "Demandez à Teranga AI comment rejoindre un site depuis votre quartier ou l'aéroport AIBD, et que visiter entre deux épreuves. Prévoyez de la marge pour vos trajets."),
        ],
        "faq": [
            ("Quand ont lieu les JOJ Dakar 2026 ?", "Du 31 octobre au 13 novembre 2026, à Dakar, Diamniadio et Saly."),
            ("Teranga AI est-il le site officiel des JOJ ?", "Non. Teranga AI n'est pas un site officiel des JOJ : il n'est lié ni au Comité international olympique ni au comité d'organisation. Le programme et les billets sont sur le site officiel."),
        ],
        "related": [("transport-dakar", "Transport Dakar"), ("aibd-dakar", "AIBD → Dakar"), ("visiter-dakar", "Visiter Dakar"), ("calendrier-fetes-senegal", "Calendrier des fêtes")]
    },
    "visiter-dakar": {
        "title": "Visiter Dakar : que voir et que faire | Teranga AI",
        "description": "Visiter Dakar : quartiers, culture, plages, gastronomie, Gorée et idées de sorties pour organiser votre séjour.",
        "h1": "Visiter Dakar",
        "intro": "Dakar se découvre par ses quartiers, son littoral, sa culture, sa gastronomie et ses lieux historiques.",
        "sections": [
            ("Culture et histoire", "Explorez les lieux culturels et historiques de Dakar et préparez une excursion à Gorée selon votre temps disponible."),
            ("Quartiers et littoral", "Plateau, Médina, Ngor, Almadies et Ouakam offrent des ambiances différentes. Choisissez selon votre activité et votre budget."),
            ("Une journée sur mesure", "Demandez à Teranga AI de construire un programme selon votre heure de départ, votre budget, votre moyen de transport et vos centres d'intérêt.")
        ],
        "faq": [
            ("Que faire à Dakar en une journée ?", "Indiquez vos centres d'intérêt et votre budget ; Teranga AI peut proposer un programme à vérifier selon les horaires du jour."),
            ("Peut-on visiter Gorée depuis Dakar ?", "Oui. Gorée se visite depuis Dakar en ferry ; vérifiez les horaires de traversée avant votre départ.")
        ],
        "related": [("dakar", "Dakar"), ("visiter-goree", "Visiter Gorée"), ("restaurants-dakar", "Restaurants Dakar"), ("transport-dakar", "Transport Dakar")]
    },

    "voyage-senegal": {
        "title": "Voyage au Sénégal : guide, itinéraires et conseils | Teranga AI",
        "description": "Préparez un voyage au Sénégal : Dakar, Gorée, Petite Côte, Casamance, transport, budget, météo et itinéraires.",
        "h1": "Voyage au Sénégal",
        "intro": "Préparez votre séjour selon vos dates, votre budget, votre point d'arrivée et vos envies.",
        "sections": [
            ("Avant de partir", "Préparez votre arrivée, vos déplacements, votre hébergement, votre budget et les lieux à découvrir."),
            ("Où aller", "Dakar et Gorée, la Petite Côte, Saint-Louis, le Sine-Saloum, le Sénégal oriental et la Casamance offrent des expériences différentes."),
            ("Construire son itinéraire", "Indiquez la durée, les villes souhaitées, votre budget et votre moyen de transport pour obtenir un programme adapté.")
        ],
        "faq": [
            ("Peut-on préparer un voyage complet ?", "Oui. Teranga AI peut structurer un itinéraire et distinguer les informations indicatives des données à vérifier."),
            ("Les prix et horaires sont-ils garantis ?", "Non. Les tarifs, horaires, disponibilités et conditions doivent être vérifiés avec des sources récentes.")
        ],
        "related": [("itineraires-senegal", "Itinéraires jour par jour"), ("senegal", "Guide du Sénégal"), ("dakar", "Dakar"), ("visiter-goree", "Gorée"), ("regions-senegal", "14 régions")]
    },
    "transport-senegal": {
        "title": "Transport Sénégal : Dakar, AIBD et trajets | Teranga AI",
        "description": "Guide du transport au Sénégal : Dakar, AIBD, taxis, bus et trajets entre les villes.",
        "h1": "Transport au Sénégal",
        "intro": "Préparez vos déplacements en indiquant votre départ, votre destination, votre horaire et vos contraintes.",
        "sections": [
            ("À Dakar", "Taxis, transports collectifs et véhicules avec chauffeur peuvent répondre à des besoins différents. Les prix et disponibilités sont à vérifier."),
            ("Depuis AIBD", "L'aéroport Blaise Diagne est à Diass, dans la région de Thiès. Indiquez votre destination finale pour comparer les options."),
            ("Entre les régions", "Dakar, Thiès, Saint-Louis, Touba, Kaolack, Ziguinchor et les autres villes peuvent être reliées par différentes solutions selon le trajet.")
        ],
        "faq": [
            ("Peut-on demander un trajet précis ?", "Oui. Donnez le départ, la destination, la date, l'heure et votre budget si vous en avez un."),
            ("Les horaires actuels sont-ils disponibles ?", "Pour les informations susceptibles de changer, l'assistant peut rechercher des sources récentes lorsqu'elles sont disponibles.")
        ],
        "related": [("transport-dakar", "Transport Dakar"), ("aibd-dakar", "AIBD → Dakar"), ("dakar", "Dakar"), ("regions-senegal", "Régions")]
    },
    "vie-pratique-senegal": {
        "title": "Vie pratique Sénégal : démarches et services | Teranga AI",
        "description": "Assistant pour la vie pratique au Sénégal : démarches, budget, logement, transport, services et quotidien.",
        "h1": "Vie pratique au Sénégal",
        "intro": "Posez une question sur le quotidien au Sénégal : budget, déplacements, démarches, services, logement ou organisation.",
        "sections": [
            ("Pour les résidents", "Organisez une démarche, comprenez une information, comparez des options ou préparez une liste de tâches."),
            ("Pour les visiteurs et la diaspora", "Préparez votre séjour, vos dépenses, vos déplacements et vos démarches en précisant votre ville et votre situation."),
            ("Informations à vérifier", "Les règles, tarifs, horaires et procédures peuvent changer. Teranga AI distingue les repères généraux des informations qui nécessitent une vérification récente.")
        ],
        "faq": [
            ("Peut-on poser des questions sur toutes les régions ?", "Oui. Les connaissances et pages de Teranga AI couvrent les 14 régions du Sénégal."),
            ("Peut-on demander une traduction ?", "Oui, notamment entre le français, l'anglais et le wolof selon la demande.")
        ],
        "related": [("senegal", "Guide du Sénégal"), ("regions-senegal", "14 régions"), ("france-senegal", "Sénégal ↔ France"), ("diaspora-senegalaise", "Diaspora")]
    },
    "emploi-senegal": {
        "title": "Emploi au Sénégal : travail, CV et candidature | Teranga AI",
        "description": "Aide pour l'emploi au Sénégal : CV, candidature, entretien, recherche d'opportunités et préparation professionnelle.",
        "h1": "Emploi au Sénégal",
        "intro": "Préparez votre recherche d'emploi, améliorez votre CV et organisez vos prochaines étapes.",
        "sections": [
            ("Préparer sa candidature", "Travaillez votre CV, votre lettre de motivation, votre présentation et vos réponses d'entretien."),
            ("Chercher des opportunités", "Définissez votre métier, votre niveau, votre ville et votre secteur pour cibler les recherches pertinentes."),
            ("Pour les jeunes", "Construisez un plan d'action : compétences, candidatures, réseau, formations et projets.")
        ],
        "faq": [
            ("Peut-on améliorer un CV ?", "Oui. Vous pouvez demander une reformulation, une structure plus claire ou une adaptation à une offre."),
            ("Les offres sont-elles vérifiées ?", "Les offres trouvées en ligne doivent être vérifiées sur leur source officielle avant toute candidature.")
        ],
        "related": [("faire-un-cv-senegal", "Faire son CV"), ("ia-senegal", "IA au Sénégal"), ("assistant-senegal", "Assistant Sénégal"), ("formation-senegal", "Formation")]
    },
    "formation-senegal": {
        "title": "Formation Sénégal : études et compétences | Teranga AI",
        "description": "Formation au Sénégal : compétences numériques, études, métiers, reconversion et apprentissage.",
        "h1": "Formation au Sénégal",
        "intro": "Identifiez les compétences à développer et préparez votre parcours d'apprentissage selon votre objectif.",
        "sections": [
            ("Choisir une formation", "Précisez votre niveau, votre domaine, votre ville, votre budget et le temps disponible."),
            ("Compétences numériques", "IA, programmation, analyse de données, outils numériques et communication peuvent être travaillés progressivement."),
            ("Passer à l'action", "Construisez un programme avec des objectifs, des exercices, un projet concret et des étapes de suivi.")
        ],
        "faq": [
            ("Peut-on préparer un parcours personnalisé ?", "Oui. Indiquez votre niveau, votre objectif et le temps disponible."),
            ("Les programmes sont-ils vérifiés ?", "Les informations actuelles doivent être vérifiées auprès de l'établissement ou de la source officielle.")
        ],
        "related": [("ia-senegal", "IA au Sénégal"), ("assistant-senegal", "Assistant Sénégal"), ("emploi-senegal", "Emploi")]
    },
    "demarches-senegal": {
        "title": "Démarches au Sénégal : CNI, passeport, état civil | Teranga AI",
        "description": "Carte d'identité, passeport, acte de naissance, casier judiciaire, Woyofal, CMU, Campusen : les démarches du Sénégal, pour résidents et diaspora.",
        "h1": "Démarches administratives au Sénégal",
        "intro": "Les papiers, l'électricité, la santé et les études : l'essentiel à savoir avant de se déplacer ou d'envoyer un dossier, pour les habitants comme pour la diaspora. Les règles, frais et dates changent : vérifiez toujours auprès de l'administration concernée.",
        "sections": [
            ("Carte d'identité biométrique CEDEAO", "Elle est valable 10 ans (loi n° 2016-09). Le renouvellement des cartes délivrées en 2016 a été annoncé à partir du 25 septembre 2026, dans les centres d'enrôlement au Sénégal et à l'étranger. Pièces annoncées : l'ancienne carte (avec copie) et un extrait de naissance avec sa copie littérale. Le retrait se fait avec le récépissé de dépôt et l'ancienne carte. Pour une première demande, demandez la liste à jour au centre d'enrôlement ou à la Direction de l'automatisation des fichiers (DAF)."),
            ("Passeport", "La demande se fait en personne, car les empreintes sont prises sur place. Au Sénégal, le dépôt se fait auprès des services de police habilités ; à l'étranger, à l'ambassade ou au consulat du Sénégal, où le délai est souvent plus long car le dossier est traité à Dakar. Une carte d'identité biométrique valide est en général demandée. En cas de perte ou de vol, déclarez-le d'abord à la police. Les frais et délais changent : vérifiez-les auprès du commissariat ou du consulat."),
            ("Acte de naissance et état civil", "L'extrait de naissance se demande au centre d'état civil, en général la mairie, du lieu où la naissance a été déclarée. La copie littérale reproduit l'acte tel qu'inscrit au registre : elle permet de vérifier l'orthographe des noms et les dates. La copie intégrale ou l'extrait avec filiation demande les noms des parents. Si la naissance n'a jamais été déclarée ou l'a été trop tard, il faut un jugement d'autorisation d'inscription (jugement supplétif) du tribunal."),
            ("Démarches en ligne", "La plateforme e-Senegal, lancée en mars 2026, regroupe des démarches administratives ; on s'y identifie avec le NIN de la carte biométrique. Le casier judiciaire en ligne n'est disponible que dans certaines juridictions pilotes. « Sama État civil », lancée le 16 février 2026 en phase pilote dans cinq communes (Ouakam, Cambérène, Golf Sud, Diakhao et Mbacké), permet de demander des actes à distance : vérifiez si votre commune est couverte."),
            ("Casier judiciaire", "Le bulletin n° 3 se demande au greffe du tribunal ; les pièces et les frais varient, il faut les demander au greffe. Pour un dossier à l'étranger, demandez aussi depuis quand l'extrait doit dater."),
            ("Électricité prépayée (Woyofal)", "Chaque achat donne un code de 20 chiffres à saisir sur le compteur. Depuis le 15 octobre 2024, un achat peut donner trois codes de 20 chiffres à saisir l'un après l'autre ; les kWh s'affichent après le troisième. On achète dans les boutiques Woyofal ou avec Wave, Orange Money et d'autres services de paiement mobile : cherchez l'option Senelec ou Woyofal dans le menu de l'application. Senelec suspend parfois la vente de crédit la nuit pour maintenance : achetez avant. Une nouvelle grille tarifaire s'applique depuis le 1er janvier 2026 (approuvée par la CRSE)."),
            ("Santé et protection sociale", "La couverture maladie universelle (CMU), lancée en 2013, est coordonnée par l'Agence de la CMU, créée en 2015. Elle s'appuie sur des mutuelles de santé communautaires pour les travailleurs informels et ruraux, et sur des gratuités : soins des enfants de 0 à 5 ans (depuis 2014) et plan Sésame pour les personnes de plus de 60 ans. L'application est inégale selon les structures : demandez à l'établissement ce qui est pris en charge. Pour les ménages les plus pauvres, la bourse de sécurité familiale (BSF) verse un transfert d'argent. Les salariés relèvent de la Caisse de sécurité sociale (prestations familiales, accidents du travail) et de l'IPRES (retraites), avec un employeur qui déclare et cotise."),
            ("Études après le bac", "L'orientation vers les universités publiques et les ISEP passe par la plateforme officielle Campusen (orientation.campusen.sn) : créez un compte personnel, classez vos vœux (l'ordre compte pour l'affectation), puis validez le dossier avant la date limite. Les dates changent chaque année ; en 2026, la plateforme était ouverte du 17 août au 13 septembre. Les démarches se font directement en ligne, sans intermédiaire. Les bourses d'État sont gérées par la Direction des bourses : confirmez les montants auprès d'elle ou du COUD."),
            ("Éviter les arnaques", "Une démarche officielle n'a qu'un guichet : ne payez jamais un intermédiaire pour « accélérer » un dossier, ne donnez pas votre NIN ni vos codes à un inconnu, et méfiez-vous des faux programmes de bourses (la Direction des bourses a lancé une alerte en février 2026). Gardez chaque reçu."),
            ("Sources", "Communiqué de la DAF relayé par <a href=\"https://fr.apanews.net/security/senegal-la-daf-lance-le-renouvellement-des-cartes-didentite/\" target=\"_blank\" rel=\"noopener noreferrer\">APA</a> ; plateforme <a href=\"https://fr.allafrica.com/stories/202602170166.html\" target=\"_blank\" rel=\"noopener noreferrer\">Sama État civil</a> ; <a href=\"https://senego.com/casier-judiciaire-visite-de-detenu-certificat-de-nationalite-les-nouveaux-services-accessibles-en-ligne_1941110.html\" target=\"_blank\" rel=\"noopener noreferrer\">services de e-Senegal</a> ; <a href=\"https://senego.com/senelec-annonce-un-changement-important-concernant-les-compteurs-woyofal_1747009.html\" target=\"_blank\" rel=\"noopener noreferrer\">Senelec et les compteurs Woyofal</a> ; <a href=\"https://www.vie-publique.sn/documents/11325/audit-performance-mutuelles-sante-programme-cmu-senegal\" target=\"_blank\" rel=\"noopener noreferrer\">Cour des comptes sur la CMU</a>. Informations relevées en octobre 2026 : confirmez-les auprès de l'administration avant d'agir.")
        ],
        "faq": [
            ("Peut-on faire ces démarches depuis l'étranger ?", "Oui pour beaucoup : la carte d'identité et le passeport se demandent à l'ambassade ou au consulat du Sénégal, et certains actes d'état civil se demandent à distance. Les délais sont souvent plus longs."),
            ("Combien coûtent ces démarches ?", "Les frais changent et varient selon le lieu : Teranga AI ne donne pas de montant non vérifié. Demandez le tarif officiel au guichet ou sur le site de l'administration."),
            ("Teranga AI peut-il m'aider à préparer mon dossier ?", "Oui : indiquez la démarche, où vous vivez et ce que vous avez déjà, et Teranga AI vous aide à lister les pièces à demander et les questions à poser, en vous renvoyant vers le bon guichet pour confirmer.")
        ],
        "related": [("vie-pratique-senegal", "Vie pratique"), ("arnaques-mobile-money-senegal", "Arnaques mobile money"), ("diaspora-senegalaise", "Diaspora"), ("emploi-senegal", "Emploi"), ("formation-senegal", "Formation")]
    },
    # Arnaques et sécurité du mobile money (23 novembre 2026) : la Search Console montrait que ces sujets n'apparaissaient
    # jamais dans Google, faute de page dédiée. Contenu repris des repères vérifiés « arnaques » et « mobile_money » de
    # services/practical_facts.py (sources en tête de ce fichier) : aucun montant, frais, plafond ni numéro d'opérateur.
    # Recherches réelles de l'annonce « CV Sénégal » (Google Ads, 30 jours, 25 novembre 2026) : « comment faire un cv sans
    # expérience », « exemple cv étudiant », « comment rédiger un cv », « cv pour stage ». Conseils repris du skill
    # cv-senegal : rien d'inventé, aucun chiffre.
    "faire-un-cv-senegal": {
        "title": "Faire un CV au Sénégal : sans expérience, stage | Teranga AI",
        "description": "Comment faire un CV pour un emploi ou un stage au Sénégal, même sans expérience : rubriques, exemples de phrases, erreurs à éviter, et un outil gratuit en PDF.",
        "h1": "Faire un CV pour un emploi ou un stage au Sénégal",
        "intro": "Un bon CV ne ment pas : il met en valeur ce que tu as vraiment fait. Voici comment l'organiser, quoi écrire quand on a peu d'expérience, et les erreurs qui font écarter un CV. Tu peux ensuite le faire gratuitement avec l'outil de Teranga, qui n'invente rien et te donne un PDF.",
        "sections": [
            ("Les rubriques d'un CV", "En haut : ton nom, le poste visé, ta ville, ton téléphone et ton e-mail. Puis un profil de trois ou quatre lignes : le métier que tu vises et deux ou trois forces vraies. Ensuite l'expérience, la formation, les compétences et les langues. Une page suffit le plus souvent ; deux si ton parcours est long."),
            ("Sans expérience professionnelle", "Rien ne s'invente, mais beaucoup compte : stages, apprentissage, bénévolat, associations, petits boulots, aide dans le commerce familial, projets d'études, responsabilités (délégué de classe, trésorier d'association), permis, outils que tu maîtrises (Word, Excel, réseaux sociaux). Décris ce que tu as fait avec un verbe d'action : « Accueilli les clients et tenu la caisse de la boutique familiale le week-end »."),
            ("CV d'étudiant ou pour un stage", "Mets la formation en premier si c'est ton atout principal : diplôme en cours, établissement, années, et les cours ou projets liés au stage visé. Ajoute les langues que tu parles vraiment (français, wolof, anglais…) avec ton niveau réel. Pour un stage, dis clairement la période où tu es disponible."),
            ("Adapter le CV à chaque offre", "Lis l'offre : poste, ville, exigences indispensables et souhaitées. Mets en premier l'expérience et les compétences qui y répondent, en reprenant les mots de l'offre quand ils décrivent un vrai travail que tu as fait. Une offre qui demande de l'argent (frais de dossier, formation payante obligatoire) est probablement une arnaque."),
            ("Les erreurs qui font écarter un CV", "Ajouter un diplôme, un poste ou un chiffre qu'on n'a pas : une vérification suffit à le découvrir. Des fautes d'orthographe, une adresse e-mail peu sérieuse, un numéro de téléphone faux. Pour une candidature sur un site d'emploi, un modèle simple sans colonnes ni bandeau de couleur, car certains logiciels de tri les lisent mal."),
            ("Faire ton CV gratuitement avec Teranga", "L'outil de Teranga est gratuit et sans compte. Raconte ton parcours en quelques lignes, ou envoie ton ancien CV (PDF, Word ou photo) : tu obtiens un CV clair, à corriger directement, à télécharger en PDF. Si tu colles une offre d'emploi, tu reçois aussi une lettre de motivation adaptée. Teranga n'invente rien et ne garde pas ce que tu envoies."),
        ],
        "faq": [
            ("Comment faire un CV sans expérience professionnelle ?", "Mets en avant ta formation, tes stages, ton bénévolat, tes petits boulots, tes responsabilités et les outils que tu maîtrises, avec des phrases qui commencent par un verbe d'action. N'invente rien : une vérification suffit."),
            ("Faut-il une photo sur un CV au Sénégal ?", "Ce n'est pas une obligation. Si tu en mets une, choisis une photo sobre et nette ; si l'offre précise ce qu'elle attend, suis l'offre."),
            ("Un CV doit-il faire une seule page ?", "Une page suffit le plus souvent, surtout pour un premier emploi ou un stage. Deux pages se justifient pour un parcours long."),
            ("Le CV de Teranga est-il vraiment gratuit ?", "Oui : sans compte, sans paiement, avec un téléchargement en PDF."),
        ],
        "related": [("cv", "Faire mon CV"), ("emploi-senegal", "Emploi au Sénégal"), ("offres-emploi", "Offres d'emploi"), ("arnaques-mobile-money-senegal", "Arnaques")]
    },
    "visa-senegal": {
        "title": "Visa Sénégal : entrée, passeport, vaccins | Teranga AI",
        "description": "Faut-il un visa pour le Sénégal ? Court séjour, passeport, carnet de vaccination, « carte d'arrivée » en ligne et faux sites de visas : ce qui est vérifié.",
        "h1": "Visa et conditions d'entrée au Sénégal",
        "intro": "Avant de réserver, trois questions : faut-il un visa, quels papiers emporter, et quels sites éviter. Voici les repères vérifiés par Teranga, avec leurs sources. Les règles d'entrée changent : vérifiez toujours auprès de l'ambassade ou du consulat du Sénégal avant le départ.",
        "sections": [
            ("Faut-il un visa ?", "Les ressortissants de l'Union européenne (dont la France), du Royaume-Uni, des États-Unis, du Canada et de nombreux autres pays n'ont en général pas besoin de visa pour un court séjour de moins de 90 jours. Pour un séjour plus long, un travail ou des études, renseignez-vous auprès de l'ambassade ou du consulat du Sénégal de votre pays."),
            ("Passeport", "Pour un Français, un passeport valide plus de 6 mois est obligatoire (France Diplomatie, conseils aux voyageurs). Autres nationalités : la règle est en général la même, à vérifier auprès de l'ambassade du Sénégal. Vérifiez la date d'expiration avant de réserver."),
            ("Carnet de vaccination", "Le 10 mars 2026, le ministère des Affaires étrangères a annoncé que le carnet de vaccination n'était plus exigé pour entrer au Sénégal (dépêche de l'APS reprise par AllAfrica). La règle a changé plusieurs fois en 2026 : vérifiez-la juste avant le départ. Ne pas être contrôlé n'empêche pas d'être protégé : demandez conseil à un centre de vaccinations internationales, notamment pour la fièvre jaune."),
            ("« Senegal Digital Arrival Card » : prudence", "Des sites privés proposent, souvent contre paiement, une « carte d'arrivée numérique » qu'ils présentent comme obligatoire. Au 7 décembre 2026, Teranga n'a trouvé aucune source officielle sénégalaise qui l'exige, et la fiche « Entrée / séjour » de France Diplomatie (mise à jour le 25 novembre 2026) n'en parle pas. Ne payez rien à un site non officiel : demandez à l'ambassade ou au consulat du Sénégal si une formalité en ligne existe pour votre voyage."),
            ("Faux sites de visas", "En avril 2026, le ministère des Affaires étrangères a signalé un faux site vendant des « visas » du Sénégal et rappelé que les visas relèvent des missions diplomatiques et consulaires. Ne versez rien à un « facilitateur » qui promet un visa ou un voyage : voir aussi notre page sur les arnaques."),
            ("Sources", "Repères relevés en novembre 2026, revérifiés le 7 décembre 2026 : repère « entrée » de Teranga (ambassades du Sénégal, à revérifier) ; passeport valide plus de 6 mois et absence de carte d'arrivée en ligne : France Diplomatie, conseils aux voyageurs pour le Sénégal, fiche « Entrée / séjour » mise à jour le 25 novembre 2026 (lue le 7 décembre 2026) ; carnet de vaccination : dépêche de l'Agence de presse sénégalaise reprise par AllAfrica le 10 mars 2026 ; faux site de visas : communiqué du ministère de l'Intégration africaine et des Affaires étrangères du 16 avril 2026 relayé par Le Soleil, SenePlus, APA et AllAfrica. Ces repères ne remplacent pas l'avis de l'ambassade ou du consulat."),
        ],
        "faq": [
            ("Un Français a-t-il besoin d'un visa pour le Sénégal ?", "En général non pour un court séjour de moins de 90 jours, mais un passeport valide plus de 6 mois est obligatoire (France Diplomatie). Vérifiez auprès de l'ambassade du Sénégal avant le départ : les règles peuvent changer."),
            ("Faut-il remplir une carte d'arrivée en ligne ?", "Au 7 décembre 2026, Teranga n'a trouvé aucune source officielle qui l'exige ; des sites privés la vendent. Demandez à l'ambassade ou au consulat avant de payer quoi que ce soit."),
            ("Le carnet de vaccination est-il obligatoire ?", "Le ministère des Affaires étrangères a annoncé le 10 mars 2026 qu'il n'était plus exigé à l'entrée. La règle a changé plusieurs fois : vérifiez juste avant le départ."),
        ],
        "related": [("arnaques-mobile-money-senegal", "Arnaques"), ("urgences", "Urgences"), ("diaspora-senegalaise", "Diaspora"), ("vie-pratique-senegal", "Vie pratique")]
    },
    "arnaques-mobile-money-senegal": {
        "title": "Arnaques Wave et Orange Money au Sénégal | Teranga AI",
        "description": "Faux agents, codes SMS, envoi « par erreur », faux SMS d'amende : reconnaître les arnaques au mobile money au Sénégal et que faire si l'on est victime.",
        "h1": "Arnaques Wave et Orange Money : les reconnaître, réagir",
        "intro": "Wave, Orange Money et Free Money (devenu Yas) servent à envoyer de l'argent, payer et recharger son crédit. Les escrocs visent surtout une chose : votre code secret. Voici les arnaques signalées au Sénégal et les bons réflexes, tirés des alertes de la BCEAO, de la Police nationale et du Trésor public.",
        "sections": [
            ("La règle d'or : votre code reste secret", "Votre code secret est personnel. Ne le dites jamais, ni à un « agent de l'opérateur », ni à un vendeur, ni à un proche ; ne le saisissez pas devant quelqu'un et ne laissez personne « faire les manipulations » sur votre téléphone. Même règle pour le code reçu par SMS. Si un tiers connaît votre code, ou au moindre doute, prévenez l'opérateur et changez-le."),
            ("Le faux agent de l'opérateur", "Un inconnu appelle pour un « problème de compte », une « mise à jour » ou un « gain », puis demande votre code secret, le code reçu par SMS, ou de taper un code qu'il vous dicte. C'est le cas le plus souvent signalé par la police et la presse. Raccrochez et rappelez l'opérateur par un numéro officiel que vous connaissez déjà. La BCEAO a aussi recensé des arnaques « par hypnose » : un inconnu engage la conversation pour obtenir le code."),
            ("L'argent envoyé « par erreur »", "Quelqu'un affirme vous avoir envoyé de l'argent par erreur et vous demande de le renvoyer : ne renvoyez rien et ne donnez aucun code, c'est une arnaque décrite par la BCEAO. Demandez à l'opérateur de gérer le retour. Si c'est vous qui vous êtes trompé de numéro, contactez tout de suite le service client avec la référence de la transaction, le numéro saisi, le montant et l'heure, et demandez une réclamation écrite : l'annulation n'est jamais garantie."),
            ("Faux SMS et faux liens", "En juillet et août 2026, le Trésor public et la Police nationale ont alerté sur de faux SMS d'« amende » avec un lien de paiement. Le Trésor indique que les services de l'État n'envoient pas de SMS avec un lien cliquable pour payer une amende. Ne cliquez pas, ne répondez pas, ne donnez aucune donnée bancaire : vérifiez sur un site officiel que vous tapez vous-même."),
            ("« Voici mon nouveau numéro »", "Un message dit : « mon téléphone est cassé, voici mon nouveau numéro », puis demande de l'argent en urgence. Rappelez votre proche sur son ancien numéro, ou posez-lui une question que lui seul connaît, avant tout envoi. Si votre propre ligne cesse soudain de fonctionner, cela peut signaler un échange frauduleux de carte SIM : prévenez aussitôt l'opérateur."),
            ("Faux vendeurs et fausses locations", "Des faux vendeurs copient les visuels de grandes enseignes, publient des annonces à prix très bas sur Facebook, Instagram ou TikTok, font payer par Wave ou Orange Money puis bloquent l'acheteur ; la police a démantelé un tel réseau en mars 2026. Un prix anormalement bas est une alerte : payez à la livraison ou à un vendeur identifiable, et gardez captures et références de paiement. Pour un logement, ne payez rien, même un « acompte », avant une visite, et exigez un reçu écrit."),
            ("Faux policiers, faux visas, faux recrutements", "De faux gendarmes et de faux policiers ont été signalés par la presse : demandez la carte professionnelle et le nom, ne remettez ni téléphone, ni code, ni argent, proposez d'aller au commissariat ; en cas de menace, appelez le 17. Ne versez rien à un intermédiaire qui promet un visa, un emploi ou un voyage : en avril 2026, le ministère des Affaires étrangères a signalé un faux site vendant des « visas » du Sénégal ; les visas relèvent des ambassades et des consulats."),
            ("Victime d'une arnaque : que faire ?", "Prévenez tout de suite l'opérateur (Wave, Orange Money, Yas…) pour bloquer le compte ; si le téléphone est perdu ou volé, faites bloquer aussi la ligne. Gardez les preuves : captures d'écran, numéros, références de transaction. Portez plainte au commissariat, à la brigade de gendarmerie ou à la Division spéciale de cybersécurité de la Police nationale (plainte contre X possible). Le remboursement n'est pas garanti. Sans réponse satisfaisante de l'opérateur, écrivez à la BCEAO, régulateur de la monnaie électronique ; l'ARTP reçoit les réclamations sur le téléphone et internet. Numéros d'urgence : <a href=\"/urgences\">teranga-ai.fr/urgences</a>."),
            ("Sources", "Repères relevés en octobre 2026 dans la presse et les synthèses qui relaient les communiqués officiels : rapport de surveillance de la BCEAO sur la monnaie électronique (2019) ; alertes du Trésor public (juillet 2026) et de la Police nationale (août 2026) sur les faux SMS ; communiqué du ministère de l'Intégration africaine et des Affaires étrangères du 16 avril 2026 sur les faux visas ; Police nationale, mars 2026, sur les faux vendeurs en ligne ; annonce du passage de Free Sénégal à Yas (novembre 2024). Frais, plafonds, coordonnées et délais changent : vérifiez-les auprès de l'opérateur, de la BCEAO ou de l'ARTP."),
        ],
        "faq": [
            ("Un agent Wave ou Orange Money peut-il me demander mon code ?", "Non. Votre code secret et le code reçu par SMS ne se donnent à personne, même à quelqu'un qui se présente comme un agent de l'opérateur. Raccrochez et rappelez l'opérateur par un numéro officiel que vous connaissez déjà."),
            ("Quelqu'un m'a envoyé de l'argent « par erreur », je le renvoie ?", "Non : c'est une arnaque décrite par la BCEAO. Ne renvoyez rien et ne donnez aucun code ; demandez à l'opérateur de gérer le retour."),
            ("On m'a volé de l'argent sur Wave ou Orange Money : que faire ?", "Prévenez tout de suite l'opérateur pour bloquer le compte, gardez les preuves (captures, numéros, références) et portez plainte au commissariat, à la gendarmerie ou à la Division spéciale de cybersécurité. Le remboursement n'est pas garanti."),
        ],
        "related": [("urgences", "Urgences"), ("demarches-senegal", "Démarches"), ("diaspora-senegalaise", "Diaspora"), ("vie-pratique-senegal", "Vie pratique")]
    },
    "entreprendre-senegal": {
        "title": "Entreprendre au Sénégal : statut, APIX, NINEA | Teranga AI",
        "description": "Créer son entreprise au Sénégal : choisir un statut, immatriculer au guichet unique de l'APIX (RCCM, NINEA), tester son offre, se faire payer et financer.",
        "h1": "Entreprendre au Sénégal",
        "intro": "Du statut juridique au premier client : les étapes pour lancer une activité au Sénégal, les démarches officielles et les accompagnements qui existent.",
        "sections": [
            ("De l'idée au projet", "Clarifiez le problème, les clients, la solution, le modèle économique et les premières actions."),
            ("Développer une activité", "Travaillez l'offre, le prix, la marge, la communication, la vente, les paiements et la livraison."),
            ("Trouver des partenaires", "Préparez une présentation courte et identifiez les entreprises, associations, écoles, médias ou acteurs publics pertinents.")
        ],
        "faq": [
            ("Où créer son entreprise au Sénégal ?", "À Dakar, au Bureau d'appui à la création d'entreprise (BCE) de l'APIX, "
             "qui regroupe les formalités (RCCM, NINEA). Les étapes officielles sont sur senegal.eregulations.org."),
            ("Quel statut choisir pour démarrer ?", "Entreprise individuelle pour démarrer seul, GIE pour produire ou vendre à "
             "plusieurs, SUARL ou SARL pour une société. Les conditions de chaque forme sont à vérifier auprès de l'APIX."),
            ("Combien de temps et combien ça coûte ?", "Cela dépend de la forme choisie et du dossier : les pièces, frais et "
             "délais officiels sont détaillés sur senegal.eregulations.org. À vérifier avant de déposer."),
            ("Teranga AI peut-il aider à créer un projet ?", "Oui. Partez d'une idée : Teranga aide à construire le plan, le "
             "budget, l'offre et le dossier, étape par étape."),
        ],
        "related": [("pour-les-entreprises", "Pour les entreprises"), ("partenaires", "Partenaires"), ("emploi-senegal", "Emploi"), ("formation-senegal", "Formation")]
    },

}


# Repères concrets et durables ajoutés aux pages les plus recherchées. Pas de
# prix ni d'horaires précis (ils changent) : seulement ce qui reste vrai d'une
# saison à l'autre, avec un renvoi vers la vérification le jour J.
SEO_PAGE_GUIDES = {
    "voyage-senegal": [
        ("Quand partir", "La saison sèche, de novembre à mai, est la plus confortable : peu de pluie et des soirées "
         "fraîches sur la côte. La saison des pluies (environ de juillet à octobre, plus tôt et plus longue en Casamance) "
         "rend certaines pistes difficiles mais la nature est verte. Les grandes fêtes religieuses changent l'affluence : "
         'voir le <a href="/calendrier-fetes-senegal">calendrier des fêtes</a>.'),
        ("Formalités et santé", "Les ressortissants de l'Union européenne n'ont en général pas besoin de visa pour un "
         "court séjour : vérifiez les conditions à jour auprès de l'ambassade avant de partir. Le vaccin contre la fièvre "
         "jaune est recommandé (exigé si vous arrivez d'un pays où elle circule). Demandez conseil à un médecin pour le "
         'paludisme. Gardez les <a href="/urgences">numéros d\'urgence</a> : police 17, pompiers 18, SAMU 1515.'),
        ("Argent et téléphone", "La monnaie est le franc CFA (XOF), à parité fixe avec l'euro : 1 € = 655,957 FCFA. "
         "Les paiements mobiles (Wave, Orange Money) sont partout ; gardez aussi des petites coupures pour les taxis et "
         "les marchés. Une carte SIM locale s'achète facilement avec un passeport. Heure : UTC+0 toute l'année."),
        ("Itinéraire d'une semaine", "Dakar et Gorée (2 jours), le Lac Rose puis le désert de Lompoul (1 à 2 jours), "
         "Saint-Louis et le parc du Djoudj selon la saison (2 jours), retour par la côte. Sur 10 à 14 jours, ajoutez le "
         "delta du Saloum et la Petite Côte. La Casamance demande un vol ou le bateau de nuit depuis Dakar. "
         'Le <a href="/trip-planner">planificateur de voyage</a> construit un programme jour par jour.'),
        ("Savoir-vivre", "On salue toujours avant de demander quelque chose (« Salaam aleekum »). Tenue couverte dans "
         "les lieux religieux, notamment à Touba. Demandez avant de photographier quelqu'un. Au marché, le prix se "
         "négocie avec le sourire."),
    ],
    "transport-senegal": [
        ("Depuis l'aéroport AIBD", "L'aéroport international Blaise Diagne est à Diass, à environ 45 km du centre de "
         "Dakar, relié par l'autoroute à péage. Options : taxi (prix fixé avant de monter), navettes, voiture avec "
         "chauffeur réservée à l'avance. Le TER relie Dakar à l'aéroport via Diamniadio : la section Diamniadio–AIBD "
         "est en service depuis le 28 septembre 2026 (APS). Horaires, gares et tarifs : vérifiez auprès de "
         'l\'exploitant du TER. Détails sur la page <a href="/aibd-dakar">AIBD → Dakar</a>.'),
        ("Se déplacer à Dakar", "Les taxis n'ont pas de compteur : on fixe le prix avant de partir. Les applications "
         "comme Yango ou Heetch affichent un prix à l'avance. Le BRT (bus rapide sur voie réservée) relie le centre à "
         "Guédiawaye, le TER dessert la banlieue, Diamniadio et l'aéroport AIBD, et les bus Dakar Dem Dikk couvrent la ville. "
         "Évitez les heures de pointe sur la corniche et l'autoroute."),
        ("Entre les villes", "Les « sept-places » (taxis-brousse) partent quand ils sont pleins, depuis la gare routière "
         "des Baux Maraîchers à Pikine pour Dakar ; ils sont rapides mais serrés. Les bus et cars sont moins chers et plus "
         "lents. La location de voiture avec chauffeur est la solution la plus simple pour un circuit."),
        ("Vers la Casamance", "Trois options : l'avion vers Ziguinchor ou Cap Skirring, le bateau de nuit "
         "Dakar–Ziguinchor (environ 15 heures, cabines à réserver), ou la route par la Gambie via le pont de Farafenni, "
         "avec passage de frontière."),
        ("Gorée et les îles", "La chaloupe pour Gorée part de la gare maritime de Dakar (environ 20 minutes de "
         "traversée). Les pirogues desservent Ngor depuis la plage, et les îles du Saloum depuis Ndangane, Djiffer ou "
         "Toubacouta : gilet de sauvetage obligatoire, demandez-le."),
    ],
    "meteo-dakar": [
        ("Le climat de Dakar", "Grâce à l'océan et à l'alizé, Dakar est la ville la plus fraîche du pays. De décembre "
         "à avril, les matinées et soirées sont fraîches, avec parfois de la brume de poussière (harmattan). De juillet "
         "à octobre, il fait chaud et humide, avec des averses orageuses souvent courtes mais fortes."),
        ("Mer et plages", "La houle est plus forte sur la côte nord et ouest (Yoff, Ngor, Almadies) que vers la Petite "
         "Côte. Baignez-vous seulement sur les plages surveillées et écoutez les consignes locales : les courants peuvent "
         "être dangereux."),
        ("Prévisions officielles", 'Pour les alertes et prévisions, la référence est l\'ANACIM, l\'agence nationale de '
         'la météorologie (<a href="https://www.anacim.sn" target="_blank" rel="noopener noreferrer">anacim.sn</a>). '
         "Demandez à Teranga AI la météo d'un lieu précis : la réponse s'appuie sur des prévisions du jour."),
    ],
    "emploi-senegal": [
        ("Où chercher", "Les sites d'offres d'emploi sénégalais, les pages carrières des entreprises, LinkedIn et les "
         "groupes professionnels sont les canaux les plus utilisés. Le réseau compte beaucoup : anciens camarades, "
         "associations professionnelles, forums emploi des universités et des écoles. Les sites d'offres vérifiés par "
         'Teranga sont réunis sur la page <a href="/offres-emploi">Offres d\'emploi au Sénégal</a>.'),
        ("Organismes à connaître", "L'Agence nationale pour la promotion de l'emploi des jeunes (ANPEJ), l'Office national de formation "
         "professionnelle (ONFP) et la Délégation générale à l'entrepreneuriat rapide des femmes et des jeunes (DER/FJ) accompagnent les jeunes et les "
         "porteurs de projets. Leurs programmes changent : vérifiez les services actuels sur leur site officiel."),
        ("Un CV qui fonctionne", "Une page, un titre clair (le poste visé), vos compétences concrètes, des résultats "
         "chiffrés, vos langues (français, anglais, wolof…) et un numéro WhatsApp joignable. Adaptez-le à chaque offre : "
         "Teranga AI peut le reformuler à partir de l'annonce."),
        ("Se méfier des arnaques", "Une vraie offre ne demande jamais de payer pour obtenir un entretien, un contrat "
         "ou un visa de travail. Vérifiez l'entreprise (site, adresse, numéro) avant d'envoyer vos pièces d'identité."),
    ],
    "formation-senegal": [
        ("Les grandes voies", "Universités publiques (dont l'Université virtuelle du Sénégal, à distance), écoles et "
         "instituts privés, formation professionnelle et technique, et les instituts supérieurs d'enseignement "
         "professionnel (ISEP) tournés vers les métiers. Le bon choix dépend du métier visé, du budget et de la ville."),
        ("Avant de s'inscrire", "Vérifiez que le diplôme est reconnu par l'État, demandez le taux d'insertion des "
         "anciens élèves, le programme détaillé et les stages proposés. Méfiez-vous des promesses d'emploi garanti."),
        ("Se former en ligne", "Beaucoup de compétences numériques s'apprennent gratuitement : bureautique, "
         "programmation, analyse de données, marketing digital, IA. Un projet concret (site, application, étude) "
         "montré à un employeur vaut souvent plus qu'un certificat seul."),
        ("Financer sa formation", "Bourses de l'État, bourses d'écoles et de fondations, formation en alternance ou "
         "financée par l'employeur. Les appels à candidatures ont des dates limites : notez-les dès leur publication."),
    ],
    "entreprendre-senegal": [
        ("Choisir une forme juridique", "Entreprise individuelle pour démarrer seul, GIE pour un groupe qui veut "
         "produire ou vendre ensemble, SARL ou SUARL pour une société. L'immatriculation donne un NINEA (identifiant "
         "fiscal) et un RCCM ; le guichet unique de l'APIX centralise les formalités à Dakar."),
        ("Tester avant d'investir", "Vendez d'abord à une dizaine de clients réels, même à petite échelle (WhatsApp, "
         "marché, bouche-à-oreille), avant d'acheter du matériel ou de louer un local. Notez chaque vente et chaque "
         "dépense dès le premier jour."),
        # Source : senegal.eregulations.org (procédures de création d'entreprise, BCE de l'APIX), relevé du 22/11/2026.
        ("Où faire les démarches", "À Dakar, le Bureau d'appui à la création d'entreprise (BCE) de l'APIX, 52-54 rue "
         "Mohamed V, reçoit du lundi au vendredi de 8 h à 17 h. Les étapes, pièces, frais et délais de chaque forme sont "
         "décrits sur senegal.eregulations.org, le portail officiel des procédures : à vérifier avant de vous déplacer."),
        ("Se faire payer", "Wave et Orange Money sont les moyens de paiement les plus courants ; un numéro marchand "
         "rassure les clients et sépare l'argent de l'activité de l'argent personnel."),
        ("Se faire accompagner", "Incubateurs, chambres de commerce, programmes de la DER/FJ et du FONGIP (garantie "
         "de crédit) : vérifiez les conditions actuelles sur leurs sites officiels. Teranga AI peut vous aider à "
         "préparer le dossier, le budget et le pitch."),
    ],
    "vie-pratique-senegal": [
        ("Payer au quotidien", "Le franc CFA (XOF) a une parité fixe avec l'euro (1 € = 655,957 FCFA). Wave et Orange "
         "Money servent à payer, envoyer et retirer de l'argent ; les distributeurs sont nombreux en ville, plus rares en "
         "brousse."),
        ("Téléphone et internet", "Les principaux opérateurs sont Orange, Free et Expresso. Une carte SIM s'achète avec "
         "une pièce d'identité ; les forfaits internet se rechargent par code ou par mobile money."),
        ("Santé et urgences", 'Les numéros 17 (police), 18 (pompiers) et 1515 (SAMU) sont gratuits. La page '
         '<a href="/urgences">Urgences</a> reste lisible hors connexion. Pour une pharmacie de garde, demandez localement : '
         "la liste est affichée sur la porte des pharmacies."),
        ("Démarches", "Les règles et tarifs administratifs changent : vérifiez toujours sur le site du service public ou "
         "auprès de l'administration concernée. Teranga AI peut vous aider à préparer la liste des pièces et vos questions."),
    ],
}


# Fiches de la base de connaissances ajoutées aux pages thématiques : contenu
# réel et maillage interne vers /lieux (ou plats pour les pages cuisine).
_TOP_SITES = ["goree", "saint-louis", "djoudj", "niokolo-koba", "saloum", "bassari", "lac-rose", "touba"]
_DAKAR_SITES = ["dakar-renaissance", "musee-civilisations", "ile-de-ngor", "marche-sandaga", "soumbedioune",
                "pointe-des-almadies", "mosquee-divinite", "iles-de-la-madeleine"]
SEO_PAGE_PLACES = {
    "senegal": _TOP_SITES, "regions-senegal": _TOP_SITES, "assistant-senegal": _TOP_SITES, "ia-senegal": _TOP_SITES,
    "france-senegal": _TOP_SITES[:6], "diaspora-senegalaise": _TOP_SITES[:6],
    "dakar": _DAKAR_SITES, "visiter-dakar": _DAKAR_SITES, "assistant-ia-dakar": _DAKAR_SITES[:6],
    "meteo-dakar": _DAKAR_SITES[:4], "transport-dakar": ["goree", "lac-rose", "dakar-renaissance", "ile-de-ngor"],
    "aibd-dakar": ["goree", "lac-rose", "reserve-de-bandia", "saly"],
    "visiter-goree": ["goree", "dakar-renaissance", "musee-civilisations", "iles-de-la-madeleine"],
}
SEO_PAGE_DISHES = {"specialites-senegal", "restaurants-dakar"}
# Fiches de lieu doublées par une page guide : la fiche reste accessible mais renvoie sa canonique vers la page guide
# et sort du sitemap, pour qu'une seule adresse se positionne sur la requête (trois pages Gorée se concurrençaient).
PLACE_CANONICAL_PATHS = {"goree": "/visiter-goree"}


def place_href(place_id):
    """Lien interne vers un lieu : la page guide quand elle existe, sinon la fiche /lieux/<id>."""
    return PLACE_CANONICAL_PATHS.get(str(place_id)) or "/lieux/%s" % quote(str(place_id))
# Questions concrètes de la diaspora (plan du 19 octobre 2026, docs/PLAN-DIASPORA.md). Chacune a une réponse vérifiée :
# réponse prête (services/quick_answers.py) ou repères (services/practical_facts.py), voir tests/test_page_diaspora.py.
# Un clic pré-remplit la question dans Teranga ; elle n'est jamais envoyée sans l'utilisateur.
DIASPORA_QUESTIONS = (
    ("Argent", "100 euros en FCFA ?"),
    ("Envoyer de l'argent", "Comment envoyer de l'argent au Sénégal ?"),
    ("Fêtes", "C'est quand la Tabaski ?"),
    ("Papiers", "Quels papiers pour renouveler ma carte d'identité ?"),
    ("Terrain", "Que faut-il vérifier avant d'acheter un terrain au Sénégal ?"),
    ("Arrivée", "Que prévoir en arrivant à l'aéroport AIBD ?"),
    ("Urgences", "Quels numéros d'urgence au Sénégal ?"),
)


# Pages lues par les partenaires : l'appel à l'action mène au formulaire de demande.
PARTNER_SLUGS = {"partenaires", "pour-les-entreprises", "media-kit", "presse"}
DEFAULT_CTA = ('<div class="ctaBox"><strong>Une question précise ?</strong><p>Réponse courte, photo et carte quand le lieu '
               'est connu.</p><a class="cta primary" href="/">Ouvrir Teranga AI</a></div>')
# Page Emploi (plan du 21 novembre 2026, tout sur le CV) : le bouton mène à l'outil de CV.
CV_CTA = ('<div class="ctaBox"><strong>Votre CV, gratuit</strong><p>Envoyez votre CV ou racontez votre parcours : Teranga '
          'en fait un CV clair, prêt en PDF, sans rien inventer.</p><a class="cta primary" href="/cv">Faire mon CV gratuit</a></div>')
PARTNER_CTA = ('<div class="ctaBox"><strong>Devenir partenaire</strong><p>Présentez votre activité en une minute : nous '
               'vous recontactons par téléphone, WhatsApp ou e-mail.</p><div class="actions">'
               '<a class="cta primary" href="/offres-partenaires#demande">Demander un partenariat</a>'
               '<a class="cta" href="/offres-partenaires">Voir les offres</a></div></div>')

def _seo_extra_html(slug, places=None, dishes=None):
    by_id = {str(p.get("id")): p for p in places or [] if isinstance(p, dict)}
    chosen = [by_id[i] for i in SEO_PAGE_PLACES.get(slug, []) if i in by_id]
    parts = []
    if chosen:
        cards = "".join(
            '<a class="card" href="%s"><strong>%s</strong><br><small>%s</small></a>'
            % (place_href(p["id"]), escape(str(p.get("name", ""))), escape(str(p.get("summary", ""))))
            for p in chosen
            # Pas de carte qui renverrait vers la page elle-même.
            if place_href(p["id"]) != "/%s" % slug
        )
        parts.append('<section><h2>Lieux à découvrir</h2><div class="grid">%s</div></section>' % cards)
        if slug == "visiter-goree" and chosen[0].get("history"):
            parts.insert(0, "<section><h2>Histoire de l'île de Gorée</h2><p>%s</p></section>" % escape(str(chosen[0]["history"])))
            if chosen[0].get("access"):
                parts.insert(1, "<section><h2>Comment aller à Gorée</h2><p>%s</p></section>" % escape(str(chosen[0]["access"])))
    if slug == "regions-senegal":
        # La liste des régions en texte brut ne menait nulle part : les 14 pages /regions/<nom>
        # n'étaient atteignables que depuis une fiche de lieu (3 clics) ou le plan du site.
        cards = "".join(
            '<a class="card" href="/regions/%s"><strong>%s</strong><br><small>%s</small></a>'
            % (region_slug(name), escape(name), escape(REGION_CONTENT[name][0]))
            for name in REGION_SEO_NAMES
        )
        parts.insert(0, '<section><h2>Le guide de chaque région</h2><div class="grid">%s</div></section>' % cards)
    if slug == "diaspora-senegalaise":
        cards = "".join(
            # lang=fr : les questions sont en français ; sans lui, un visiteur resté en anglais ou en wolof n'aurait pas
            # les réponses prêtes (en français seulement). Espace insécable avant « ? » à l'affichage : le point
            # d'interrogation ne passe jamais seul à la ligne.
            '<a class="card" href="/?lang=fr&amp;q=%s"><strong>%s</strong><br><small>%s</small></a>'
            % (quote(question, safe=""), escape(label), escape(question).replace(" ?", "\u00a0?"))
            for label, question in DIASPORA_QUESTIONS
        )
        parts.insert(0, "<section><h2>Les questions de la diaspora</h2><p>Touchez une question : elle s'ouvre dans "
                        'Teranga, prête à envoyer.</p><div class="grid">%s</div></section>' % cards)
    if slug in SEO_PAGE_DISHES and dishes:
        items = "".join(
            "<h3>%s</h3><p>%s</p>" % (escape(str(d.get("name", ""))), escape(str(d.get("text", ""))))
            for d in dishes if isinstance(d, dict) and d.get("name")
        )
        parts.append('<section class="faq"><h2>Plats et boissons à goûter</h2>%s</section>' % items)
    return "".join(parts)


# Guide JOJ : trois repères en tête de page, tirés des mêmes faits officiels que la page (olympics.com, relevé du
# 31 octobre 2026) : du 31 octobre au 13 novembre 2026 (14 jours), trois sites, premiers JOJ organisés en Afrique.
JOJ_FACTS_HTML = (
    '<ul class="joj-facts">'
    "<li><b>31 oct. → 13 nov.</b><span>2026, 14 jours</span></li>"
    "<li><b>3 sites</b><span>Dakar, Diamniadio, Saly</span></li>"
    "<li><b>Une première</b><span>en Afrique</span></li>"
    "</ul>\n"
)


def _fr_hreflang_links(slug, site_url):
    """Balises hreflang d'une page française qui remplace un guide traduit (/fr/goree-island → /visiter-goree) :
    les versions en, es, de, it pointent ici, cette page pointe vers elles (liens réciproques)."""
    from services.international_seo import hreflang_links, international_topic_for_fr_path

    topic = international_topic_for_fr_path("/" + slug)
    return hreflang_links(topic, site_url) if topic else ""


JOJ_PAST_NOTICE = ("Les JOJ Dakar 2026 sont terminés : ils ont eu lieu du 31 octobre au 13 novembre 2026. Cette page "
                   "reste un repère sur les sites des Jeux.")
JOJ_PAST_DESCRIPTION = ("Les JOJ Dakar 2026 ont eu lieu du 31 octobre au 13 novembre 2026 : retour sur les sites de "
                        "Dakar, Diamniadio et Saly, premiers Jeux de la Jeunesse en Afrique.")
# Textes des sites au passé (audit du 27 novembre 2026 : « accueille », « se dispute », « ont lieu » restaient au présent).
JOJ_PAST_SECTIONS = {
    "Dakar": "La natation s'est disputée au complexe de la Tour de l'Œuf et l'athlétisme au stade Iba Mar Diop. La "
             "Corniche Ouest a accueilli les festivités, le cyclisme sur route et des animations sportives et culturelles.",
    "Diamniadio": "La cérémonie d'ouverture a eu lieu le 31 octobre au stade Abdoulaye Wade. Le judo, l'escrime, la "
                  "gymnastique artistique et le tennis de table se sont disputés au centre des expositions, le badminton "
                  "et des matchs de futsal au Dakar Arena. La cérémonie de clôture s'est tenue le 13 novembre au village "
                  "olympique de la jeunesse.",
    "Saly": "Sur la Petite Côte, la plage de Saly a accueilli notamment le beach-volley, la voile, l'aviron de mer et le "
            "triathlon.",
}
JOJ_PAST_OFFICIAL_ANSWER = ("Non. Teranga AI n'est pas un site officiel des JOJ : il n'est lié ni au Comité international "
                            "olympique ni au comité d'organisation. Les résultats sont sur le site officiel.")


def _joj_page_after_closing(page):
    """Guide JOJ après la clôture (13 novembre 2026, services/events.py) : au passé, sans programme du jour ni
    billets à chercher, ni trajets « entre deux épreuves »."""
    from services import events

    if not events.event_is_over("Jeux Olympiques de la Jeunesse"):
        return page
    past = dict(page)
    past["intro"] = page["intro"].replace("ont lieu du 31 octobre", "ont eu lieu du 31 octobre")
    # Description lue par Google (et reprise dans les données structurées) : plus de programme à trouver.
    past["description"] = JOJ_PAST_DESCRIPTION
    past["sections"] = [("Les Jeux sont terminés", JOJ_PAST_NOTICE)] + [
        (title, JOJ_PAST_SECTIONS.get(title, text)) for title, text in page["sections"]
        if title not in {"Programme et billets", "Vos trajets avec Teranga AI"}
    ]
    past["faq"] = [
        ("Quand ont eu lieu les JOJ Dakar 2026 ?" if q.startswith("Quand ont lieu") else q,
         JOJ_PAST_OFFICIAL_ANSWER if q.startswith("Teranga AI est-il le site officiel") else a)
        for q, a in page["faq"]
    ]
    return past


def render_seo_page(slug, site_url, places=None, dishes=None):
    page = SEO_PAGES.get(slug)
    if not page:
        return None
    joj_checked = "31 octobre 2026"
    if slug == "joj-dakar-2026":
        during = page
        page = _joj_page_after_closing(page)
        if page is not during:
            joj_checked = "31 décembre 2026"
    sections = "".join(
        "<section><h2>%s</h2><p>%s</p></section>" % (heading, text)
        for heading, text in list(page["sections"]) + SEO_PAGE_GUIDES.get(slug, [])
    )
    faq_html = ""
    faq_ld = []
    if page.get("faq"):
        items = "".join("<div class='faq'><h3>%s</h3><p>%s</p></div>" % (q, a) for q, a in page["faq"])
        faq_html = "<section><h2>Questions fréquentes</h2>%s</section>" % items
        faq_ld = [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in page["faq"]
        ]
    related = "".join('<a href="/%s">%s</a>' % (s, label) for s, label in page.get("related", []))
    related_html = ""
    if related:
        related_html = '<span class="related-label">Voir aussi :</span>%s<a href="/explorer">Explorer</a><a href="/lieux">Lieux</a>' % related
    if slug in PARTNER_SLUGS:
        source_link = ""
    elif slug == "joj-dakar-2026":
        source_link = (
            '<p class="source">Source : <a href="https://www.olympics.com/en/dakar-2026" target="_blank" '
            f'rel="noopener noreferrer">site officiel des JOJ Dakar 2026</a>, relevé le {joj_checked}. '
            "Teranga AI n'est pas un site officiel des JOJ.</p>"
        )
    elif slug in {"senegal", "regions-senegal"}:
        source_link = (
            '<p class="source">Source : <a href="https://www.tourisme.gouv.sn/donnees-generales-sur-le-senegal.html" '
            'target="_blank" rel="noopener noreferrer">Ministère du Tourisme du Sénégal</a>.</p>'
        )
    else:
        source_link = (
            '<p class="source">Repères : <a href="https://www.au-senegal.com/" '
            'target="_blank" rel="noopener noreferrer">Au Sénégal</a>.</p>'
        )
    url = "%s/%s" % (site_url, slug)
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "name": page["title"],
                "description": page["description"],
                "url": url,
                "isPartOf": {"@type": "WebSite", "name": "Teranga AI", "url": site_url + "/"},
                "inLanguage": "fr",
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Accueil", "item": site_url + "/"},
                    {"@type": "ListItem", "position": 2, "name": page["h1"], "item": url},
                ],
            },
        ],
    }
    if faq_ld:
        ld["@graph"].append({"@type": "FAQPage", "mainEntity": faq_ld})
    ld_json = json.dumps(ld, ensure_ascii=True).replace("<", "\\u003c")
    html = """<!doctype html>
<html lang=\"fr\">
<head>
<meta charset=\"utf-8\">
<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">
<meta name=\"robots\" content=\"index,follow\">
<meta name=\"description\" content=\"%(description)s\">
<link rel=\"canonical\" href=\"%(url)s\">
<meta property=\"og:site_name\" content=\"Teranga AI\">
<meta property=\"og:title\" content=\"%(title)s\">
<meta property=\"og:description\" content=\"%(description)s\">
<meta property=\"og:type\" content=\"article\">
<meta property=\"og:locale\" content=\"fr_SN\">
<meta property=\"og:url\" content=\"%(url)s\">
<meta property=\"og:image\" content=\"%(site)s/og.png\">
<meta name=\"twitter:card\" content=\"summary_large_image\">
<meta name=\"twitter:title\" content=\"%(title)s\">
<meta name=\"twitter:description\" content=\"%(description)s\">
<meta name=\"twitter:image\" content=\"%(site)s/og.png\">
<title>%(title)s</title>
<script type=\"application/ld+json\">%(ld)s</script>
%(head)s
</head>
<body>%(header)s<main>
<div class=\"related\">%(related)s<button id=\"share-page\" class=\"share-page\" type=\"button\">Partager</button></div><script src=\"%(share_js)s\" defer></script>
<article%(article_class)s>
<div class=\"kicker\">Sénégal · Teranga AI</div>
<h1>%(h1)s</h1>
<p class=\"intro\">%(intro)s</p>
%(lead)s%(sections)s
%(faq)s
%(cta)s
%(source)s
</article>
</main>%(footer)s</body></html>""" % {
        "description": page["description"],
        "url": url,
        "title": page["title"],
        "site": site_url,
        "ld": ld_json,
        "related": related_html,
        "cta": PARTNER_CTA if slug in PARTNER_SLUGS else CV_CTA if slug == "emploi-senegal" else DEFAULT_CTA,
        "share_js": asset_url("share-page.js"),
        "h1": page["h1"],
        "intro": page["intro"],
        "article_class": ' class="page-joj"' if slug == "joj-dakar-2026" else "",
        "lead": JOJ_FACTS_HTML if slug == "joj-dakar-2026" else "",
        "sections": sections + _seo_extra_html(slug, places, dishes),
        "faq": faq_html,
        "source": source_link,
        "head": _fr_hreflang_links(slug, site_url) + HEAD_ASSETS,
        "header": site_header(),
        "footer": site_footer(),
    }
    return Response(html, mimetype="text/html", headers={"Cache-Control": "public, max-age=3600"})


REGION_SEO_NAMES = ["Dakar","Diourbel","Fatick","Kaffrine","Kaolack","Kédougou","Kolda","Louga","Matam","Saint-Louis","Sédhiou","Tambacounda","Thiès","Ziguinchor"]

def region_slug(name):
    import unicodedata
    value = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii").lower()
    return "-".join(value.split())

REGION_CONTENT = {
    "Dakar": ("capitale et région côtière", "Dakar, Plateau, Gorée, Ngor, Almadies", "voyage, culture, transport, gastronomie et sorties"),
    "Diourbel": ("région du centre du Sénégal", "Diourbel, Touba et Mbacké", "culture, patrimoine, déplacements et découverte du centre"),
    "Fatick": ("région entre Sine et Saloum", "Fatick, Foundiougne et les îles du Saloum", "Sine-Saloum, nature, villages, patrimoine et itinéraires"),
    "Kaffrine": ("région du centre", "Kaffrine et les localités du bassin arachidier", "routes, vie locale, culture et découverte du centre"),
    "Kaolack": ("carrefour commercial du centre-ouest", "Kaolack et le Saloum", "marchés, transport, culture et itinéraires"),
    "Kédougou": ("région du sud-est", "Kédougou, pays Bassari et reliefs du Sénégal oriental", "nature, randonnée, patrimoine et voyage"),
    "Kolda": ("région de Haute-Casamance", "Kolda et les territoires de Haute-Casamance", "culture, nature, gastronomie et déplacements"),
    "Louga": ("région du nord-ouest", "Louga et le Ferlo", "culture, routes, découverte du nord et étapes"),
    "Matam": ("région du nord-est le long du fleuve Sénégal", "Matam et la vallée du fleuve", "culture, fleuve, déplacements et patrimoine"),
    "Saint-Louis": ("région historique du nord", "Saint-Louis, langue de Barbarie et vallée du fleuve", "patrimoine, culture, nature et voyage"),
    "Sédhiou": ("région de Casamance", "Sédhiou et la moyenne Casamance", "culture, nature, fleuve et découverte de la Casamance"),
    "Tambacounda": ("région du Sénégal oriental", "Tambacounda et les portes du Sénégal oriental", "nature, routes, parcs et itinéraires"),
    "Thiès": ("région de l'ouest autour de la Petite Côte", "Thiès, Tivaouane, Mbour et la Petite Côte", "plages, transport, patrimoine et tourisme"),
    "Ziguinchor": ("région de Basse-Casamance", "Ziguinchor, Oussouye, Cap Skirring et la Casamance", "plages, culture, nature, gastronomie et voyage"),
}

def _region_dossier_html(region_name, knowledge_regions):
    """Identité, géographie, économie, culture et cuisine de la région (base de connaissances)."""
    region = next((r for r in knowledge_regions or [] if isinstance(r, dict) and r.get("name") == region_name), None)
    if not region:
        return ""
    dossier = region.get("regional_dossier") or {}
    parts = []
    intro = " ".join(str(x) for x in (dossier.get("identity"), dossier.get("geography")) if x)
    if intro:
        capital = dossier.get("capital_regionale")
        extra = f" Capitale régionale : {escape(str(capital))}." if capital else ""
        departments = region.get("departments") or []
        if departments:
            extra += " Départements : " + escape(", ".join(map(str, departments))) + "."
        parts.append(f"<section><h2>La région en bref</h2><p>{escape(intro)}{extra}</p></section>")
    rows = []
    for label, values in (("Économie", dossier.get("economy")), ("Culture", dossier.get("culture")),
                          ("Thèmes de voyage", region.get("themes")), ("À ne pas manquer", region.get("highlights"))):
        if values:
            rows.append(f"<li><strong>{label} :</strong> {escape(', '.join(map(str, values)))}.</li>")
    if rows:
        parts.append(f"<section><h2>Économie, culture et incontournables</h2><ul>{''.join(rows)}</ul></section>")
    foods = region.get("foods") or dossier.get("foods") or []
    if foods:
        parts.append(
            f"<section><h2>Que manger dans la région {escape(region_name)} ?</h2>"
            f"<p>Spécialités à goûter : {escape(', '.join(map(str, foods)))}. Demandez à Teranga AI où les trouver et comment elles se préparent.</p></section>"
        )
    return "".join(parts)


def render_region_page(region_name, site_url, knowledge_places=None, knowledge_regions=None):
    if region_name not in REGION_SEO_NAMES:
        return None
    slug = region_slug(region_name)
    url = f"{site_url}/regions/{slug}"
    descriptor, places, topics = REGION_CONTENT.get(
        region_name,
        ("région du Sénégal", region_name, "voyage et informations pratiques"),
    )
    title = f"Région {region_name} au Sénégal : guide pratique | Teranga AI"
    description = f"Guide de la région de {region_name} au Sénégal : {places}. Repères pour {topics}."
    if len(description) > 160:
        description = description[:157].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebPage", "name": title, "description": description, "url": url, "inLanguage": "fr"},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Accueil", "item": site_url + "/"},
                {"@type": "ListItem", "position": 2, "name": "14 régions du Sénégal", "item": site_url + "/regions-senegal"},
                {"@type": "ListItem", "position": 3, "name": region_name, "item": url}
            ]}
        ]
    }
    # Fiches de la base de connaissances : maillage interne vers /lieux/<id>.
    region_places = [p for p in knowledge_places or [] if p.get("id") and p.get("region") == region_name]
    places_section = ""
    if region_places:
        cards = "".join(
            f'<a class="card" href="{place_href(p["id"])}"><strong>{escape(str(p.get("name", "")))}</strong>'
            f'<br><small>{escape(str(p.get("summary", "")))}</small></a>'
            for p in region_places
        )
        places_section = f'<section><h2>Lieux à visiter dans la région {escape(region_name)}</h2><div class="grid">{cards}</div></section>'
        ld["@graph"].append({
            "@type": "ItemList",
            "name": f"Lieux à visiter : {region_name}",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "url": site_url + place_href(p["id"]), "name": p.get("name", "")}
                for i, p in enumerate(region_places)
            ],
        })
    dossier_section = _region_dossier_html(region_name, knowledge_regions)
    # « Comment y aller » (guide touristique, 2 décembre 2026) : les accès sourcés des fiches de la région, tels quels
    # (ils gardent leurs « à vérifier »), avec un lien vers chaque fiche.
    acces = [p for p in region_places if str(p.get("access", "")).strip()]
    acces_section = ""
    if acces:
        items = "".join(
            f'<li><a href="{place_href(p["id"])}"><strong>{escape(str(p.get("name", "")))}</strong></a> : '
            f'{escape(str(p["access"]))}</li>'
            for p in acces
        )
        acces_section = f'<section><h2>Comment y aller</h2><ul class="region-acces">{items}</ul></section>'
    ld_json = json.dumps(ld, ensure_ascii=True).replace("<", "\\u003c")
    related = "".join(
        f'<a href="/regions/{region_slug(name)}">{name}</a>'
        for name in REGION_SEO_NAMES if name != region_name
    )
    html = f'''<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="index,follow"><meta name="description" content="{description}">
<link rel="canonical" href="{url}"><meta property="og:site_name" content="Teranga AI"><meta property="og:title" content="{title}">
<meta property="og:description" content="{description}"><meta property="og:type" content="article"><meta property="og:url" content="{url}">
<meta property="og:image" content="{site_url}/og.png"><meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}"><meta name="twitter:description" content="{description}"><meta name="twitter:image" content="{site_url}/og.png">
<title>{title}</title><script type="application/ld+json">{ld_json}</script>
{HEAD_ASSETS}
</head>{body_tag(region_name)}{site_header('/regions-senegal')}<main><p class="related"><a href="/regions-senegal">← Les 14 régions du Sénégal</a></p><article><small>TERANGA AI · GUIDE RÉGIONAL</small>
<h1>Région {region_name}</h1><p class="muted">{region_name} est une {descriptor}. Repères de lieux : {places}.</p>
<section><h2>Que découvrir ?</h2><p>Cette page sert de point de départ pour {topics}. Demandez à Teranga AI un itinéraire adapté à vos dates, votre budget et votre moyen de transport.</p></section>
{dossier_section}{places_section}{acces_section}<section><h2>Informations pratiques</h2><p>Transport, météo, horaires, prix et conditions peuvent changer. Pour ces données, indiquez une date et vérifiez les sources récentes avant de prendre une décision.</p></section>
<section><h2>Préparer votre étape</h2><p>Précisez votre ville de départ, votre destination, la durée du séjour et vos centres d'intérêt pour obtenir une proposition plus utile.</p></section>
<div class="actions"><a class="cta" href="/trip-planner?region={slug}">Planifier un voyage</a><a class="cta" href="/explorer?region={slug}">Explorer les lieux</a></div>
<section><h2>Autres régions</h2><div class="related">{related}</div></section>
</article></main>{site_footer()}</body></html>'''
    return Response(html, mimetype="text/html", headers={"Cache-Control":"public, max-age=3600"})
