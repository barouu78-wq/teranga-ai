---
name: frontend-design
description: Concevoir un écran ou un composant Teranga AI en respectant les thèmes, les langues et les contraintes mobiles.
license: Apache-2.0
---

> Adaptation française abrégée de [anthropics/skills](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/frontend-design/SKILL.md) pour Teranga AI.
> Licence `.claude/skills/LICENCE-apache-2.0.txt`. Les règles de `AGENTS.md` priment.
> Seul le guide est repris. Les commandes et exemples utilisent les outils du projet.

# Construire un écran

1. Décrire ce que la personne vient faire et l’action qui termine son parcours. Pour le voyage, distinguer la saisie des dates, la lecture et la modification du séjour.
2. Examiner l’écran voisin. Reprendre ses variables de couleur, ses polices locales et les états des boutons dans `static/site.css` ou `templates/home.html`. Dessiner le premier écran à 360 px et sur ordinateur avant de régler les détails.
3. Choisir un seul point d’attention. Employer des libellés qui annoncent le résultat réel du clic. Prévoir le chargement, le vide, l’erreur et la reprise sans effacer le brouillon.
4. Utiliser des contrôles HTML natifs. Garantir 44 px de zone tactile, le focus visible et le respect de la réduction des animations. Vérifier les sélecteurs communs aux variantes avec et sans fête.
5. Contrôler les deux thèmes et les libellés longs en français, anglais et wolof. Tester le chemin principal au clavier puis dans Chromium avec `agent-browser`. Joindre les dimensions vérifiées et signaler les états non testés.
