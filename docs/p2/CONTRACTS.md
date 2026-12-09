# Contrats P2 / P3 / P4 / P5

## Métadonnées

Une ligne par image, `image_id` unique global de forme `dataset:source_id`, `dataset`, `image_path` relatif à la racine locale, `original_label` obligatoire. Conserver `patient_id` et `lesion_id` lorsqu’ils sont disponibles. `skin_tone` doit avoir une provenance `skin_tone_source`; absence = null. Une annotation Fitzpatrick n’est pas une mesure de couleur ni une origine ethnique.

`role` vaut `internal` ou `external`. L’audit ajoute SHA-256, hash perceptuel, dimensions, format et indicateurs de qualité. Le découpage ajoute `group_id` et `split` (`train`, `validation`, `test`, `external`). Un identifiant lésion ne garantit pas une indépendance au niveau patient si le patient est inconnu.

Mapping explicite (exemple de structure, **pas une décision médicale de l’équipe**) :

```yaml
reviewed_by: 'nom du relecteur P3 et date'
endpoint: 'definition precise approuvee par P3'
labels:
  source_category:
    standardized_label: approved_category
    risk_label: 1
```

La configuration d’évaluation définit `classes` dans un ordre fixe et `positive_labels`. Une analyse mélanome-vs-reste ne doit pas être présentée comme une analyse toutes malignités. ACK/AKIEC, Bowen, carcinomes in situ et diagnostics SCIN requièrent des décisions documentées. Aucune correspondance incertaine n’est activée dans ce dépôt.

## Prédictions P3

CSV, Parquet ou JSON (tableau de lignes) :

```json
[{"image_id":"synthetic:1","prob_negative":0.2,"prob_positive":0.8}]
```

Une colonne `prob_<classe>` par classe de configuration; probabilités finies dans [0,1], somme 1 à 1e-6 près, aucun ID absent ou supplémentaire. Les labels de référence viennent des manifestes P2, jamais du fichier de prédictions de P3. Les IDs sont alignés explicitement avant calcul. Les tableaux ne doivent pas omettre les rejets ou les erreurs de l’inférence. Un modèle incapable d’émettre une prédiction bloque l’évaluation jusqu’à documentation du problème.

P3 fournit nom/version, classes, prétraitement, empreinte des poids, jeux et conditions de préentraînement, fichiers validation et test séparés. M0/M1/M2/M3 doivent utiliser le même test. P2 ne remplace pas le contrat d’inférence `predict` à définir par P3/P4/P5.

## Export P4/P5

`metrics.schema.json` est le JSON Schema versionné généré par `dermascan export-schema`. `metrics.json` est un rapport local complet; `performance_public.json` retire les IDs d’erreurs. Champs principaux : `schema_version`, `model_version`, `dataset_version`, `endpoint`, `synthetic`, `metrics`, `thresholds`, `calibration`, `rejection_rate`, `confidence_intervals`, `subgroup_metrics`, `limitations`, `evaluation_date`.

Une valeur `null` doit s’afficher « Indéfinie » ou « Données indisponibles ». Un groupe à faible effectif porte `insufficient_sample`. `synthetic=true` impose une mention explicite de démonstration. La sensibilité affichée provient du seuil choisi sur validation; la spécificité réelle mesurée sur test peut être inférieure à la cible.

Les rapports contiennent les effectifs et les IC. Les écarts ne prouvent pas une discrimination causale; présenter la sélection des données, les groupes absents, la prévalence, les types d’image et les limites. Les routes backend et les pages frontend relèvent de P4/P5.
