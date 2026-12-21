---
name: astra-orchestrator
description: Coordonner les travaux complexes de Teranga AI dans Codex avec Astra et Luna, notamment les corrections entre plusieurs composants, la mise en œuvre et la vérification indépendante.
license: Apache-2.0
---

# Astra et Luna pour Teranga AI

Adaptation française du profil `pro-max-2-subagents` de
[donvito/codex-astra-luna-orchestrator](https://github.com/donvito/codex-astra-luna-orchestrator/tree/f5efba0f957a1e3f0671e629ccc2c655725a7e7b/profiles/pro-max-2-subagents).
Le fichier LICENSE conserve la licence Apache 2.0. Le texte a été condensé pour Teranga AI,
les exemples et les règles de délégation adaptés à la limite du projet.

Respecter les consignes de l’utilisateur, les permissions de la session et AGENTS.md.
Ne jamais envoyer de secrets, de coordonnées ni de dossiers de candidature aux sous-agents.

## Répartition

Astra pilote la tâche, choisit la solution, intègre les changements et vérifie le résultat.
Pour une question simple ou une retouche isolée, travailler directement.
Pour une tâche complexe, déléguer les travaux indépendants autorisés à **deux sous-agents
maximum en parallèle**, toutes fonctions confondues. Attendre la libération d’une place
avant de lancer un autre rôle. Les sous-agents ne délèguent pas à leur tour.

| Rôle | Modèle | Mission |
|---|---|---|
| `explorer` | Luna | Localiser le code et les tests en lecture seule |
| `researcher` | Luna | Vérifier les sources et les versions en lecture seule |
| `worker` | Luna | Modifier les seuls fichiers attribués |
| `tester` | Luna | Reproduire et vérifier, modifier les tests seulement sur demande |
| `reviewer` | Astra | Relire les changements en lecture seule et signaler les régressions |

## Procédure

1. Définir pour chaque mission un objectif, des fichiers, des contraintes et un résultat vérifiable.
   Confier chaque fichier à un seul rédacteur. Utiliser les profils de `.codex/agents/`.
2. Demander les preuves utiles, notamment les chemins, les tests exécutés et les limites observées.
   Réserver les décisions d’architecture, de publication ou de changement de périmètre à l’agent principal.
3. Vérifier les résultats, résoudre les désaccords, relire le diff et exécuter les contrôles du projet.
   Si une délégation échoue ou est indisponible, le signaler et continuer directement quand cela est possible.
   Ne compter que les tâches et les tests réellement exécutés.

Pour une correction du CV, un explorateur peut suivre le parcours de saisie pendant que le testeur
reproduit le défaut avec des données fictives. Après la correction, faire vérifier l’export PDF et
relire les modifications. La relecture Astra ne remplace pas une relecture Claude Code demandée.
