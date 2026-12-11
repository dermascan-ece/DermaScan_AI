# DermaScanAI Data & Evaluation Engine — P2 0.3.0

La version 0.3.0 reprend le commit `428444c`. L’archive locale a été importée et auditée : **3 sources, 13 592 photographies lisibles, 13 571 fichiers photographiques uniques par SHA-256**. Les 10 015 photos HAM officielles identiques ont été réutilisées sans copie. Masques et fichiers techniques ne sont pas comptés comme photographies.

Voir le [bilan](PROGRESS.md), la [traçabilité](REQUIREMENTS_TRACEABILITY.md), les [licences](DATA_LICENSES.md) et le [protocole](../../EVALUATION_PROTOCOL.md). Aucun modèle officiel n’a été entraîné ou évalué.

## Installation Windows

Installer [uv](https://docs.astral.sh/uv/getting-started/installation/), puis depuis la racine du dépôt :

```powershell
powershell -File scripts/setup.ps1
uv run --frozen dermascan --help
uv run --frozen pytest
```

Linux : `sh scripts/setup.sh`. Windows a été exécuté; les scripts sh sont fournis, mais leur exécution Linux reste non vérifiée. Installation manuelle :

```bash
uv sync --frozen --group dev --extra acquisition --extra analytics --extra dashboard --extra tracking
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen mypy
```

## Archive locale et reprise

Import générique, sans copie de l’archive originale :

```powershell
uv run --frozen dermascan data import-local --archive "C:\Users\USER\Downloads\raw.zip" --output data/raw/drive-v1 --expected-sha256 8add9dd8f2156aedf9b9de1d2b8afd2bdf224b20011df392c48bd6cba0c09f5d --reuse-catalogue reports/real/ham10000-v4/audit/catalogue.parquet --reuse-root data/raw/ham10000
```

Le journal et le manifeste sont dans `data/raw/drive-v1/.p2-import/`. Chaque flux ZIP est vérifié par CRC, taille et SHA-256. Les fichiers terminés sont revalidés lors d’une reprise. Les chemins malveillants, liens, collisions Windows et volumes excessifs sont refusés. Un fichier déjà importé mais modifié provoque une erreur, sans écrasement. La réutilisation d’une photo exige l’identité des octets avec la source explicitement fournie; aucun lien physique ou symbolique n’est créé.

Le workflow complet dépend du catalogue HAM officiel déjà audité :

```powershell
uv run --frozen dermascan data local-phase --archive "C:\Users\USER\Downloads\raw.zip" --pad-metadata data/acquired/pad_ufes_20/metadata-mirror.csv --expected-sha256 8add9dd8f2156aedf9b9de1d2b8afd2bdf224b20011df392c48bd6cba0c09f5d
```

Cette commande importe, harmonise, audite, inspecte les tags EXIF sans lire les coordonnées GPS, écrit les vues uniques et la quarantaine, génère les rapports et propose le candidat HAM conservateur. Elle n’approuve pas le test et n’entraîne aucun modèle. Le paramètre PAD est facultatif; sans métadonnées, les photos PAD restent inconnues et en quarantaine. Le miroir CSV n’est pas livré avec le code : sa provenance et son empreinte sont documentées dans DATA_LICENSES.md. L’ajouter ne lève pas la quarantaine.

## Sorties de cette machine

- `data/unified/v0.3.0/unified_catalogue.parquet` : 13 592 observations, annotations originales conservées.
- `unique_photographs.parquet` : 13 571 fichiers uniques; `reviewed_unique_photographs.parquet` : 11 288 uniques aux droits revus.
- `exact_aliases.parquet` : 21 alias exacts, aucun fichier brut supprimé.
- `quarantine.parquet` : PAD; le fichier avec un tag GPS y reste exclu des usages approuvés.
- `external_test_manifest.parquet` : sources externes séparées; ce fichier ne certifie pas leur indépendance clinique.
- `data/splits/ham-v0.3.0-conservative-candidate/` : 7 078 / 1 474 / 1 463 images. **Candidat non figé.**
- `reports/real/unified-v0.3.0/` : audit, résumé par source, masques, confidentialité, rapport HTML/Markdown, manifeste et revue humaine.

Les 21 paires exactes comprennent HAM 2, ISIC 4, PAD 15. Trois paires ISIC traversent les anciennes partitions officielles. Aucun exact inter-dataset, mais 3 883 candidats inter-datasets restent non confirmés. Le candidat conservateur HAM ne laisse traverser aucune paire pHash signalée; il reste 7 030 candidats dHash seuls. `split_constraint_group` est une précaution de partitionnement, pas une confirmation de même lésion.

## Revue humaine et dashboard

```bash
uv run --frozen streamlit run dashboard/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Ouvrir `http://127.0.0.1:8501`. Les 12 vues existent toujours, avec les données réelles disponibles avant les modèles. Les pages de modèles indiquent « Non évalué ». Les espaces synthétique et réel restent distincts.

La revue autonome est `reports/real/unified-v0.3.0/human_review/review.html` : 113 paires prioritaires de l’ancien candidat, images, labels source, lésions connues, partitions et distances. Elle conserve localement les propositions et exige deux noms distincts pour exporter un JSON. Cet export ne gèle pas le test et ne vaut pas validation clinique. **Ce HTML contient des vignettes médicales : il reste local et n’est dans aucun ZIP de livraison.**

## Évaluation et échanges P3/P4/P5

P3 doit approuver les classes, l’endpoint, les prétraitements, exclusions et chevauchements du préentraînement. Aucun label clinique de risque n’est inventé. `fit` apprend sur validation; `evaluate` conserve température, seuils et rejet sur test/externe. Les manifestes voisins sont vérifiés; les candidats non approuvés sont refusés.

Voir [CONTRACTS.md](../../CONTRACTS.md), [INTEGRATION_P3.md](INTEGRATION_P3.md), [INTEGRATION_P4.md](INTEGRATION_P4.md), [INTEGRATION_P5.md](INTEGRATION_P5.md). `p3_export.export_predictions` prend une fonction d’inférence par lots fournie par P3 et produit le contrat Parquet validé. Les images transmises au callback sont RGB et débarrassées des métadonnées EXIF; le redimensionnement et la normalisation restent explicites dans le callback. Aucun poids PyTorch/ONNX officiel n’est fourni ni chargé.

```bash
uv run --frozen dermascan demo
uv run --frozen pytest tests/real
```

La démo est synthétique. Les tests réels ne téléchargent rien et nécessitent les acquisitions locales autorisées. Le bootstrap est groupé; les métriques indéfinies restent null. La NLL utilise le plancher epsilon float64, vérifié contre scikit-learn, et la spécificité obtenue est publiée avec la sensibilité.

## DVC et sécurité

DVC et diskcache ont été **retirés de l’environnement principal**. Le projet optionnel `tools/dvc` possède son propre lock et environnement. Il est limité au snapshot d’un JSON d’agrégats sans images ni identifiants par image; le pipeline brut 0.2 est archivé dans `docs/p2/archive/`. Les données réelles sont versionnées par SHA-256/manifestes dans le moteur principal.

```powershell
uv sync --project tools/dvc --frozen
uv run --project tools/dvc --frozen dvc repro
```

Consulter [SECURITY_REVIEW.md](SECURITY_REVIEW.md) avant cet outil facultatif. La vulnérabilité diskcache demeure sans correctif officiel annoncé; un environnement virtuel n’est pas un bac à sable de sécurité. Aucun cache inconnu ni remote ne doit être importé. Le dashboard est destiné à une utilisation locale.

## Intégration Git

GitHub n’a pas confirmé WRITE lors de cette phase (REST 404). Aucun push, ticket distant, PR ou merge. Les ZIP/patch versionnés couvrent la base `934dd47` jusqu’au commit livré. Ne pas appliquer le patch cumulatif sur la branche locale déjà mise à jour. Voir le manifeste de livraison pour les SHA-256 et la procédure. Les datasets, catalogues médicaux et HTML à vignettes restent hors Git et hors ZIP.

La [fiche des données](DATASHEET.md) prépare la rédaction scientifique sans prétendre à une conformité formelle TRIPOD+AI/CLAIM. Le [comparatif complémentaire](../../DATASET_COMPARISON.md) sépare effectifs annoncés et réellement acquis.
