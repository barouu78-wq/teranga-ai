---
name: python-performance-optimization
description: À utiliser quand le chat Flask ralentit, tarde à afficher le premier mot ou semble garder des pièces jointes en mémoire après la réponse.
---

# Mesurer le coût d’une demande de chat

Choisir une seule question mesurable avant de modifier le code. Pour le chargement visuel de l’accueil, utiliser la compétence `performance`. Pour le serveur, comparer deux versions avec les mêmes données fictives, le même environnement et le même nombre de demandes simultanées.

| Symptôme | Première vérification | Ce qu’on peut conclure |
|---|---|---|
| Le texte tarde à apparaître | Comparer `premier_mot_ms`, `contexte_ms` et `recherche_ms` sur les mêmes routes | Où chercher le délai côté serveur |
| La fin de la réponse tarde | Comparer `total_ms` et `fournisseur_ms` à modèle et mode identiques | Quelle partie du traitement mérite un examen |
| La mémoire augmente après un PDF | Rejouer le test de libération, puis comparer les allocations avec `tracemalloc` | Quels objets Python restent référencés ou continuent de s’accumuler |

## Lire la latence

Depuis la racine, dans PowerShell, utiliser un extrait local de mesures sans questions, documents ni identifiants. Remplacer le nom de fichier par celui de l’extrait disponible.

```powershell
Get-Content -LiteralPath .\latence.txt | python scripts/lire_latence.py --garder mode=flux
```

Le script sépare les réponses prêtes, les accès au cache et les appels au modèle. Comparer les mêmes groupes avant et après. Relever l’effectif, la médiane, le p95 et les statuts. Par défaut, seuls les succès entrent dans les temps. Vérifier les abandons et les erreurs avant de conclure à un gain. Un p95 sur quelques demandes reste fragile. Voir [la méthode de mesure](../../../docs/MESURE-LATENCE.md).

Si le temps de préparation domine, utiliser `cProfile` sur une reproduction locale avec fournisseur simulé. Classer les fonctions par temps cumulé, modifier une seule cause plausible, puis refaire la mesure sans profileur. Les durées de phases peuvent se recouvrir.

## Exemple de contrôle après une pièce jointe

Avec les dépendances de développement et la configuration de test du projet, exécuter depuis la racine.

```powershell
python -m pytest -q tests/test_chat_stream_enrichment.py -k "ne_retient_pas_la_piece_jointe or plan_est_calcule_une_fois"
```

Le premier test retire les références de la demande et vérifie par référence faible que le bloc fictif peut être libéré. Le second vérifie la réutilisation du calcul dans une même demande. Pour un problème intermittent, laisser les tâches en cours finir avant chaque relevé et répéter avec des lots de taille croissante.

**Piège fréquent** — Un objet libéré ne garantit pas que le système récupère immédiatement la mémoire du processus. Donner séparément le nombre de blocs encore accessibles, les allocations Python et la mémoire résidente si elle a été mesurée. Marquer toute mesure indisponible « MANQUANT ». Ne jamais conserver les demandes complètes dans un cache partagé pour accélérer ce calcul.

Adaptation française de [python-performance-optimization](https://github.com/wshobson/agents/blob/ec7a90c03fcb6a453bf79e14de611b23d04c1c53/plugins/python-development/skills/python-performance-optimization/SKILL.md), sous licence MIT. Attribution dans `.claude/skills/LICENCE-wshobson-agents.txt`. Les règles du projet dans `AGENTS.md` s’appliquent.
