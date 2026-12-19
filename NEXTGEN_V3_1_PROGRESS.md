# DermaScanAI NextGen 3.1 — état de reprise

## Référence de travail

- Branche : `feat/benji-dermascan-nextgen-v3`
- Commit de départ : `22bd872`
- Données médicales et `raw.zip` : non modifiées et hors livraison frontend.
- Publication GitHub : non effectuée, en attente de validation visuelle humaine.

## Réalisé dans ce cycle

- Écart de tests documenté : les quatre fichiers historiques cités par la mission 3.1 ne figurent dans aucun commit accessible ; aucune suppression n'est présente dans la branche V3. Six tests de régression de l'état visuel ont été ajoutés : la suite passe de 189 à 195 tests.
- Pipeline rendu inspectable : sélection d'une étape, état réel, preuve/empreinte, dépendance précédente et condition de blocage. Les statuts proviennent toujours de l'API et aucune progression n'est fabriquée.
- SkinScene renforcée : géométrie arrondie, cellules et réseau vasculaire illustratifs, qualité Éco/Standard/Détaillée, réinitialisation, plein écran, structures sélectionnables et légende pédagogique.
- Les sept espaces non-accueil disposent maintenant d'une introduction orientée usage et de métadonnées adaptées : provenance, hypothèses, revue, masques, évaluation, pipeline et preuves.
- `safeRatio` empêche les largeurs de progression invalides en cas de valeurs manquantes ou non finies.
- Lanceur supervisé `scripts/start-nextgen-dashboard.mjs` : démarrage possédé, sondage HTTP limité, arrêt propre et URL locale annoncée. Il ne modifie pas la stratégie de sécurité Windows.

## Vérifications exécutées

- `npm run typecheck` : réussi.
- `npm run build` : réussi, 10 routes statiques.
- Vitest : **11 fichiers, 195 tests réussis**. Le runner reste ouvert quelques secondes après le résumé dans cet environnement ; le résumé a été capturé avant interruption contrôlée.
- Ruff : réussi.
- MyPy : réussi, 50 modules.
- `node --check scripts/start-nextgen-dashboard.mjs` : réussi.
- `git diff --check` : réussi.

## Non vérifié ou bloqué

- La recette interactive multi-navigateurs, Lighthouse, WebKit/Firefox et les captures 3.1 exigent un serveur local persistant dans la session Windows. Les processus détachés de l'environnement de travail sont arrêtés ou isolés avant que le navigateur intégré puisse les joindre.
- Les scores de performance (LCP, CLS, FPS, heap) ne sont pas annoncés sans mesure réelle.
- Les données réelles, prédictions officielles, seuils, signatures, décisions humaines et protections P2/P3 n'ont pas été modifiés.

## Reprise locale

Depuis `apps/research-dashboard` :

```powershell
npm run serve:supervised
```

Le lanceur attend une réponse HTTP avant d'annoncer `http://127.0.0.1:8580/`. Pour un autre port : `$env:DERMASCAN_PORT=8581; npm run serve:supervised`.
