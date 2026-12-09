# Suivi P2 - 9 décembre 2026

## Livré et testé localement

- Dépôt identifié : `naura84/DermaScan_AI` redirige vers `dermascan-ece/DermaScan_AI`; base `934dd47`. Existant, branches et historique examinés. Branche locale `feat/p2-data-evaluation`.
- Environnement Python 3.12.14, pyproject, lock uv résolu, Ruff, MyPy, pre-commit et workflow GitHub Actions Windows/Linux.
- Registre de 5 sources avec licences vérifiées ou explicitement à confirmer; fiche corrigée pour ne pas inventer les phototypes HAM ou un effectif global ISIC.
- Ingestion CSV et conservation des annotations source; schéma commun Pydantic/Pandera; mapping médical explicite et documenté requis.
- Téléchargement HTTPS à checksum obligatoire, reprise ETag/If-Range, limites de volume; extraction ZIP avec prévention des sorties de dossier et des liens symboliques.
- Audit SHA-256, lecture/corruption/fichiers manquants, dimensions, format, flou/luminosité/contraste/exposition/bordures; distributions, effectifs par identité et statistiques numériques.
- Doublons exacts et candidats perceptuels par BK-tree; aucune suppression ni validation clinique automatique.
- Découpage groupé transitif patient/lésion/SHA-256/doublons confirmés; pas de fuite connue entre ensembles; données externes séparées; manifeste figé, empreintes et refus d’écrasement. Vérification automatique du manifeste lors de fit/evaluate si présent à côté des références.
- Contrat de prédictions strict avec alignement 1:1 des IDs; CSV/Parquet/JSON.
- Métriques binaires et multiclasse, AUC par classe, AUPRC, confusion, MCC, Brier; métriques indéfinies à null. Seuils choisis à spécificité/sensibilité cibles sur validation.
- Temperature scaling sur validation, calibration avant/après, ECE top-label, NLL, fiabilité; sélection empirique de rejet avec traitement des égalités; couverture et risque des acceptés, résultats complets conservés.
- Bootstrap groupé reproductible, IC 95 % par groupe; comparaison appariée AUROC/AUPRC/Brier sur les mêmes observations. Seuils non réestimés au bootstrap.
- Sous-groupes dataset/type d’image/phototype annoté, effectifs et groupes indépendants, écarts absolus descriptifs, signalement des effectifs insuffisants.
- Variantes techniques de robustesse et manifeste; DDI bloqué pour les transformations. Inférence sur ces variantes à faire par P3.
- MLflow local d’agrégats et provenance, sans images ni IDs d’erreurs dans les artefacts suivis.
- Rapports Markdown/HTML autonomes hors ligne; figures calibration, risque-couverture, confusion, ROC/PR et sous-groupes lorsqu’annotés; export agrégé P4/P5 et JSON Schema.
- Dashboard Streamlit avec 9 vues, bannière synthétique et état « Non évalué »; chaque vue testée via AppTest.

## Vérifications réellement exécutées

| Vérification | Résultat |
|---|---|
| Suite pytest complète | **52 réussis**, aucun échec, 33,09 s |
| Couverture du package | **93 %**; évaluation 95 %, découpage 91 %, ingestion 95 %, audit 99 %, métriques 99 % |
| Ruff check et format | Réussis |
| MyPy | Réussi, 14 modules |
| Parcours synthétique CLI | Réussi : 120 images aléatoires, audit, splits, validation, évaluation, rapports et JSON |
| Streamlit | 9 vues + état absent, tests locaux réussis |
| MLflow | Run local et vérification de l’exclusion des IDs d’erreurs réussis |
| Docker | CLI disponible, moteur Linux non démarré; construction non exécutée |
| CI distante Windows/Linux | Workflow écrit; non exécuté sur GitHub faute de publication |
| DVC | Extension résolue dans le lock, pipeline fourni; exécution réelle non vérifiée faute des entrées médicales |

Les tests utilisent uniquement des données synthétiques. Le bac à sable empêchait les threads Streamlit : la suite complète a été exécutée hors du bac à sable avec autorisation. Deux erreurs initiales (chemin temporaire long MLflow et chemin AppTest) ont été corrigées; les tests n’ont pas été désactivés.

Le rapport JUnit complet est local dans `reports/verification/pytest.xml`. Les sorties de démo sont ignorées par Git. Ces chiffres de couverture ne prouvent pas la validation clinique du système.

## Blocages et travaux qui restent ouverts

1. **Publication** : le compte Git local `benjAttack667` a le droit READ sur le dépôt de l’équipe. Le connecteur Codex utilise un autre compte, `Francklovve`, sans accès à ce dépôt. Aucun push, ticket distant, PR ou merge effectué. Utiliser le patch fourni ou accorder l’accès d’écriture au compte voulu.
2. **Cahier des charges spécifique** : fichier PDF fourni vide (0 octet). Les deux autres PDF ont été lus; ils concernent les thèmes et le cadrage académique. Les critères spécifiques ne sont pas déclarés vérifiés.
3. **Acquisition réelle** : pas d’images médicales ni de prédictions présentes dans le dépôt. API fichiers Dataverse/Mendeley : 403. HAM nécessite confirmation des termes de la version choisie; DDI exige inscription individuelle et clarification des transformations. Aucun accord n’a été accepté au nom d’un membre.
4. **Décisions P3** : définition clinique du positif, correspondances entre diagnostics, exclusions, prétraitements, provenance et chevauchements du préentraînement à approuver. Aucun mapping médical par défaut.
5. **Évaluation réelle M0-M3/PAD/DDI** : à réaliser après réception des données et des prédictions. Les identifiants patient/lésion sont requis pour les IC groupés; les exports ne les contenant pas nécessitent clarification, pas fabrication d’identités.
6. **Statistiques complémentaires** : IC des sous-groupes implémentés; IC des écarts intergroupes non implémentés. Les écarts ne sont que descriptifs. Platt/isotonique, conformité MAPIE et Cleanlab non implémentés; leur besoin doit être justifié avec P3.
7. **Exploration avancée** : dépendance FiftyOne optionnelle mais pas d’interface dédiée. Revue manuelle des artefacts cliniques, cheveux et marqueurs non automatisée. Robustesse réelle conditionnée à l’adaptateur d’inférence P3.
8. **Recette collective** : second recalcul indépendant, revue des exclusions/doublons, interprétation des biais et rapport académique officiel à faire avec les deux P2 et P1. Aucune prétention de conformité TRIPOD+AI/CLAIM ni de certification.

## Prochaine étape de l’équipe

P2-A acquiert la distribution autorisée et relance prepare/audit; P2-B vérifie les exclusions et le découpage. Les deux approuvent les empreintes avant entraînement P3. P3 exporte les prédictions de validation/test selon CONTRACTS.md. P2-B exécute fit puis evaluate; P2-A recalcule et P1 valide la rédaction. P4/P5 consomment les exports agrégés, sans développer ces pôles dans P2.
