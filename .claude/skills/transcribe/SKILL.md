---
name: transcribe
description: Transcrire un enregistrement autorisé ou vérifier la dictée vocale du site en français, anglais et wolof.
license: Apache-2.0
---

> Adaptation française abrégée de [openai/skills](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/transcribe/SKILL.md) pour Teranga AI.
> Licence `.claude/skills/LICENCE-apache-2.0.txt`. Les règles de `AGENTS.md` priment.
> Seul le guide est repris. Les commandes et exemples utilisent les outils du projet.

# Transcrire un enregistrement

1. Distinguer une dictée courte d’un entretien à plusieurs voix. Identifier la langue, les intervenants attendus, les horodatages et le format souhaité. Vérifier le droit de traiter le fichier avant toute transmission.
2. Pour la dictée du site, lire `routes/stt.py` et `tests/test_stt_format.py`. Vérifier le type audio, la taille et la langue acceptés par la route. Garder les quotas et les messages d’erreur.
3. Pour un traitement distinct, vérifier dans la documentation officielle du fournisseur les formats et les capacités du modèle disponible. Si des étiquettes de locuteur sont nécessaires, choisir une transcription qui les prend en charge. Pour les fichiers longs, contrôler les raccords entre les segments.
4. Relire les noms de lieux, les nombres et les changements de langue à l’écoute. Marquer les passages inaudibles. Livrer le texte dans la langue parlée sauf demande de traduction.
5. Pour une modification du code, simuler le fournisseur puis lancer `python -m pytest -q tests/test_stt_format.py tests/test_voice_routes.py`. Distinguer cette vérification de la qualité mesurée sur un enregistrement réel.
