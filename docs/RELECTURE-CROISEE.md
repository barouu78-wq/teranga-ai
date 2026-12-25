# Relecture croisée : Claude relit Codex, Codex relit Claude

Décision du propriétaire du 20 décembre 2026 : chaque PR écrite par un agent est relue par l'autre. Les remarques
arrivent dans la PR, l'auteur corrige, et le propriétaire fusionne quand les deux relectures et les tests sont bons.
Aucun agent n'approuve ni ne fusionne à sa place.

## Les deux sens

| PR écrite par | Relue par | Comment |
|---|---|---|
| Codex (branche `codex/…`) | Claude | `.github/workflows/relecture-claude.yml`, automatiquement |
| Claude (toute autre branche) | Codex | Réglage de Codex sur GitHub (« Code review »), automatiquement |

### Claude relit les PR de Codex

- Part quand une PR `codex/…` est ouverte, ou quand un brouillon est marqué « prête » (Codex ouvre souvent en
  brouillon). Pas à chaque poussée, pour ne payer qu'une relecture par PR.
- Seulement pour une branche de ce dépôt ouverte par le compte propriétaire : jamais pour un fork.
- Claude lit `AGENTS.md`, la méthode `ponytail-review`, le diff et le code relié. Il laisse des commentaires sur les
  lignes, puis un commentaire « Relecture Claude » avec un verdict : « rien à signaler », « à corriger avant
  fusion » ou « remarques mineures ».
- Il ne modifie aucun fichier, n'installe rien et ne lance pas les tests (le CI le fait déjà sur la même PR).
- Pour relancer une relecture après des corrections : écrire `/claude relis cette PR` dans la PR (pont
  `claude-bridge.yml`, voir `docs/claude-github-bridge.md`).

### Codex relit les PR de Claude

- Déjà réglé dans Codex : chaque PR ouverte est relue, et `@codex review` dans un commentaire relance une relecture.
- **Limite constatée le 20 décembre 2026** : la relecture de la PR #801 a échoué, car la limite d'utilisation des
  relectures Codex du compte était atteinte. Tant qu'elle l'est, ce sens ne fonctionne pas. Le propriétaire peut
  attendre la remise à zéro, ou ajouter des crédits dans les réglages de Codex (chatgpt.com, « Code review »).

## Coût

- La relecture de Claude utilise le secret `CLAUDE_CODE_OAUTH_TOKEN` (abonnement) s'il existe, sinon
  `ANTHROPIC_API_KEY`. Le 20 décembre 2026, seul `ANTHROPIC_API_KEY` est configuré : chaque relecture est donc
  facturée à l'usage. Ordre de grandeur relevé sur le pont (même action, voir `docs/claude-github-bridge.md`) :
  0,23 $ pour un run en lecture seule, jusqu'à 1,12 $ pour un run de 20 tours. La relecture est bornée à 15 tours
  et 15 minutes.
- Pour arrêter les relectures de Claude : désactiver le workflow « Relecture Claude des PR de Codex » dans l'onglet
  Actions de GitHub (rien à modifier dans le code).

## Ce qui n'est pas encore vérifié

Aucune exécution réelle au moment de la PR qui ajoute ce workflow : la première PR `codex/…` ouverte après la fusion
sera le premier essai. Vérifier alors dans l'onglet Actions que le run a réussi, et dans la PR que le commentaire
« Relecture Claude » est bien là. Un run « réussi » sans commentaire ne compte pas comme une relecture.
