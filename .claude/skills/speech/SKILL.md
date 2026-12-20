---
name: speech
description: Préparer une narration ou vérifier la synthèse vocale de Teranga AI, sa prononciation et son comportement en cas d’erreur.
license: Apache-2.0
---

> Adaptation française abrégée de [openai/skills](https://github.com/openai/skills/blob/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/speech/SKILL.md) pour Teranga AI.
> Licence `.claude/skills/LICENCE-apache-2.0.txt`. Les règles de `AGENTS.md` priment.
> Seul le guide est repris. Les commandes et exemples utilisent les outils du projet.

# Synthèse vocale

1. Conserver le texte validé. Définir la langue, le public, la voix disponible, le débit et le format de sortie. Signaler à l’auditeur que la voix est synthétique.
2. Pour le site, consulter `routes/tts.py` et `services/voice_quality.py`. Vérifier les limites de longueur, les langues et le modèle configuré. Garder le texte original distinct des indications de prononciation.
3. Pour plusieurs extraits, maintenir la même voix et un nom de sortie unique par extrait. Commencer par un court échantillon autorisé avant une génération payante en série.
4. Écouter les noms propres, les montants, les transitions et la fin. Modifier une consigne à la fois. Demander une validation linguistique si la prononciation du wolof reste incertaine.
5. Vérifier les chemins de succès et d’erreur avec un fournisseur simulé via `python -m pytest -q tests/test_voice_routes.py tests/test_voice_quality.py`. Indiquer explicitement si aucun audio réel n’a été écouté.
