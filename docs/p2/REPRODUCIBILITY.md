> **Version actuelle : P2 0.5.0.** Voir [PROGRESS.md](PROGRESS.md), [REPORT_V05.md](REPORT_V05.md), [FREEZE_PROTOCOL.md](FREEZE_PROTOCOL.md) et [INTEGRATION_P3_V05.md](INTEGRATION_P3_V05.md). Les procédures historiques ci-dessous ne remplacent pas le gel à trois approbations et les contrôles de provenance actuels.

> **Situation 0.4.0 :** voir [PROGRESS.md](PROGRESS.md) et [REPORT_V04.md](REPORT_V04.md). Les sections 0.3 ci-dessous décrivent l'historique : les masques sont désormais identifiés et autorisés pour la recherche CC BY-NC 4.0; PAD reste en quarantaine. Candidat actuel : 7 673 / 1 161 / 1 179, non gelé. Paquet P3 et documentation actuelle : [INTEGRATION_P3_V04.md](INTEGRATION_P3_V04.md).

# Reproduction — P2 0.3.0

Depuis la racine du dépôt, après installation de uv :

```powershell
powershell -File scripts/setup.ps1
uv run --frozen dermascan data local-phase --archive "C:\Users\USER\Downloads\raw.zip" --pad-metadata data/acquired/pad_ufes_20/metadata-mirror.csv --expected-sha256 8add9dd8f2156aedf9b9de1d2b8afd2bdf224b20011df392c48bd6cba0c09f5d
uv run --frozen pytest tests/p2 tests/real --cov=dermascan --cov-report=term-missing
uv run --frozen ruff check .
uv run --frozen ruff format --check .
uv run --frozen mypy
uv run --frozen streamlit run dashboard/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

La copie officielle HAM doit déjà être acquise/auditée, car le workflow vérifie les correspondances et la réutilise. Le miroir CSV PAD est une entrée locale facultative, conservée en quarantaine; sa source et son digest sont dans DATA_LICENSES.md. Les données ne sont pas incluses dans les ZIP. Sans archives réelles, les tests synthétiques demeurent exécutables; les tests réels sont ignorés.

Pour un ZIP quelconque : `dermascan data import-local --archive CHEMIN --output NOUVEAU_DOSSIER`. Ne pas appeler le workflow de release spécifique sur un contenu inconnu. Le SHA-256 attendu est facultatif pour un import générique, mais sa valeur observée est toujours calculée et conservée. L’import ne copie pas le ZIP. Les fichiers peuvent être repris; la dernière ligne incomplète du journal est récupérée puis le fichier correspondant revalidé avant adoption. Les corruptions intérieures du journal ou les fichiers différents sont refusés.

Chaque photo est traitée séparément; les masques sont audités hors du catalogue de classification. Les tags EXIF sont inspectés par nom, sans exporter les valeurs GPS. Les décisions de nettoyage exact produisent des vues/alias, jamais des suppressions d’originaux. Le candidat conservateur et le candidat 0.2 restent deux versions distinctes; aucun test utilisé n’a été redécoupé.

DVC est facultatif et séparé : `uv sync --project tools/dvc --frozen`, puis `uv run --project tools/dvc --frozen dvc repro`. Le cache local et les variables DVC_SITE_CACHE_DIR/DVC_GLOBAL_CONFIG_DIR/DVC_SYSTEM_CONFIG_DIR doivent viser des dossiers privés autorisés; désactiver la télémétrie par DVC_NO_ANALYTICS=1 et DVC_STUDIO_OFFLINE=true. Ce pipeline ne reçoit que le JSON d’agrégats. L’avis diskcache reste documenté; ne pas importer de cache inconnu.

Les exécutions de livraison sont Windows. Le parseur PowerShell a validé les scripts; Bash était bloqué par le bac à sable, donc aucun succès Linux n’est annoncé. Docker et le workflow GitHub Actions sont configurés mais non exécutés à distance. Le second environnement propre de la phase 0.2 reste une preuve historique; les tests 0.3 ont leurs propres XML, sans réutiliser artificiellement ses résultats.

Le rapport de reprise réelle et les captures de commandes se trouvent dans reports/verification/. Les rapports HTML de revue de paires contiennent des vignettes médicales et restent locaux. Le code et les preuves agrégées sont empaquetés séparément. SHA-256, comparaison du ZIP au commit et application du patch sur la base 934dd47 sont vérifiés dans le manifeste final.
