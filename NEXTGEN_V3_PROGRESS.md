# DermaScanAI NextGen V3 — état de reprise

## État stable

- Branche de travail : `feat/benji-dermascan-nextgen-v3`.
- Base : `bbd136983f493cc5cd2143921e7924512c5bb363`.
- Sauvegarde récupérable créée avant modification : `DermaScanAI-nextgen-v2-backup.bundle`.
- Les données médicales, les catalogues privés et les secrets restent hors des changements frontend.

## Réalisé et vérifié

- Ajout d'une scène WebGL pédagogique de coupe de peau dans `apps/research-dashboard/src/components/SkinScene.tsx`.
- Ajout des couches sélectionnables Épiderme, Derme et Hypoderme, avec follicules stylisés et fallback GPU.
- Intégration dans le Command Center avec avertissement explicite : illustration générique, hors diagnostic.
- Nouveau traitement visuel du laboratoire pédagogique, responsive et compatible avec les thèmes existants.
- Test de non-régression des sélecteurs de couches.
- Typecheck et 189 tests Vitest réussis avant le dernier test ajouté ; le test ciblé V3 réussit également.
- Build Next.js compile et génère les 10 routes statiques ; le processus de la session doit être interrompu manuellement après la sortie finale dans cet environnement.
- Compatibilité Python 3.10 corrigée via `dermascan.compat.UTC` ; les lanceurs Windows utilisent une ExecutionPolicy explicite et les tests pytest utilisent un répertoire court isolé par processus.
- Suite Python `.venv` : 317 tests réussis après ces corrections ; Ruff et MyPy réussis.
- Archive locale `raw.zip` vérifiée par SHA-256 (7 250 511 955 octets) ; elle reste hors Git et hors des archives de code/preuves.

## Bloqué par l'environnement

- Les serveurs locaux détachés sont terminés avant la connexion Chrome ; la recette navigateur interactive et Lighthouse V3 n'est donc pas encore vérifiée.
- La création dans le Bureau Windows nécessite une permission filesystem non accordée. Les livrables précédents restent dans `Documents\\Codex`.

## Reprise recommandée

1. Lancer `npm run dev -- --port 8580` depuis `apps/research-dashboard` et vérifier la scène dans Chrome.
2. Parcourir les huit espaces en mode sombre et clair, puis tester 390×844 et 1440×900.
3. Relancer `npm run test -- --run`, `npm run typecheck`, `npm run build` et les scénarios Playwright avec un serveur joignable.
4. Capturer uniquement des écrans synthétiques, puis créer le commit V3.
5. Attendre la validation visuelle humaine avant toute publication GitHub.

