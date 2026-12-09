# P2 - Données et évaluation

Ce module est ajouté au dépôt de l’équipe, sur `feat/p2-data-evaluation`. Les dossiers des autres pôles restent disponibles. Les dépendances P2 sont gérées séparément des anciens fichiers requirements.

## Installation Windows et Linux

Installer uv à partir de https://docs.astral.sh/uv/getting-started/installation/, puis, à la racine du dépôt :

```bash
uv sync --frozen --group dev --extra dashboard --extra tracking
uv run dermascan --help
uv run pytest
uv run ruff check .
uv run mypy
```

Python 3.12 est demandé par `.python-version`. uv peut l’installer si nécessaire. Les versions exactes, y compris les extensions optionnelles, sont dans `uv.lock`. Aucun compte payant nécessaire.

## Démonstration complète

```bash
uv run dermascan demo
uv run streamlit run dashboard/app.py
```

Ouvrir `reports/synthetic-demo/evaluation/evaluation.html`. Ce parcours génère 120 images aléatoires, un audit, un découpage, des prédictions synthétiques, une calibration, des IC groupés et un rapport interactif autonome hors ligne. **Aucun de ces chiffres ne mesure M0, M1, M2 ou M3.** Le paramètre `synthetic=true` est présent dans les exports et une bannière apparaît dans le dashboard.

## Données réelles

1. Consulter `configs/datasets.yaml` et [la fiche des données](../donnees.md). Enregistrer la version, les termes et les empreintes des fichiers réellement acquis. Un effectif annoncé n’est pas un effectif exploitable.
2. HAM10000 : acquisition manuelle depuis Dataverse, après vérification des termes. PAD : téléchargement depuis Mendeley. DDI : inscription individuelle, aucune copie commune; clarifier les transformations. ISIC : licence et attribution par image et contrôle des chevauchements. SCIN est optionnel.
3. Garder les images dans `data/raw/` et les métadonnées dans `data/metadata/`, ignorés par Git. Ne pas utiliser un Drive d’équipe pour DDI.

```bash
uv run dermascan data registry
uv run dermascan data prepare ham10000 data/metadata/HAM10000_metadata.csv data/raw/ham10000 data/metadata/ham.parquet
uv run dermascan data validate data/metadata/ham.parquet
uv run dermascan data audit data/metadata/ham.parquet data/raw/ham10000 data/audit/ham
uv run dermascan data deduplicate data/audit/ham/catalogue.parquet data/audit/ham/candidates.json
uv run dermascan data split data/audit/ham/catalogue.parquet data/splits/ham-v1
uv run dermascan data verify-split data/splits/ham-v1
```

Les mêmes adaptateurs sont disponibles pour `pad_ufes_20`, `ddi`, `isic`, `scin`. Les colonnes source sont préservées sous `source_*`. Le schéma de chaque distribution doit être contrôlé : les exports ISIC/SCIN nécessitent les colonnes attendues indiquées dans `ingestion.py`; aucun adaptateur ne devine un schéma inconnu.

Le téléchargement générique (`data download --help`) exige HTTPS, un SHA-256 officiel et `--license-reviewed`. Il reprend avec ETag/If-Range et contrôle l’empreinte finale. Il ne contourne aucun portail. Si la source ne publie pas de SHA-256, utiliser l’acquisition manuelle puis conserver une empreinte calculée localement; celle-ci n’est pas une preuve d’authenticité fournie par la source. `data extract` accepte ZIP après contrôle des chemins, des liens et de la taille décompressée.

## Revue de l’audit

Les images illisibles/manquantes sont conservées dans le rapport. Les signaux automatiques (flou, luminosité, contraste, bordures, exposition) ne prouvent pas la qualité clinique. Cheveux, marqueurs et autres artefacts doivent être revus manuellement. Aucun fichier n’est supprimé. La similarité perceptuelle ne crée pas automatiquement un groupe.

Pour une décision de nettoyage, conserver un fichier local avec `image_id`, `decision`, `reason`, `reviewer`, `date`. Produire ensuite un catalogue explicitement filtré. Ajouter `duplicate_group` pour les doublons perceptuels confirmés et relancer le découpage dans une nouvelle version. Une revue de quelques candidats n’établit pas l’absence de tous les doublons.

Le catalogue d’audit doit être lisible et avoir un SHA-256 pour chaque ligne avant découpage. Patient, lésion, SHA-256 et groupe de doublons confirmé sont réunis transitivement. Les identifiants patient/lésion sont propres à leur dataset; les liens documentés entre datasets doivent être renseignés via `duplicate_group`. Les données externes ne sont jamais découpées en train/validation. Tout chevauchement connu avec les données internes bloque le découpage. Les proportions 70/15/15 sont approximatives au niveau image, car les groupes sont indivisibles. Les classes rares absentes d’un ensemble sont signalées.

## Évaluation réelle et interface P3

Faire approuver par P3 la liste des classes et l’endpoint binaire. Fournir à `data prepare --mapping` un YAML contenant `reviewed_by`, `endpoint` et `labels` (voir CONTRACTS.md). Aucune catégorie médicale ambiguë n’est mappée automatiquement. Un mapping partiel peut servir à l’audit, mais l’évaluation exige des labels valides pour toutes les images du lot explicitement retenu.

Créer un JSON de configuration suivant `EvaluationConfig` dans `src/dermascan/evaluation.py`. La démonstration génère un exemple concret dans `reports/synthetic-demo/config.json`; remplacer toutes les valeurs synthétiques et consigner le choix de l’endpoint.

```bash
uv run dermascan fit data/splits/ham-v1/validation.parquet data/predictions/M1-validation.parquet configs/M1.json data/artifacts/M1-v1.json
uv run dermascan evaluate data/splits/ham-v1/test.parquet data/predictions/M1-test.parquet data/artifacts/M1-v1.json reports/M1/ham-v1 --mlflow-directory mlruns
uv run dermascan calibration reports/M1/ham-v1/metrics.json reports/M1/calibration.json
uv run dermascan fairness reports/M1/ham-v1/metrics.json reports/M1/fairness.json
uv run dermascan report reports/M1/ham-v1/metrics.json reports/M1/report
```

`fit` fixe la température, le seuil à spécificité cible, le seuil à sensibilité cible et le seuil de rejet sur validation. `evaluate` ne refait aucun ajustement sur test. Les IC conditionnent sur ces paramètres fixés; ils n’incluent pas l’incertitude de leur sélection. Les performances sont calculées sur toutes les observations puis sur les acceptées. Une métrique non définie est `null`, jamais remplacée arbitrairement par zéro.

Réévaluer M0/M1/M2/M3 sur les mêmes fichiers de test et le même ordre de classes. La comparaison appariée de fichiers de prédictions utilise `compare --help` et refuse un ensemble d’IDs différent. Elle rapporte les différences d’AUROC, AUPRC et Brier des probabilités brutes, avec bootstrap groupé; ce n’est pas un test de supériorité clinique. Les données externes utilisent l’artefact de validation interne figé; ne pas le recalibrer sur PAD ou DDI avant l’évaluation externe annoncée.

## Robustesse et exploration optionnelle

`robustness --help` génère cinq variantes techniques après validation explicite du protocole et de la licence. DDI est bloqué dans ce module. P3 doit refaire l’inférence sur les variantes, conserver les IDs de référence, puis P2 peut utiliser `compare`. Le module ne prétend pas faire tourner un modèle non livré ni préserver automatiquement une vérité clinique sous transformation.

FiftyOne peut être installé avec `uv sync --extra explorer` pour la revue locale des candidats. L’export des candidats et le catalogue contiennent les informations nécessaires à cette revue; une intégration graphique FiftyOne n’est pas implémentée. Fairlearn, MAPIE, Cleanlab, DuckDB, Hydra et Quarto ne sont pas ajoutés sans besoin démontré : les fonctions actuelles ont une implémentation explicite plus légère. Cela ne remplace pas une procédure conforme ou une expertise clinique.

## Versionnement, confidentialité et Docker

Les manifestes SHA-256 et le refus d’écraser un découpage figé sont actifs. DVC est optionnel : `uv sync --extra versioning`, puis `uv run dvc init`, et `uv run dvc repro` lorsque les entrées de `dvc.yaml` existent. Aucun stockage distant n’est configuré; ne pas lancer de transfert de données sans autorisation et vérification des licences. Le pipeline DVC n’est pas une preuve d’acquisition réelle.

MLflow est local et enregistre uniquement des agrégats, hashes, paramètres et versions. Les fichiers d’erreurs et identités de validation restent locaux. Pour P4/P5, utiliser `performance_public.json` et les figures HTML, pas l’artefact privé de validation. Les fichiers d’audit contiennent des métadonnées et doivent rester dans `data/` ou `reports/`, tous deux ignorés.

```bash
docker build -f Dockerfile.p2 -t dermascan-p2 .
docker run --rm -p 8501:8501 dermascan-p2
```

Sans volume de rapports, le dashboard affiche « Non évalué ». Les commandes Docker et DVC doivent être validées sur la machine cible; elles ne prouvent pas une exécution déjà réalisée.

## Vérification croisée avant résultats officiels

P2-A livre audit/découpage et P2-B vérifie les empreintes, les identités et les exclusions. P2-B produit l’évaluation, puis P2-A recalcule les métriques et P1 relit les limites. P3 documente les données de préentraînement et leurs chevauchements possibles. Aucun résultat clinique n’est considéré validé sans cette revue.
