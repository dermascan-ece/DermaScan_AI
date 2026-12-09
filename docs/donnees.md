# Jeux de données - vérification P2 du 9 décembre 2026

Les effectifs sont ceux annoncés par les sources, **pas des effectifs audités localement**. Aucun jeu médical n’est inclus dans Git. Voir `configs/datasets.yaml` et [le guide P2](p2/README.md).

| Jeu | Usage | Licence et accès | Effectif nominal | Teinte de peau |
|---|---|---|---|---|
| HAM10000 | train / validation / test groupé | CC BY-NC 4.0 signalée dans la fiche initiale; confirmation sur la version acquise nécessaire, API officielle bloquée (403) | 10 015 (distribution de référence) | Pas de phototype dans les métadonnées standard utilisées par l’adaptateur |
| PAD-UFES-20 v1 | externe, smartphone | CC BY 4.0 vérifiée sur Mendeley; attribution | 2 298 images, 1 373 patients, 1 641 lésions | Fitzpatrick fourni; conserver le champ source `fitspatrick` |
| DDI | externe et phototypes | Accord Stanford de recherche non commerciale; inscription individuelle; pas de redistribution ni de lien partagé | 656 images, 570 patients | Annotations expertes; provenance à conserver |
| Archive ISIC | externe si indépendance démontrée | Licence et attribution par image : CC0, CC BY ou CC BY-NC | Variable selon collection/version; l’ancien nombre 1 279 ne décrit pas l’archive | Disponibilité variable |
| SCIN (optionnel) | exploration sous réserve de compatibilité des labels | SCIN Data Use License spécifique | À relever sur la version sélectionnée | Annotations estimées ou déclarées à distinguer |

## Sources officielles consultées

- HAM10000 : https://doi.org/10.7910/DVN/DBW86T ; page Dataverse et API non exploitables lors de la vérification. La licence reste explicitement non confirmée pour une acquisition automatisée.
- PAD : https://data.mendeley.com/datasets/zr7vgbcyr2/1 (licence et description accessibles; API de fichiers bloquée par 403).
- DDI : https://ddi-dataset.github.io/ (description et accord de recherche).
- ISIC : https://www.isic-archive.com/blank-1 et https://www.isic-archive.com/terms-conditions (licence par image).
- SCIN : https://github.com/google-research-datasets/scin et son fichier LICENSE.

## Conditions de travail

Conserver source, version, date d’acquisition, preuve des termes, empreinte du fichier, taille et statut de validation dans les manifestes locaux. Le téléchargement effectif dépend des accès et de la sélection du sous-ensemble. Les dates initiales ambiguës ou invalides ont été retirées plutôt que corrigées par supposition.

Chaque utilisateur DDI doit s’enregistrer; aucun Drive commun d’images ou lien partagé. L’accord contient une restriction sur les dérivés : toute transformation, même pour l’évaluation, doit être clarifiée avant usage. Le module de robustesse bloque donc DDI. Ne pas déduire une autorisation à partir d’un exemple de code.

Contrôler les chevauchements HAM10000/ISIC avec les IDs, SHA-256 et candidats perceptuels revus. Documenter aussi les chevauchements avec le préentraînement des modèles P3. Aucune licence ou indépendance des poids PanDerm n’est validée par cette fiche.
