# Reproduire les exécutions

Depuis la racine du dépôt, après installation de uv :

```powershell
powershell -File scripts/setup.ps1
powershell -File scripts/run-pipeline.ps1 -Acquire
```

Linux : `sh scripts/setup.sh`, puis `sh scripts/run-pipeline.sh --acquire`. Ces scripts ont une syntaxe multiplateforme prévue; les exécutions locales de cette livraison sont Windows. Aucun changement de profil, de secret ou de partage Drive n’est effectué.

## Données publiques

```bash
uv run dermascan data acquire ham10000 data/acquired/ham10000 --dry-run
uv run dermascan data acquire ham10000 data/acquired/ham10000
uv run dermascan data extract data/acquired/ham10000/HAM10000_images_part_1.zip data/raw/ham10000/part1
uv run dermascan data extract data/acquired/ham10000/HAM10000_images_part_2.zip data/raw/ham10000/part2
uv run dvc repro
```

Le plan sélectionne uniquement les trois fichiers d’entraînement/métadonnées de HAM v4.0, et non les jeux de test supplémentaires présents dans Dataverse. Les téléchargements existants sont vérifiés; les originaux ne sont pas écrasés s’ils divergent. La reprise utilise ETag/If-Range et contrôle le digest final; une partie déjà complète peut être validée sans réseau. Les redirections HTTP non chiffrées sont refusées.

`data acquire pad_ufes_20 data/acquired/pad_ufes_20` utilise le lien et le SHA-256 retournés par l’éditeur. Il a échoué ici sur HTTP 403. Un navigateur/client autorisé peut être nécessaire sur la machine de l’utilisateur. Ne pas remplacer la source par un miroir non vérifié.

## Archive Drive

Le connecteur authentifié connaît raw.zip, mais limite le transfert à 256 MiB. Le fichier fait 7 250 511 955 octets. gdown n’obtient pas de lien public, et le navigateur de tâche demande une connexion. Aucun accès n’a été élargi.

Après téléchargement avec votre client Drive authentifié :

```bash
uv run dermascan data import-drive data/acquired/drive/raw.zip --local-archive CHEMIN_LOCAL_RAW_ZIP
uv run dermascan data inventory data/acquired/drive/raw.zip reports/audit/drive --verify-crc
```

SHA-256 attendu retourné par Drive : `8add9dd8f2156aedf9b9de1d2b8afd2bdf224b20011df392c48bd6cba0c09f5d`.

L’import garde l’original, vérifie taille/digest et marque la quarantaine logique. L’inventaire inspecte les noms avant extraction; il ne déduit ni source ni droits depuis un dossier nommé HAM/ISIC. Les petits CSV/JSON/XLSX et textes PDF sont inspectés; les scans et tableaux PDF demandent une vérification visuelle complémentaire. Les documents au-delà de 20 Mo ne sont pas présentés comme intégralement analysés par l’inventaire automatique.

## Tests et vérifications

```bash
uv run pytest --cov=dermascan --cov-report=term-missing
uv run pytest tests/real
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run dermascan benchmark reports/real/ham10000-v4/audit/catalogue.parquet reports/benchmarks/metadata_queries.json
uv run streamlit run dashboard/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Les tests `tests/real` ne téléchargent rien et restent séparés de la CI synthétique. Ils vérifient les empreintes des acquisitions, le catalogue, les contraintes connues et le recouvrement ISIC. Les résultats de cette machine sont détaillés dans PROGRESS.md et les XML JUnit locaux.

Un second environnement vierge a été créé sous work/clean-p2-env, synchronisé depuis le lock avec acquisition/analytics/dashboard/tracking; son import et sa CLI ont été vérifiés. Les dépendances DVC restent optionnelles et ont leur audit séparé. Les chronométrages ne sont pas des promesses de débit universel; les allocations tracemalloc ne sont pas la RAM native totale.

Le benchmark contrôlé du cache est disponible par `dermascan benchmark-audit METADATA.parquet RACINE_IMAGES NOUVEAU_DOSSIER --rows 1000`. Il exige un nouveau dossier, vérifie les empreintes du code avant/après et l’égalité des catalogues. Les temps exploratoires issus de deux versions différentes ne sont pas utilisés pour établir un gain.

DVC est facultatif : installer avec `scripts/setup.ps1 -Versioning` ou `sh scripts/setup.sh --versioning` avant les commandes dvc. L’installation par défaut omet cette extension et son risque diskcache documenté. Le second environnement propre a exécuté 93 tests puis quatre contrôles réels; voir PROGRESS.md.

La tentative de contrôle syntaxique Bash a échoué avant lecture des scripts à cause des permissions du bac à sable Windows (0xC0000022). Les scripts PowerShell ont passé leur parseur; les scripts sh restent à vérifier sur Linux.
