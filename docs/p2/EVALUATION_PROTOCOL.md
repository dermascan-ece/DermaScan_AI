# Protocole d’évaluation

Version 0.3, 10 décembre 2026. Aucune performance réelle M0–M3 n’a encore été calculée.

## Avant entraînement

L’équipe approuve la provenance/licence, les exclusions, les liens d’augmentation et les doublons confirmés. HAM10000 v4 dispose d’un découpage **candidat** : 7 078 / 1 474 / 1 463 images, groupées sur 7 470 lésions. Les patients sont inconnus; l’indépendance au niveau patient n’est pas démontrée. Les candidats de similarité doivent être revus, notamment ceux traversant les partitions.

`data split` ne fige pas un test réel. Le gel actuel exige le protocole complet et trois approbations distinctes P2-A/P2-B/P3, via `data prepare-freeze` puis `data freeze-test`; `approve-split` historique est désactivé pour ce gel. Suivre [la procédure actuelle](FREEZE_PROTOCOL.md), notamment les paramètres statistiques signés et l’inventaire complet des sources de paires. Aucun fichier de vraie approbation n’est fourni ni inventé. Les anciens splits de démonstration restent synthétiques; les effectifs historiques 0.3 ci-dessus ne remplacent pas le [suivi courant](PROGRESS.md).

Les distributions sont approximativement 70/15/15 : les groupes sont indivisibles. Les classes rares absentes d’un ensemble sont signalées. Aucun test déjà utilisé ne doit être redécoupé sans analyser les conséquences; le candidat actuel n’a servi à aucun entraînement officiel.

## Endpoint et modèles

Définir avec P3 les classes, leur ordre, les labels positifs et les exclusions. Mélanome-vs-reste et malignité-vs-bénignité sont deux endpoints différents. Les étiquettes `akiec`, ACK, Bowen/in situ ou les catégories cliniques SCIN ne sont pas déclarées équivalentes par le code. Toute décision figure dans un mapping avec `reviewed_by` et `endpoint`; les annotations originales sont conservées dans `source_metadata_json`.

M0/M1/M2/M3 sont évalués sur les mêmes références et IDs. Le moteur refuse les prédictions absentes, supplémentaires, dupliquées, non finies ou dont les probabilités ne somment pas à 1. La vérité vient des manifestes P2, jamais du fichier de prédictions.

Politique numérique commune à l’alignement, aux métriques et à la calibration : chaque entrée doit être finie dans `[0,1]`, sans tolérance sur les entrées; la somme de ligne est admise uniquement à `atol=1e-6`, `rtol=0`, puis la ligne est divisée par sa somme. La matrice originale n’est pas modifiée. Les seuls dépassements d’arrondi lors de la somme des classes positives après cette validation sont ramenés à 1; les scores binaires fournis directement restent stricts. Ainsi `[0, 0.5000002, 0.5000002]` devient `[0, 0.5, 0.5]`, et son score binaire vaut 1. Les lignes avec valeurs négatives, supérieures à 1, NaN/Inf ou somme hors tolérance sont rejetées, jamais corrigées par clipping. Cette convention est distincte du clipping utilisé dans le logarithme de la NLL.

## Validation puis test

`fit` utilise exclusivement `split=validation`. La température (scalaire), les deux seuils opérationnels et le seuil de rejet sont sélectionnés sur validation. `evaluate` applique l’artefact sans l’ajuster et refuse les chevauchements connus avec validation. Le fichier d’artefact est empreinté. Si le manifeste du split accompagne les références, son intégrité et son approbation sont vérifiées.

La sensibilité annoncée « à spécificité cible 90 % » est celle du seuil sélectionné sur validation. La spécificité réellement observée sur test est également publiée et peut être inférieure à 90 %. Les courbes ROC/PR du test sont descriptives : elles ne servent pas à modifier le seuil.

L’AUPRC implémentée est l’Average Precision de scikit-learn, pas l’intégrale trapézoïdale d’une courbe PR interpolée. L’ECE est top-label, à 10 intervalles de largeur égale; elle dépend du binning et n’est pas une garantie de calibration individuelle. Brier binaire et Brier multiclasse sont nommés séparément. Les classes absentes donnent des AUC null; les dénominateurs nuls ne sont pas remplacés par zéro. Le nombre de classes contribuant au macro-F1 est publié.

## Incertitude statistique

Bootstrap percentile à 95 %, reproductible, groupé sur les composantes patient/lésion/doublons confirmés. Les images d’un même groupe sont rééchantillonnées ensemble, avec leurs multiplicités. Les seuils/calibration restent fixes : les IC ne propagent pas l’incertitude de leur ajustement.

Il faut au moins deux groupes et au moins 20 réplicats valides, représentant au moins 80 % des tirages demandés, sinon les bornes restent null. Ce seuil de 80 % est une règle conservatrice de restitution, pas un théorème de couverture. Toujours consulter effectifs, groupes et fraction de réplicats valides. Préférer au moins 1 000 tirages dans les rapports finaux; les petits tests CI emploient 30–50 tirages.

Les comparaisons entre modèles réutilisent les mêmes tirages de groupes et les mêmes observations. Les différences sont `droite - gauche`; un Brier plus faible est meilleur. Aucun p-value ou « significativité » n’est inventé. McNemar suppose des observations appariées indépendantes et DeLong classique ignore la dépendance patient; ils ne sont pas appliqués aveuglément à des images corrélées. Le bootstrap groupé constitue la méthode implémentée.

## Rejet, externe et limites

Publier les résultats complets, la couverture/rejet et les résultats conditionnels sur les acceptés. Toutes les égalités de confiance sont traitées ensemble. Le risque empirique choisi sur validation ne garantit pas un risque futur. Les IC du rejet, du risque conditionnel et de l’ECE sont également produits.

PAD et DDI restent externes; pas de recalibration sur leurs tests avant l’évaluation annoncée. ISIC collection 66 est exclue comme externe indépendant : 10 015 IDs communs avec HAM, effectivement mesurés. Un modèle fondation peut avoir vu des données proches : P3 doit documenter le préentraînement; les hashes ne prouvent pas l’absence de chevauchements inconnus.


## Précisions 0.3.0

Les relations split_constraint_group sont provisoires et conservatrices, distinctes des doublons confirmés. Elles retirent les traversées pHash du candidat HAM, mais pas tous les dHash ni les inconnus patient. Le gel nécessite toujours la revue du protocole par deux P2. Les données PAD miroir et les masques sont en quarantaine. Trois paires exactes ISIC 2016 traversent les anciennes partitions source; aucune indépendance externe n’est déduite d’un nom train/test.

La NLL utilise le logarithme naturel, avec plancher np.finfo(float64).eps et borne supérieure 1; une probabilité exactement 1 contribue zéro. Les comparaisons scikit-learn couvrent aussi les probabilités 0/1 et les classes déséquilibrées. Ce choix numérique est distinct d’une démonstration de calibration clinique.

## Contrôles supplémentaires 0.5.0

Toute évaluation officielle passe par evaluate-model avec release gelé, paquet approuvé et sidecars P3. Les références calibration/test sont choisies parmi les fichiers inscrits et vérifiées contre leur source; déplacer un Parquet ne contourne pas cette protection. compare en mode réel requiert le test exact, --release, --package et les versions explicites des deux modèles. Le modèle, poids, prétraitement, version de données et calibration sont liés par empreintes. L'ancien mode CLI fit/evaluate est réservé aux démonstrations synthétiques explicites.

Pour une cohorte external sans patient_id/lesion_id fiable, external_identity_policy="image_descriptive" autorise seulement les métriques descriptives au niveau image. Aucun identifiant patient n'est construit; provenance.independent_groups=null, IC groupés indisponibles et limitation explicite. Le mode par défaut refuse ces données, et cette option ne permet pas de contourner les exigences d'identité du test interne ou de calibration. Les comparaisons groupées restent refusées sans groupes fiables; aucune significativité patient n'est revendiquée. Un protocole externe approuvé, mapping et contrôle des recouvrements restent nécessaires avant toute interprétation réelle.
