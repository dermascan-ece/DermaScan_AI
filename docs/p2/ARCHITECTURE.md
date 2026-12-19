# Architecture et pipeline P2 0.5.0

```mermaid
flowchart LR
  A[Archive locale intacte et sources officielles] --> B[Import sécurisé, CRC et SHA]
  B --> C[Photos / masques / AppleDouble / documents]
  C --> D[Polars et Pandera : métadonnées harmonisées]
  D --> E[Catalogue Parquet et analyses DuckDB]
  E --> F[Audit technique et provenance]
  F --> G[SHA, pHash, dHash, wHash, SSIM, ORB]
  G --> H[File de revue et journal SQLite local]
  H --> I[Consensus et groupes transitifs]
  G --> J[Contraintes conservatrices provisoires]
  I --> K[Comparaison de candidats sans modèle]
  J --> K
  K --> L[Approbation humaine P2 et P3]
  L --> M[Gel versionné et Data Package P3]
  M --> N[P3 : entraînement et prédictions]
  N --> O[P2 : calibration validation puis évaluation test]
  O --> P[Agrégats autorisés vers P1, P4 et P5]
```

Les arcs après approbation décrivent le protocole futur. Ils ne signifient pas que gel, entraînement ou évaluation officielle ont eu lieu. Le catalogue et les journaux sont privés; seules les sorties agrégées sélectionnées entrent dans MLflow/DVC/publication.

```mermaid
flowchart TB
  U[uv.lock : environnement P2] --> S[CLI et script finalize-v04.py]
  S --> V[Parquet : catalogue, candidats, paquet aveugle]
  S --> R[Rapports JSON, figures SVG PNG PDF]
  V --> UI[Streamlit : douze vues locales]
  R --> UI
  R --> T[MLflow : run audit, sans score modèle]
  R --> A[Allowlist d'agrégats publics]
  A --> D[DVC facultatif : environnement et cache séparés]
  V --> P[Torch CPU facultatif : inspection DataLoader]
  X[Pytest, Ruff, MyPy, audits] --> S
```

OpenCV/ImageHash traitent uniquement les images autorisées pour la revue. Les masques sont liés aux groupes des photographies et restent hors des entrées photo seule. Les transformations futures héritent du groupe parent. FAISS/embeddings/FiftyOne ne sont pas requis pour les 1 042 images de la file actuelle; aucun poids fondation n'a été téléchargé. DuckDB sert aux requêtes analytiques, Pandera aux contrats, Parquet au stockage typé.

Le cache de similarité contient des tableaux numériques, jamais de pickle chargé. Le SQLite des décisions conserve auteurs/protocole et doit rester privé. DVC garde un risque diskcache non corrigé dans son environnement séparé; une venv n'est pas un confinement système. Ni photos, ni catalogue médical individuel, ni vignettes n'entrent dans Git ou les ZIP de code/preuves.

## Verrouillage 0.5.0

```mermaid
flowchart LR
  R[Revues historisées et conflits] --> P[Protocole lié aux données]
  P --> H[Trois attestations P2-A P2-B P3]
  H --> S[Nouveau release scellé]
  S --> B[Paquet P3 test aveugle]
  B --> I[SHA image et poids avant export]
  I --> V[Versions et sidecars vérifiés]
  V --> C[Calibration sur réserve inscrite]
  C --> T[Évaluation du test inscrit]
  T --> A[Agrégats autorisés et MLflow local]
```

Les arcs après les trois approbations décrivent le mécanisme futur : aucun gel réel ni résultat de modèle officiel. La démonstration entraînée suit une chaîne séparée entièrement synthétique.
