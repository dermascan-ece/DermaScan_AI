# Technologies et décisions 0.4.0

Les versions effectivement installées et les dernières publications stables PyPI ont été interrogées séparément, sans mettre à jour automatiquement les locks. Une version stable plus récente n'est pas nécessairement compatible avec le protocole et ne justifie pas une migration sans tests. Les licences précises restent celles des distributions, fichiers et poids réellement utilisés.

| Paquet | Core installé | Stable PyPI observée | Licence métadonnée installée |
|---|---|---|---|
| uv | — | 0.13.14 | Non installé dans le core |
| polars | 1.44.2 | 2.2.0 | Copyright (c) 2025 Ritchie Vink (full terms in distribution metadata) |
| duckdb | 1.5.6 | 2.0.1 | Non renseignée dans les métadonnées installées |
| pyarrow | 24.0.0 | 26.0.1 | Apache-2.0 |
| pandera | 0.36.0 | 0.36.0 | MIT License (full terms in distribution metadata) |
| fiftyone | — | 1.22.1 | Non installé dans le core |
| opencv-python-headless | 4.14.0.94 | 5.1.0.95 | Apache 2.0 |
| ImageHash | 4.3.2 | 4.3.2 | 2-clause BSD License |
| faiss-cpu | — | 1.16.1 | Non installé dans le core |
| scikit-learn | 1.10.0 | 1.10.0 | BSD-3-Clause |
| scipy | 1.18.1 | 1.18.1 | Copyright (c) 2001-2002 Enthought, Inc. 2003, SciPy Developers. (full terms in distribution metadata) |
| fairlearn | — | 0.15.0 | Non installé dans le core |
| mlflow-skinny | 3.18.1 | 3.18.1 | Copyright 2018 Databricks, Inc.  All rights reserved. (full terms in distribution metadata) |
| dvc | — | 3.67.1 | Non installé dans le core |
| streamlit | 1.68.0 | 1.68.0 | Apache-2.0 |
| plotly | 6.9.0 | 7.2.0 | MIT |
| pytest | 9.2.0 | 9.2.0 | MIT |
| ruff | 0.17.6 | 0.17.6 | MIT |
| mypy | 1.20.2 | 2.4.1 | MIT |
| matplotlib | 3.11.2 | 3.11.2 | License agreement for matplotlib versions 1.3.0 and later (full terms in distribution metadata) |

Polars/PyArrow/Parquet/Pandera et DuckDB sont employés pour schémas, stockage et requêtes; OpenCV/ImageHash pour les signaux, scikit-learn/SciPy pour métriques/statistiques, Streamlit/Plotly pour l'exploration, Matplotlib pour figures exportables, MLflow pour agrégats locaux. uv/pytest/Ruff/MyPy et GitHub Actions structurent la reproductibilité, mais aucune exécution de CI distante n'est revendiquée.

PyTorch CPU 2.15.0+cpu est uniquement dans tools/p3-pytorch (lock séparé), vérifié avec un vrai DataLoader. DVC est uniquement dans tools/dvc et reste affecté par diskcache; voir SECURITY_REVIEW. Les derniers stables de la table sont des métadonnées, pas une preuve d'installation ou d'absence de vulnérabilité.

FiftyOne est une option explorateur déjà déclarée mais non nécessaire ici : Streamlit fournit la revue persistante sans importer les images dans un second service. FAISS ne présente pas de gain justifié sur les 1 042 images concernées sans embeddings; aucun modèle générique de plusieurs centaines de Mo téléchargé pour réduire artificiellement la file. Fairlearn a été étudié, pas exécuté : les métriques groupées et bootstrap du moteur répondent déjà au protocole. Quarto n'est pas disponible comme exécutable ici; les rapports Markdown/HTML existants et les figures PDF/SVG sont disponibles sans prétendre une compilation Quarto. Docker reste bloqué par le daemon arrêté.

Le benchmark contrôlé de similarité montre un facteur temps 1,48 par réutilisation des caractéristiques, sans gain mémoire revendiqué. La taille des artefacts livrés figure dans le manifeste SHA de livraison. Les caches, venv et corpus ne font pas partie des ZIP.

Exécutable uv réellement utilisé sous Windows : 0.12.10. La CI déclare 0.13.13 mais n’a pas été exécutée à distance; la dernière stable PyPI observée est 0.13.14. Le lock a été installé avec succès dans un environnement vierge avec l’exécutable local.
