---
name: openai-docs
description: Vérifier dans la documentation officielle OpenAI un modèle, un paramètre ou une évolution du SDK utilisé par Teranga AI.
license: Apache-2.0
---

> Adaptation française abrégée de [openai/skills](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/openai-docs/SKILL.md) pour Teranga AI.
> Licence `.claude/skills/LICENCE-apache-2.0.txt`. Les règles de `AGENTS.md` priment.
> Seul le guide est repris. Les commandes et exemples utilisent les outils du projet.

# Vérifier une intégration OpenAI

1. Relever la version du SDK dans `requirements.txt`, la route concernée, les paramètres et le modèle déterminé par `services/model_params.py`. Ne jamais afficher de clé ni de contenu privé.
2. Consulter la documentation officielle via les outils OpenAI disponibles ou [le portail développeurs](https://developers.openai.com/api/docs/). Retrouver la référence correspondant à l’opération et le guide de migration pour un changement de modèle. Vérifier les champs obligatoires, les limites, le mode de flux et les erreurs.
3. Comparer les sources à la version installée. Citer les pages utilisées et préciser toute incertitude sur la compatibilité ou la disponibilité. Une annonce seule ne justifie pas un changement du modèle par défaut.
4. Pour une migration demandée, limiter les changements au contrat concerné. Préserver la langue, les quotas, le cache et le fournisseur de secours. Vérifier avec `python -m pytest -q tests/test_model_params.py tests/test_cache_model_fingerprint.py` et les tests de la route modifiée.
