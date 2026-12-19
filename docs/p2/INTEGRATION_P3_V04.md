> **Version actuelle : P2 0.5.0.** Voir [PROGRESS.md](PROGRESS.md), [REPORT_V05.md](REPORT_V05.md), [FREEZE_PROTOCOL.md](FREEZE_PROTOCOL.md) et [INTEGRATION_P3_V05.md](INTEGRATION_P3_V05.md). Les procédures historiques ci-dessous ne remplacent pas le gel à trois approbations et les contrôles de provenance actuels.

# Data Package P3 — candidat 0.4.0

## Emplacements et contrat

Le catalogue P2 complet est `data/unified/v0.4.0/unified_catalogue.parquet` (13 592 photographies). Il contient des annotations de test et n'est pas le paquet à transmettre aux personnes qui optimisent les modèles. Le paquet dédié est **`data/packages/P3-v0.4.0/`**, sans pixels ni masques. Les références test complètes restent chez P2 dans `data/splits/v0.4.0/allhash_guard_unique/test.parquet`.

Le paquet contient train (7 673), validation (1 161), validation_tuning (589), calibration (572) et test_inputs (1 179); les deux réserves de validation sont disjointes par groupes, seed 43. Le test utilise une liste blanche : image_id, dataset, image_path, image_hash, image_type, split, group_id. Pas de diagnostic ni de JSON source cachant les labels. Les identifiants publics restent recherchables : cette séparation organise le travail sans garantir le secret cryptographique des annotations publiques.

`package_manifest.json` déclare version, empreintes de chaque fichier, SHA de la référence privée test et SHA du manifeste de découpage. `verify_package()` vérifie l'intégrité. `class_mapping.json` conserve les sept codes source dans l'ordre trié : akiec, bcc, bkl, df, mel, nv, vasc. Le mapping vers risque et l'endpoint clinique restent à valider. Les poids `n_train/(7*n_classe)` sont calculés sur train uniquement. Comparer pondération de loss et échantillonnage sur tuning; ne pas les cumuler automatiquement.

**Statut actuel : candidate_not_for_training.** `PhotoDataset` bloque son utilisation pour entraînement/évaluation tant que le protocole n'est pas approuvé. Le paramètre `inspection_only=True` sert au contrôle du chargement, sans entraînement. Le paquet actuel est immuable; après gel approuvé, générer un nouveau répertoire de version. Les deux P2 et P3 doivent vérifier le candidat, les 2 297 images du plus grand groupe provisoire, les classes, exclusions, préentraînement et l'endpoint. Ne pas modifier le manifeste à la main pour contourner ce statut.

## Accès aux photographies et exemple pédagogique

Les chemins HAM sont relatifs à **`data/raw/ham10000/`**, avec les sous-dossiers de la distribution. Pour une autre machine, utiliser la procédure d'acquisition Dataverse déjà implémentée (`dermascan data acquire-public --help`) et contrôler les SHA. Ne pas recopier raw.zip dans le paquet. DDI/PAD ne font pas partie du train. Aucun masque réel ne doit être fourni au modèle photographique lors du test.

L'exemple exécutable est `examples/p3_loader.py`. Il charge un lot train et un lot test aveugle avec PyTorch CPU, vérifie les formes et l'absence de label test; aucun modèle, poids, optimiseur ni métrique. L'environnement facultatif `tools/p3-pytorch/` contient un lock séparé et une source CPU officielle explicite, sans ajouter torch au moteur P2 :

```powershell
uv sync --project tools/p3-pytorch --frozen
tools/p3-pytorch/.venv/Scripts/python examples/p3_loader.py
```

Sur Linux, utiliser `tools/p3-pytorch/.venv/bin/python`. Le test réellement exécuté sous Windows utilise torch 2.15.0+cpu, lots [2,3,450,600]. Le simple passage en float32 CHW /255 est pédagogique; P3 choisit redimensionnement, normalisation et augmentation adaptés au checkpoint puis les fige. Toute augmentation reste dans le groupe de l'original. L'adaptateur est map-style (__len__/__getitem__), directement utilisable par DataLoader; un adaptateur Hugging Face supplémentaire n'apporterait pas de valeur à ce contrat local et n'est pas ajouté.

## Optimisation, calibration et évaluation indépendante

Après approbation : train pour apprendre, tuning pour architecture/hyperparamètres, calibration pour température et seuils/rejet, test une fois pour le bilan. Les deux réserves validation ne partagent aucun groupe connu. En cas de sélection répétée de méthodes de calibration, prévoir une validation imbriquée ou une réserve supplémentaire; ne pas ajuster sur test.

P3 fournit des probabilités par ID via `dermascan.p3_export.export_predictions(reference, image_root, predict_batch, classes, output, batch_size=32)`. Le callback reçoit des PIL RGB sans EXIF et retourne NumPy [N,C], valeurs finies dans [0,1] et somme 1. Pour PyTorch, utiliser eval() et inference_mode(); P2 ne présume aucun prétraitement. Le fichier Parquet contient image_id et `prob_<classe>`, sans étiquette. L'export fonctionne avec `test_inputs.parquet` sans vérité terrain; IDs/classes/probabilités incohérents sont refusés.

P2 reçoit les prédictions, vérifie ID/empreintes et évalue avec sa référence privée. Le contrat JSON public d'agrégats reste `metrics.schema.json`/CONTRACTS.md; les erreurs individuelles et références restent locales. P3 transmet aussi modèle/version, SHA des poids, code de prétraitement, données de préentraînement connues et latence CPU mesurée. Aucune compatibilité ONNX ni limite de trois secondes n'est déduite d'un nom d'architecture.

M0–M3 restent la responsabilité de P3. Aucun P2_SMOKE_TEST_BASELINE n'est entraîné avant l'accord de protocole; les tests du moteur utilisent des fixtures clairement synthétiques.
