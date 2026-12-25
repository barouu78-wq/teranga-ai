---
name: define-goal
description: Transformer une demande de travail long en objectif mesurable avec périmètre, critères de réussite et preuves.
license: Apache-2.0
---

> Adaptation française abrégée de [openai/skills](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/define-goal/SKILL.md) pour Teranga AI.
> Licence `.claude/skills/LICENCE-apache-2.0.txt`. Les règles de `AGENTS.md` priment.
> Seul le guide est repris. Les commandes et exemples utilisent les outils du projet.

# Définir un objectif vérifiable

Utiliser ce guide quand le propriétaire demande un objectif ou quand il faut préciser la réussite d’un travail long. Traiter directement les tâches déjà précises.

1. Identifier le résultat attendu pour l’utilisateur, le périmètre et les contraintes à préserver.
2. Relever l’état initial avec une commande, une mesure ou un exemple reproductible. Pour une performance, préciser aussi le matériel, le nombre d’essais et la statistique. Signaler une mesure absente.
3. Écrire une phrase qui lie le résultat à une preuve et un seuil. Ne pas inventer de cible commerciale. Clarifier seulement les choix qui changent la réussite.
4. Pour un défaut, reproduire l’échec puis vérifier le même cas après correction. Pour une interface, nommer les tailles et variantes à contrôler.
5. Rendre compte de chaque critère avec la preuve obtenue et les points non vérifiés.

Exemple pour Teranga AI — Sur les écrans de 360 et 390 px, avec ou sans fête, le bouton Envoyer reste entièrement visible et la zone tactile atteint 44 px. Le démontrer dans Chromium par les mesures des contrôles et les tests mobiles du dépôt.
