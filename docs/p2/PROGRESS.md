# Bilan d’exécution P2 — 10 décembre 2026

Version livrée : **0.2.0**, branche locale `feat/p2-data-evaluation`, base d’intégration `934dd47`. Ce bilan remplace les états provisoires du 9 décembre. Le socle précédent comptait 39 fichiers modifiés (et non 37); les 52 tests annoncés ont été reproduits avant modification. Le travail P3/P4/P5 n’a pas été remplacé.

## Résultat et progression

| Lot | État vérifié | Limite / suite nécessaire |
|---|---|---|
| Reprise et revue du socle | 52 tests reproduits, inventaire de 39 fichiers avec empreintes | Relecture humaine indépendante du second P2 encore attendue |
| Acquisition HAM v4.0 | Deux ZIP et métadonnées téléchargés, MD5 source + SHA-256 local vérifiés | Respect CC BY-NC 4.0 et attribution |
| Extraction et audit HAM | 10 015 / 10 015 images lisibles, CRC/SHA vérifiés | Lisibilité technique, aucune validation clinique |
| Archive Drive | Métadonnées de raw.zip et SHA-256 vérifiés auprès du connecteur | 7,25 Go non transférés, contenu inconnu; import local documenté |
| PAD / DDI | Sources et conditions étudiées, adaptateurs testés sur fixtures | PAD HTTP 403; DDI autorisation individuelle absente |
| ISIC 66 | 10 015 métadonnées acquises, 10 015 IDs communs avec HAM | Ne constitue pas un test externe indépendant |
| Harmonisation / catalogue global | Parquet et index unifié HAM réels, annotations originales conservées | Labels de risque / mapping clinique non approuvés |
| Nettoyage / doublons | Registre réversible, SHA-256, pHash+dHash, visualiseur de paires | Décisions humaines sur les similarités non prises |
| Découpage | Candidat groupé reproductible 6 998 / 1 503 / 1 514 | **Non figé**, soupçons de similarités inter-partitions à résoudre |
| Moteur d’évaluation / calibration / IC / équité | Tests synthétiques renforcés, IC groupés et écarts appariés | Aucun modèle officiel ni vraie prédiction reçus |
| Robustesse | Variantes et manifeste testés, DDI bloqué | Ré-inférence et revue clinique P3 nécessaires |
| MLflow | Run d’audit HAM réel, tests d’agrégation/confidentialité | Aucun run de performance réelle M0–M3 |
| DVC | Trois étapes réelles exécutées; seconde exécution entièrement ignorée | Pas de remote; risque transitoire diskcache non corrigé |
| Dashboard | 12 vues AppTest, données avant modèles, isolation réel/synthétique | Contrôle visuel navigateur distant bloqué sur localhost |
| Installation / qualité | 93 tests, 91 % couverture; second environnement 93 tests + 4 réels | Windows exécuté; Linux/Docker/CI distante non exécutés |
| Documentation / intégration | Protocoles, traçabilité, contrats P3/P4/P5, tickets locaux, ZIP/patch | Authentification GitHub actuellement indisponible; aucun push/PR/merge |

Le prototype P2 n’est pas déclaré entièrement validé : la recette des données externes, le gel collectif et les évaluations scientifiques dépendent encore des accès et de P3.

## Données réellement mesurées

HAM10000 Dataverse v4.0, conditions `CC BY-NC 4.0` vérifiées sur l’API officielle :

- 10 015 images, toutes lisibles; aucune manquante ou corrompue détectée. Toutes mesurent 600 × 450 pixels.
- 7 470 identifiants de lésions. Aucun identifiant patient et aucun phototype annoté dans les métadonnées acquises; les valeurs restent nulles.
- Classes source : nv 6 705; mel 1 113; bkl 1 099; bcc 514; akiec 327; vasc 142; df 115.
- Deux groupes de doublons exacts (quatre fichiers). Ils sont regroupés et ne traversent pas les partitions candidates.
- 17 704 paires uniques retournées par pHash/dHash, dont deux exactes et **17 702 non confirmées**. Il ne s’agit pas de 17 702 doublons établis.
- 7 905 paires non confirmées traversent les partitions : trois « both_hashes », 110 « phash_only », 7 792 « dhash_only ». Le dHash seul produit de nombreux candidats peu spécifiques.
- Une des trois paires prioritaires a une apparence fortement compatible avec une même acquisition malgré deux lesion_id distincts; la proposition visuelle est conservée localement, sans confirmation médicale ni changement automatique des groupes. Une autre paire porte deux labels différents; aucune équivalence médicale n’a été supposée.
- Signaux techniques : 5 084 images sous le seuil heuristique de netteté utilisé, cinq au-dessus du seuil de luminosité 225. **Aucune exclusion automatique** ni conclusion de qualité clinique.

Répartition candidate : train 6 998 images / 5 228 composantes; validation 1 503 / 1 121; test 1 514 / 1 121; externe zéro. Les composantes peuvent réunir plusieurs lésions via les hashes exacts. La somme des groupes n’est donc pas nécessairement le nombre de lesion_id.

Les métadonnées ISIC collection 66 contiennent 10 015 lignes et recouvrent entièrement HAM : les images n’ont pas été téléchargées une seconde fois. PAD et DDI ont zéro fichier de données acquis ici. Le nombre d’images de Drive est **inconnu**, et non zéro.

## Fichiers et fonctionnalités livrés

Nouveaux modules : `acquisition.py`, `inventory.py`, `catalogue.py`, `benchmark.py`, `audit_report.py`, `review.py`. Ils fournissent plans d’acquisition contrôlés, import Drive vérifié, inventaire borné, extraction sûre, catalogue global, registre de décisions, benchmark contrôlé, rapports compacts et priorisation des paires inter-partitions.

Modules renforcés : `ingestion.py`, `schema.py`, `data.py`, `split.py`, `metrics.py`, `evaluation.py`, `reporting.py`, `tracking.py`, `cli.py`, `demo.py`, `__init__.py`. Le téléchargement distingue digest source et digest local; le cache revalide le contenu; les valeurs calculées périmées sont effacées après corruption; les identités d’augmentation sont liées; les usages inconnus sont en quarantaine; les exports publics utilisent une liste explicite de champs autorisés.

Configuration et interface : `pyproject.toml`, `uv.lock`, `configs/datasets.yaml`, `dvc.yaml`, `dvc.lock`, `.dvc/config`, `.dvc/.gitignore`, `.dvcignore`, `.gitignore`, `.github/workflows/p2.yml`, `dashboard/app.py`, scripts setup/pipeline Windows et Linux.

Tests : `tests/p2/test_phase2.py` (36 cas), `tests/p2/test_evidence.py` (5 parcours), fixtures et intégration actualisées; `tests/real/test_ham_pipeline.py` (4 contrôles locaux sans téléchargement).

Documentation : README racine et P2, fiche des données, DATASET_CATALOG, DATA_LICENSES, DATA_QUALITY, EVALUATION_PROTOCOL, FAIRNESS_PROTOCOL, INTEGRATION_P3/P4/P5, TECHNICAL_DECISIONS, REPRODUCIBILITY, SECURITY_REVIEW, MODEL_OPTIONS, REQUIREMENTS_TRACEABILITY, TICKETS et ce bilan. Les contrats antérieurs restent disponibles.

## Vérifications réellement exécutées

| Vérification | Résultat et preuve locale |
|---|---|
| Reproduction du socle | 52 réussis, `reports/verification/phase2-baseline.xml` |
| Suite finale avec couverture | **93 réussis, 55,81 s, 91 %**; `final-p2.xml`, `coverage-final.json` |
| Second environnement vierge depuis uv.lock | **93 réussis, 28,16 s**; `clean-environment.xml` |
| Intégration réelle dans cet environnement | **4 réussis, 6,46 s**; `real-final.xml` |
| Ruff / format / MyPy | Réussis, MyPy 20 modules; pas de mode strict intégral revendiqué |
| Streamlit AppTest | 12 vues synthétiques + vues de données réelles sans modèle, isolation des espaces |
| DVC réel | `dvc-final.log`; puis `dvc-unchanged.log` : trois étapes inchangées ignorées |
| Sécurité des dépendances core | Aucune vulnérabilité connue remontée; package local non auditable par le registre PyPI |
| Extension DVC | Avis unique **PYSEC-2026-2447** sur diskcache 5.6.3, sans version corrigée annoncée; risque ouvert |
| Bandit | Deux alertes de sévérité LOW, B404/B603 sur Git subprocess; arguments fixes sans shell, revue documentée |
| Docker / CI GitHub | Configuration fournie, aucune construction ni exécution distante annoncée |

Les tests synthétiques ne démontrent pas les performances médicales. Les quatre contrôles réels vérifient acquisition, catalogue, relations connues et recouvrement ISIC; ils ne constituent pas une évaluation de modèle.

Commandes principales effectivement exécutées depuis la racine :

```text
uv sync --frozen --group dev --extra acquisition --extra analytics --extra dashboard --extra tracking
python -m dermascan.cli data acquire ham10000 data/acquired/ham10000
python -m dermascan.cli data extract [chacun des deux ZIP] [dossier part1/part2]
python -m dermascan.cli data prepare ham10000 data/acquired/ham10000/HAM10000_metadata.tab data/raw/ham10000 data/metadata/ham10000-v4.parquet
python -m dermascan.cli data audit data/metadata/ham10000-v4.parquet data/raw/ham10000 reports/real/ham10000-v4/audit
python -m dermascan.cli data split reports/real/ham10000-v4/audit/catalogue.parquet data/splits/ham10000-v4-candidate
python -m dermascan.cli benchmark-audit data/metadata/ham10000-v4.parquet data/raw/ham10000 reports/benchmarks/controlled-cache-v1 --rows 1000
python -m pytest tests/p2 --cov=dermascan --cov-report=json:reports/verification/coverage-final.json --junitxml=reports/verification/final-p2.xml
ruff check .
ruff format --check .
mypy
dvc repro
```

Les exécutables Python, pytest, Ruff et MyPy proviennent de `.venv/Scripts/` ou du second environnement `work/clean-p2-env`. Les caches uv/DVC/pip-audit ont été placés dans l’espace de travail autorisé, sans élargir les partages. Les variantes exactes de CLI et les scripts à utiliser sont dans REPRODUCIBILITY.md. Aucun entraînement GPU officiel n’a été exécuté.

## Mesures de performance

Benchmark contrôlé sur les mêmes 1 000 images, avec empreintes de code avant/après, même processus et même dossier : 14,00 s cache applicatif vide, 2,48 s rempli (×5,64), catalogues identiques; 1 000 décodages puis zéro. Preuve : `reports/benchmarks/controlled-cache-v1/benchmark.json`. Cache du système de fichiers non purgé, pas d’extrapolation universelle.

L’observation exploratoire précédente sur 10 015 images (151,15 s puis 37,93 s) mélangeait deux versions de calcul; **elle ne constitue pas un benchmark contrôlé ni un gain causal attribuable au seul cache**.

Catalogue réel, cinq répétitions d’une même agrégation, résultats concordants : médianes Polars eager 13,61 ms, lazy 4,75 ms, DuckDB 25,01 ms. Polars est conservé comme moteur principal. `tracemalloc` mesure les allocations Python, pas la mémoire RSS ou native totale.

## Blocages et prochaines actions

1. Drive : le connecteur authentifié retourne HTTP 413 au-delà de 256 MiB; gdown ne peut obtenir le fichier; le navigateur de tâche demande une connexion. Aucun contournement ni élargissement de droits. Télécharger via le client autorisé, puis utiliser import-drive/inventory; contenu, provenance, licences, PDF et données sensibles restent à examiner.
2. PAD : plans officiels et digest disponibles mais fichiers HTTP 403. DDI : inscription et accord individuels à obtenir par chaque personne autorisée. Ces dépendances empêchent l’évaluation externe et l’équité réelle.
3. Revue P2-A/P2-B : examiner les trois paires prioritaires inter-partitions, puis les 110 pHash et les candidats dHash selon un protocole documenté. Confirmer/exclure seulement sur preuve; produire un nouveau candidat si nécessaire. Les propositions de l’assistant ne sont pas une approbation de l’équipe.
4. P3 : valider endpoint/mapping, exclusions, prétraitements, provenance et chevauchements du préentraînement; recevoir les prédictions de validation/test des mêmes modèles M0–M3. Aucune AUC réelle, objectif 0,90 atteint ou performance par phototype n’est annoncée.
5. P2/P1 : seconde lecture indépendante, recalcul officiel et recette collective; P4/P5 consomment les agrégats seulement après cette revue.
6. Cahier des charges spécifique fourni : PDF de zéro octet. Les deux autres PDF ont été lus, mais les critères d’un document vide restent invérifiables.
7. GitHub : READ vérifié au début; dernière requête REST renvoie 401 utilisateur / 404 dépôt. Pas d’accès WRITE démontré, donc aucun push, ticket distant, PR ou merge. ZIP et patch locaux fournis.
8. Risques/limites : avis diskcache ouvert, absence de validation clinique des heuristiques, inventaire PDF automatique borné sans OCR complet, absence de validation visuelle navigateur et d’exécution Linux/Docker/CI distante. Voir SECURITY_REVIEW.md et REQUIREMENTS_TRACEABILITY.md.

Les technologies réellement intégrées et les outils volontairement non retenus sont explicités dans TECHNICAL_DECISIONS.md. Hydra transitif ne signifie pas intégration applicative, et aucun outil non exécuté n’est présenté comme opérationnel.

Contrôle de syntaxe des scripts : PowerShell validé par son parseur. Le démarrage de Bash a été refusé par le bac à sable Windows (NtCreateDirectoryObject, 0xC0000022); aucune validation de syntaxe ou d’exécution Linux n’est revendiquée.
