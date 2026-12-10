# DermaScanAI Data & Evaluation Engine — P2 0.2.0

Le moteur P2 reprend la branche `feat/p2-data-evaluation`, sans remplacer les pôles P3/P4/P5. **HAM10000 v4.0 a été téléchargé, vérifié et audité : 10 015 images lisibles, 7 470 lésions, deux groupes de doublons exacts.** Le découpage réel reste candidat : des similarités inter-partitions demandent une décision de l’équipe. Aucun résultat de modèle officiel n’est disponible.

Le [bilan d’exécution](PROGRESS.md) et la [traçabilité des exigences](REQUIREMENTS_TRACEABILITY.md) distinguent preuves réelles, tests synthétiques, fonctionnalités partielles et blocages.

## Installation

Installer [uv](https://docs.astral.sh/uv/getting-started/installation/), puis depuis la racine du dépôt :

```powershell
powershell -File scripts/setup.ps1
uv run --frozen dermascan --help
uv run --frozen pytest
```

Linux : `sh scripts/setup.sh`. Installation manuelle équivalente :

```bash
uv sync --frozen --group dev --extra acquisition --extra analytics --extra dashboard --extra tracking
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen mypy
```

Python 3.12 et les versions exactes sont figés dans `.python-version` et `uv.lock`. L’installation et les tests ont été exécutés sur Windows, y compris dans un second environnement vierge. Linux et Docker restent à valider sur la machine cible.

## Données réelles et pipeline

Consulter le [catalogue](DATASET_CATALOG.md), les [licences](DATA_LICENSES.md) et le [protocole de qualité](DATA_QUALITY.md). Images, archives, métadonnées et rapports privés sont ignorés par Git.

```bash
uv run --frozen dermascan data acquire ham10000 data/acquired/ham10000 --dry-run
uv run --frozen dermascan data acquire ham10000 data/acquired/ham10000
uv run --frozen dermascan data extract data/acquired/ham10000/HAM10000_images_part_1.zip data/raw/ham10000/part1
uv run --frozen dermascan data extract data/acquired/ham10000/HAM10000_images_part_2.zip data/raw/ham10000/part2
uv run --frozen dermascan data prepare ham10000 data/acquired/ham10000/HAM10000_metadata.tab data/raw/ham10000 data/metadata/ham10000-v4.parquet
uv run --frozen dermascan pipeline data/metadata/ham10000-v4.parquet data/raw/ham10000 reports/local-ham-candidate
```

Le `.tab` acquis contient le CSV original Dataverse; le séparateur est détecté. L’acquisition conserve le digest MD5 de la source et calcule un SHA-256 local. Elle ne prétend pas que Dataverse fournit ce SHA-256. Les fichiers complets et conformes ne sont pas téléchargés de nouveau; les extractions vérifient chemins, CRC et empreintes sans modifier les archives.

Avec DVC, installer explicitement l’extension : `powershell -File scripts/setup.ps1 -Versioning` (Linux : `sh scripts/setup.sh --versioning`), puis `powershell -File scripts/run-pipeline.ps1 -Acquire` (Linux : `sh scripts/run-pipeline.sh --acquire`). Le pipeline réel prepare → audit → candidat a été exécuté, puis une seconde exécution a ignoré les trois étapes inchangées. Aucun remote DVC n’est configuré. Consulter la [revue de sécurité](SECURITY_REVIEW.md) avant l’extension DVC : un avis non corrigé affecte sa dépendance diskcache; elle est absente de l’installation par défaut.

**Ne pas approuver le candidat HAM actuel avant revue des similarités.** SHA-256, patient, lésion, groupe de doublons confirmé et parent d’augmentation sont regroupés transitivement. Les identifiants patient sont absents de HAM : ce contrôle ne garantit pas l’indépendance entre patients inconnus. Le registre de décisions conserve exclusion, justification, relecteur et date; aucun original n’est supprimé. Voir `data clean --help`, `data review-candidates --help` et `data approve-split --help`. Un nettoyage impose une nouvelle version candidate; un test utilisé ne doit pas être remanié pour améliorer un score.

## Archive Drive et autres sources

`raw.zip` est identifié auprès de Drive (7 250 511 955 octets), mais n’a **pas** été transféré ni inspecté : limite du connecteur 256 MiB, lien gdown inaccessible et navigateur de tâche non connecté. Son contenu et sa licence restent inconnus. Après téléchargement par votre client Drive authentifié :

```bash
uv run --frozen dermascan data import-drive data/acquired/drive/raw.zip --local-archive CHEMIN_LOCAL_RAW_ZIP
uv run --frozen dermascan data inventory data/acquired/drive/raw.zip reports/audit/drive --verify-crc
```

Le SHA-256 attendu est documenté dans [REPRODUCIBILITY.md](REPRODUCIBILITY.md). L’import préserve l’original et maintient la quarantaine jusqu’à vérification de provenance et des droits. L’inventaire automatisé ne remplace pas la lecture visuelle intégrale des PDF et tableaux.

PAD-UFES-20 : licence vérifiée, téléchargement bloqué par HTTP 403. DDI : autorisation individuelle nécessaire, aucun accord accepté pour un membre. ISIC collection 66 : métadonnées acquises, **100 % des 10 015 IDs recouvrent HAM**, donc aucune validation externe indépendante. Les adaptateurs PAD/DDI sont testés sur fixtures, pas sur leurs distributions réelles. SCIN/ISIC nécessitent la validation du schéma et des droits; aucune provenance n’est déduite d’un nom de dossier.

## Évaluation et échanges avec l’équipe

P3 doit approuver les classes, l’endpoint binaire, le mapping médical, les exclusions et la provenance du préentraînement. Aucun label de risque réel n’a été inventé. Consulter [CONTRACTS.md](CONTRACTS.md), [INTEGRATION_P3.md](INTEGRATION_P3.md), [INTEGRATION_P4.md](INTEGRATION_P4.md) et [INTEGRATION_P5.md](INTEGRATION_P5.md).

```bash
uv run --frozen dermascan fit data/splits/APPROVED/validation.parquet data/predictions/M1-validation.parquet configs/M1.json data/artifacts/M1-v1.json
uv run --frozen dermascan evaluate data/splits/APPROVED/test.parquet data/predictions/M1-test.parquet data/artifacts/M1-v1.json reports/M1/ham-v1 --mlflow-directory mlruns
```

Créer la configuration selon `EvaluationConfig`. `fit` apprend température, seuils et rejet sur validation; `evaluate` conserve ces paramètres sur test/externe. Les manifestes voisins sont vérifiés et les candidats refusés. Les IC groupés conditionnent sur les paramètres de validation; les métriques indéfinies restent null. Voir le [protocole d’évaluation](EVALUATION_PROTOCOL.md) et le [protocole d’équité](FAIRNESS_PROTOCOL.md). HAM n’a aucune annotation de phototype : aucune performance par phototype n’y est revendiquée.

Les exports P4/P5 contiennent des agrégats autorisés; les listes d’erreurs et identités restent locales. Les expériences MLflow sont locales. Le run réel existant porte sur l’audit de données, pas sur des performances de modèles. Le module de robustesse crée des variantes pour ré-inférence P3 après revue des droits; DDI y est bloqué.

## Dashboard et démonstration

```bash
uv run --frozen streamlit run dashboard/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
uv run --frozen dermascan demo
```

Ouvrir `http://127.0.0.1:8501`. Les 12 vues disposent d’un espace réel et d’un espace synthétique explicites. Les vues de données fonctionnent avant la livraison des modèles; les vues de modèles affichent « Non évalué » si aucune preuve correspondante n’existe. Le visualiseur local de paires ne valide ni supprime automatiquement les quasi-doublons.

La démo produit 120 images aléatoires et des prédictions artificielles dans `reports/synthetic-demo`. **Ses scores ne mesurent aucun M0–M3 officiel.** Les tests AppTest couvrent les 12 vues et l’isolation des espaces. La vérification visuelle par le navigateur distant a été bloquée par l’accès à localhost; aucune capture validée n’est annoncée.

## Vérification et intégration

```bash
uv run --frozen pytest --cov=dermascan --cov-report=term-missing
uv run --frozen pytest tests/real
```

Les quatre tests réels ne téléchargent rien et sont ignorés si l’acquisition autorisée manque. Le workflow GitHub Actions Windows/Linux est fourni; aucune CI distante n’a été exécutée. Docker est configuré mais non construit ici (moteur indisponible). Pour un usage local, publier le port Docker uniquement sur `127.0.0.1`.

Les droits GitHub étaient READ lors de la vérification initiale; la dernière vérification renvoie une erreur d’authentification. Aucun push, ticket distant, PR ou merge n’a été réalisé. Le ZIP et le patch livrés couvrent les changements depuis `934dd47`, sans datasets. Les [tickets locaux](TICKETS.md) décrivent les validations encore requises par les deux P2 et P1. DermaScanAI reste un prototype académique.
