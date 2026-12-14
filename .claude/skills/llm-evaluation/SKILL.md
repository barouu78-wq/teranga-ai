---
name: llm-evaluation
description: À utiliser pour comparer les réponses finales de Teranga AI avant et après un changement de modèle ou de consigne, ou pour examiner un écart de qualité en français, en anglais ou en wolof.
---

# Évaluer ce que lit le visiteur

Commencer par préciser le type de preuve disponible. Les règles de `AGENTS.md` et les autorisations du propriétaire s’appliquent.

| Données disponibles | Contrôle adapté |
|---|---|
| Faits transmis au modèle | Utiliser `banc-ia` et le mode `hors-ligne` pour retrouver une information absente du contexte |
| Choix de la route ou du modèle | Consulter `scripts/banc_v3.py` qui simule l’IA |
| Réponses déjà enregistrées et anonymisées | Comparer les versions à l’aveugle puis noter les fiches humaines |
| Aucune réponse finale | Indiquer « MANQUANT » pour la qualité des réponses générées |

## Distinguer les contrôles gratuits des appels payants

À la racine du projet, en environnement de test, la commande suivante contrôle les faits et les réponses prêtes. Aucun modèle ne génère de texte pendant ce contrôle.

```powershell
python scripts/banc_qualite.py hors-ligne
```

Le mode `reel` est payant, même avec `--local`. Ne le lancer qu’avec l’accord écrit du propriétaire pour le périmètre et le coût. Utiliser des questions de test et garder les échanges privés et les clés hors des fiches et du dépôt.

## Comparer deux versions

1. Relever les identifiants des cas dans [le jeu de questions](../../../tests/banc_qualite/questions.json). Comparer les mêmes questions, la même langue et les mêmes faits de référence. Distinguer les réponses prêtes des réponses générées. Noter quelle variable a changé.
2. Masquer le nom des versions et varier leur ordre. Pour chaque réponse, vérifier les faits attendus et les affirmations interdites. Consigner le passage qui justifie un écart. Faire relire le wolof par une personne qui le maîtrise. Si cette relecture manque, laisser les critères concernés sans note.
3. Utiliser la grille de `scripts/banc_qualite.py`. L’exactitude vaut 25 points, la compréhension 20, le contexte sénégalais 20, l’utilité 20 et la clarté 15. Une alerte automatique demande une vérification humaine avant de cocher une hallucination grave.
4. Si une fiche remplie est disponible, remplacer le chemin ci-dessous par celui de la fiche CSV et répéter pour chaque version.

```powershell
python scripts/banc_qualite.py noter .\fiche.csv
```

Le script calcule les moyennes par catégorie. Pour ventiler les résultats **par langue**, relier chaque `id` de la fiche au champ `langue` du jeu de questions. Vérifier les doublons et les identifiants manquants avant la comparaison. Par langue, donner l’effectif noté sur l’effectif attendu, la moyenne des cas notés dans les deux versions, les erreurs graves et un exemple de régression. Sans paire comparable, indiquer « MANQUANT ».

**Exemple** — Pour `langues-5`, vérifier que la réponse comprend la demande d’itinéraire vers Touba, répond en wolof et tient compte du point de départ inconnu. Une mention de Touba seule ne suffit pas à valider la réponse.

**Piège fréquent** — Une ligne incomplète est exclue de la moyenne et empêche de valider l’objectif. Une fiche partielle peut aussi omettre des lignes entières. Vérifier sa couverture avant d’annoncer un résultat global. Le seuil du projet est de 85 sur 100, avec une fiche complète, sans erreur de saisie ni hallucination grave confirmée.

Adaptation française de [llm-evaluation](https://github.com/wshobson/agents/blob/ec7a90c03fcb6a453bf79e14de611b23d04c1c53/plugins/llm-application-dev/skills/llm-evaluation/SKILL.md), sous licence MIT. Attribution dans `.claude/skills/LICENCE-wshobson-agents.txt`.
