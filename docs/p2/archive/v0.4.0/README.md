# P2 Données et évaluation — DermaScanAI 0.4.0

Commencer par [l'avancement vérifié](PROGRESS.md), le [rapport scientifique](../../REPORT_V04.md) et la [matrice des exigences](REQUIREMENTS_TRACEABILITY.md). La version est un socle de recherche avec données auditées et candidat non approuvé. Aucun score officiel de modèle.

## Prise en main locale

Depuis la racine du dépôt, `scripts/setup.ps1` sous Windows ou `sh scripts/setup.sh` sous Linux installe le lock uv et les options acquisition, analytics, dashboard, tracking et reports. Les données médicales ne sont pas dans le ZIP du code. Les copies locales existantes et leurs journaux sont conservés.

```powershell
uv sync --frozen --group dev --extra acquisition --extra analytics --extra dashboard --extra tracking --extra reports
uv run python scripts/finalize-v04.py
uv run streamlit run dashboard/app.py --server.address 127.0.0.1
```

`finalize-v04.py` exige les artefacts vérifiés 0.3 et la preuve de provenance des masques. Il régénère catalogue, classement, revue, audits, candidats, paquet et figures sans supprimer les originaux, télécharger des photos ou approuver le test. Un paquet existant est vérifié puis réutilisé seulement si son manifeste source correspond. Les audits photo 0.3 inchangés sont réutilisés explicitement; les empreintes des photos ont été recalculées séparément. Le script ne prétend pas refaire une curation médicale.

```powershell
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest tests/p2 tests/real --cov=dermascan
```

Les tests `real_data` sont optionnels et sautés si les artefacts locaux sont absents. Aucune photo réelle n'est acquise par les tests ou la CI. Le test du paquet PyTorch est documenté séparément, sans torch dans le core.

## Parcours de lecture

- [Architecture et pipeline](../../ARCHITECTURE.md), [priorisation et guide des deux P2](../../SIMILARITY_REVIEW.md).
- [Masques et extension facultative](../../MASKS_V04.md), [provenance PAD/ISIC](../../PAD_ISIC_V04.md), [licences](../../DATA_LICENSES.md).
- [Paquet P3](../../INTEGRATION_P3_V04.md), [contrats](../../CONTRACTS.md), [protocole d'évaluation](../../EVALUATION_PROTOCOL.md), [équité](../../FAIRNESS_PROTOCOL.md).
- [Étude des modèles](../../MODEL_BENCHMARK_V04.md), [datasets complémentaires](../../DATASET_COMPARISON.md), [DDI](../../DDI_IMPORT.md).
- [Sécurité](SECURITY_REVIEW.md), [technologies](../../TECHNOLOGIES_V04.md), [reproductibilité](../../REPRODUCIBILITY.md).

Le dashboard garde douze vues, données réelles et démonstration synthétique séparées. La revue persistante est dans Data Quality, les trois stratégies dans Data Split, les agrégats et figures téléchargeables dans Reports. Les pages modèles restent « Non évalué » sans prédictions officielles. L'interface est locale; aucune exposition publique des photographies.

Les bilans 0.3 archivés décrivent l'état historique, notamment l'ancienne quarantaine de licence des masques, désormais levée pour la recherche documentée. Le découpage demeure candidat, PAD en quarantaine, DDI absent et métriques officielles indisponibles.
