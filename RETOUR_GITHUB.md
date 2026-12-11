# État des branches GitHub — 11 décembre 2026

Lecture de l’ancien lien `naura84/DermaScan_AI` après `git fetch origin`, avec le compte connecté `benjAttack667`. GitHub redirige désormais ce lien vers le dépôt **privé `dermascan-ece/DermaScan_AI`**. Avant publication P2, deux branches distantes étaient accessibles : `main` (`934dd47`) et `Marie_Bch` (`50e8370`).

La branche [Marie_Bch](https://github.com/dermascan-ece/DermaScan_AI/tree/Marie_Bch) contient 11 fichiers : README initial, `.gitignore`, deux fichiers de dépendances et sept `.gitkeep` pour réserver les dossiers. Aucun module Python applicatif, notebook, test exécutable ou interface n’y est présent. Son commit, attribué à Nauralde Monteiro, date du 26 novembre 2026 et porte le message « Add project structure, requirements and .gitignore ».

Ce socle est utile pour l’organisation initiale et la séparation API/entraînement. Il est **déjà inclus dans `main`** : `Marie_Bch` a zéro commit propre et se situe sept commits derrière `main`. Aucun travail supplémentaire de cette branche n’est donc à fusionner dans P2. Les dépendances de cette ancienne branche n’ont pas été installées ni leur application validée, puisqu’elle n’en contient pas; P2 utilise son propre `pyproject.toml` et `uv.lock`.

Le nom de la branche ne permet pas de déduire à lui seul l’identité du collaborateur. Si un autre travail a été poussé sur un fork, un autre dépôt ou après cette consultation, il n’est pas couvert par ce constat.

## Récupérer le travail P2 autorisé au partage

La branche personnelle créée localement et destinée au partage est **`benji/p2-data-evaluation`**. La publication sur cette branche a été explicitement autorisée dans le chat, en remplacement de la restriction de push du prompt d’audit. Aucune PR ni fusion dans `main` n’est demandée.

Au contrôle initial, l’API GitHub indique `pull: true`, `push: false` pour `benjAttack667`; `git push --dry-run` confirme un refus HTTP 403 « Write access to repository not granted ». Le propriétaire doit donner le rôle Write à ce compte, ou un compte déjà autorisé doit être utilisé. Il ne faut pas confondre l’autorisation donnée dans le chat avec les droits techniques sur GitHub. Les commandes de récupération suivantes s’appliquent après publication effective de la branche.

Depuis un clone existant, après sauvegarde de ses modifications locales :

```bash
git fetch origin
git switch --track origin/benji/p2-data-evaluation
```

Ou depuis un nouveau dossier :

```bash
git clone --branch benji/p2-data-evaluation https://github.com/dermascan-ece/DermaScan_AI.git
```

Le code, les tests, les guides et tout l’historique P2 sont partageables. Les photos, catalogues médicaux individuels, labels test, registres privés, poids et environnements Python restent locaux. Pour travailler sur les données, P2 doit fournir séparément un accès autorisé; cloner cette branche ne télécharge aucun dataset. Lire [P2](docs/p2/README.md), [le protocole de gel](docs/p2/FREEZE_PROTOCOL.md) et [l’intégration P3](docs/p2/INTEGRATION_P3_V06.md).
