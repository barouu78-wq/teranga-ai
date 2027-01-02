---
name: agent-browser
description: Reproduire un parcours utilisateur et mesurer les défauts de mise en page dans Chromium avec les tests Playwright locaux.
license: Apache-2.0
---

> Adaptation française abrégée de [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser/blob/bd5d91b1a0c56ea784a2198fb2e55b228d1c2559/skills/agent-browser/SKILL.md) pour Teranga AI.
> Licence `.claude/skills/LICENCE-apache-2.0.txt`. Les règles de `AGENTS.md` priment.
> Seul le guide est repris. Les commandes et exemples utilisent les outils du projet.

# Vérifier un parcours sur le site local

Cette adaptation utilise Playwright et les fixtures de `tests/e2e/conftest.py`. Elle fonctionne sans le programme agent-browser de Vercel.

1. Définir la page, la langue, le thème, la taille et la dernière action. Utiliser des données fictives. Les appels payants doivent être simulés avant la navigation.
2. Dans le test, ouvrir la page avec `base_url`, attendre le contrôle par son rôle et son nom, agir, puis retrouver les éléments après chaque changement du DOM. Attendre le résultat visible au lieu de choisir un délai fixe.
3. Sur mobile, mesurer les limites du bouton principal et de son conteneur. Vérifier que la largeur du contenu tient dans la largeur visible. Tester le clavier, les messages d’erreur et, pour un voyage enregistré, le rechargement.
4. Lancer le fichier concerné avec `E2E_REQUIRED=1 python -m pytest -q tests/e2e/test_zones_tactiles.py -rs` pour les cibles tactiles, puis la suite avec `E2E_REQUIRED=1 python -m pytest -q tests/e2e -rs`.
5. Indiquer l’étape exacte, le résultat attendu, les mesures et les erreurs du navigateur. Séparer échecs, tests ignorés et tests non lancés. Ne conserver aucune capture contenant des données personnelles.
