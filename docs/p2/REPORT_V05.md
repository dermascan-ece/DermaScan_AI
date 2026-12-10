# Rapport de stabilisation scientifique P2 0.5.0

Le travail indépendant de P3 consiste à rendre contrôlables les données, décisions, partitions et calculs, pas à produire des scores de modèles absents. Les effectifs et empreintes réels sont conservés; aucune image originale supprimée ou nouvelle annotation démographique créée. Les résultats d'audit ne doivent jamais être présentés comme une validation médicale.

## Résultats et décisions

Le nouveau contrôle SHA confirme 13 592 photographies, 13 571 fichiers uniques, trois sources et zéro doublon exact inter-dataset. HAM n'a pas d'identifiants patients; ISIC 2016 n'a ni patient_id ni lesion_id dans les CSV acquis. PAD et DDI ne peuvent fournir actuellement une évaluation externe officielle : provenance non résolue pour PAD, autorisation individuelle absente pour DDI.

Le graphe conserve toutes les hypothèses visuelles. La grande composante de 2 297 photographies/1 118 identifiants de lésions contient un noyau dense; enlever hypothétiquement ses seuls ponts ne la résoudrait pas. Le rapport GRAPH_V05.md explicite les relations documentées, les étoiles d'identité, articulations et ponts contractés. Zéro suppression automatique et zéro confirmation humaine. Les files historiques, structurelles et inter-datasets sont accessibles dans le dashboard.

| Stratégie | Train | Validation | Test | Exclusions / limites |
|---|---:|---:|---:|---|
| A conservatrice | 7 673 | 1 161 | 1 179 | Population unique conservée, grand groupe provisoire maintenu |
| B après revue réelle | — | — | — | Non générée faute de décisions réellement concordantes |
| C exclusion des groupes ambigus de l'évaluation | 7 673 | 1 149 | 1 172 | 19 photos exclues (17 nv, 2 bkl), risque de sélection |

A reste la proposition sous revue humaine. C n'est pas retenue parce que de meilleurs scores seraient attendus; aucun modèle n'a servi au choix. Les classes rares du test A sont df=8, vasc=11, akiec=43; leurs limites statistiques doivent être exposées. Les 953 IDs de lésions du test A ne prouvent pas 953 patients indépendants. Les ratios sont une conséquence des contraintes, pas une cible artificiellement imposée.

Les anciens chemins de CLI officiels sans manifeste ont été fermés. L'évaluation contrôlée exige un release approuvé, un paquet cohérent, des références exactement inscrites et des prédictions dont modèle, poids, prétraitement, classes et données sont liés par hashes. La calibration est effectuée hors test et son artefact est lié à ce contexte. Le gel nécessite deux P2 et P3; les formulaires réels sont tous non approuvés à ce jour.

Les cohortes externes sans IDs disposent d'un mode explicitement descriptif au niveau image. Aucun patient n'est inventé; les IC groupés et le nombre de groupes indépendants sont indisponibles. L'indépendance et le préentraînement doivent encore être revus avant toute interprétation externe. Les annotations de teinte manquantes ne sont jamais déduites des pixels.

La démonstration P2_SMOKE_TEST_BASELINE apprend réellement une tâche artificielle de luminosité à partir de moyennes/écarts-types de pixels et d'une régression logistique. Elle sépare 126/27/27 fixtures synthétiques et vérifie calibration, métriques, MLflow, rapport et dashboard. Elle n'est ni M0 ni une simulation de maladie; aucune photographie médicale ni aucun test médical n'a été utilisé.

## Vérification et portée

Les tests comparent les métriques aux références scikit-learn et traitent classes absentes, probabilités invalides, petits groupes, rejets et contrats de données. Le parcours complet et ses protections sont exécutés sur fixtures. Les contrôles réels portent sur intégrité, graphe, catalogue, provenance et candidats; ils ne constituent pas une validation clinique. Les chiffres de tests/couverture à jour et les dépendances restantes figurent dans PROGRESS.md.

Le modèle d'autorisation DDI, les études SCIN/Fitzpatrick17k, les masques et les conditions sont détaillés dans PROVENANCE_V05.md. Les deux nouvelles figures sont exportées en PNG/SVG/PDF et inspectées. Les graphes individuels/journaux restent privés; les ZIP autorisés contiennent code et preuves agrégées. Pas d'écriture GitHub, pas d'image Docker exécutée, pas de CI distante ou recette humaine inventée.
