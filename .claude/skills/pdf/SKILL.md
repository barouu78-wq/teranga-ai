---
name: pdf
description: Lire, remplir ou produire un PDF de CV, de lettre ou de voyage et contrôler le rendu de chaque page.
license: Apache-2.0
---

> Adaptation française abrégée de [anthropics/skills](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/pdf/SKILL.md) pour Teranga AI.
> Licence `.claude/skills/LICENCE-apache-2.0.txt`. Les règles de `AGENTS.md` priment.
> Seul le guide est repris. Les commandes et exemples utilisent les outils du projet.

# Travailler avec un PDF

- Déterminer le livrable et conserver l’original. Pour une pièce jointe au chat, respecter `services/fichiers.py` et ses limites. Tester avec un document fictif, sans publier ni journaliser de données personnelles.
- Pour lire un PDF texte, essayer `pdftotext -layout entree.pdf -` sur un exemple non sensible. Si la couche texte manque, vérifier le rendu avant de choisir une reconnaissance de caractères locale. Signaler les passages incertains.
- Pour un formulaire, inventorier noms, types et valeurs des champs avec `pypdf` si disponible. Écrire dans une copie, rouvrir le fichier et comparer les valeurs. Laisser vides les informations inconnues.
- Pour créer un document depuis le site, préférer sa feuille d’impression. Pour un document autonome, utiliser ReportLab si disponible avec une police couvrant tous les caractères.
- Produire les aperçus avec `pdftoppm -png sortie.pdf apercu`. Examiner chaque page, y compris les marges, les accents et les sauts de page. Comparer les dates, montants et coordonnées à la source. Vérifier le texte sélectionnable pour un CV.
