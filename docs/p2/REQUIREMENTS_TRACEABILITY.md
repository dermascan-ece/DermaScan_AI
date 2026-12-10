# Matrice de conformité P2

Revue critique du 10 décembre 2026 à partir de `e969aab`, sur la branche existante. Le décompte Git du socle est de **39 fichiers**, et non 37; le lock représente une grande partie des lignes. Cette revue par l’assistant ne remplace pas la relecture indépendante du second P2 ou de l’encadrant.

Statuts : **R** exécuté sur données réelles; **S** exécuté sur fixtures synthétiques seulement; **O** opération technique vérifiée; **P** partiel; **B** bloqué; **N** non implémenté ou non retenu. Un fichier existant seul ne justifie aucun statut O/R.

Preuves : `reports/verification/phase2-baseline.xml` (52 tests reproduits), `final-p2.xml` (93 tests), `clean-environment.xml` (93 tests dans un environnement vierge), `real-final.xml` (4 tests réels), JSON d’acquisition, audit, benchmarks et contrôles de chevauchement. Les compteurs finaux sont dans PROGRESS.md.

| Exigence | Fichiers / interface | Tests / preuve | Statut réel et limites |
|---|---|---|---|
| Reprise sans repartir de zéro | historique Git, IMPLEMENTATION_PLAN.md | base `934dd47`, commits `605c5aa/e969aab`, branche contrôlée | O; aucun travail des pôles API/frontend/modèles remplacé |
| Reproduire les 52 tests | tests/p2 initiaux | phase2-baseline.xml, 52/52 | O, toutes fixtures synthétiques |
| Sources/licences vérifiées | configs/datasets.yaml, acquisition.py, DATA_LICENSES.md | source_plan.json; tests de licence/version modifiées | R HAM et métadonnées ISIC; O documents PAD/DDI |
| Acquisition HAM réelle | acquisition.py, ingestion.download | deux ZIP + CSV, digests éditeur et SHA-256; tests/real | R, 10 015 images |
| Acquisition PAD réelle | acquisition.public_plan | tentative publique HTTP 403, SHA-256 de l’éditeur conservé | B, zéro image acquise; commande locale fournie |
| DDI individuel sans contournement | registry, robustness.py, DATA_LICENSES.md | règle de refus DDI dans test_robustness_license_gate | B accès/accord, aucun lien partagé ni inscription faite |
| ISIC licences par image et chevauchement | métadonnées officielles collection 66 | overlap_isic66_ham.json; test_isic66_is_not_claimed_as_independent_external_data | R : 10 015 IDs communs, externe indépendant interdit |
| Archive Drive : accès/empreinte | acquisition.import_drive | métadonnées connecteur, test_drive_local_import_checks_provider_digest | O métadonnées; B contenu (limite 256 MiB, lien public indisponible, session navigateur non connectée) |
| Inventaire Drive réel | inventory.py, drive_dataset_inventory.md | inventaire de blocage explicite; tests d’inventaire ZIP/CSV/JSON/XLSX/PDF | B contenu inconnu; aucune catégorie ni provenance inventée |
| Reprise, cache, progression | ingestion.download, acquisition.py | tests_resume_if_range, completed_partial_recovers_without_network; transfert HAM réel | R; HTTPS, ETag et digest final, pas de réauthentification contournée |
| Espace disque / intégrité ZIP | inventory.archive_members/safe_extract | tests de traversée, collisions Windows, symlinks, CRC, non-écrasement; extraction HAM | R pour ZIP HAM; S cas malveillants |
| Lire métadonnées CSV/JSON/Parquet | ingestion.prepare, io.py | tests formats et CSV original Dataverse sous nom .tab | R CSV HAM; S JSON/Parquet génériques |
| Schéma harmonisé et annotations originales | schema.py, ingestion.prepare | Pandera/Pydantic; source_metadata_json et source_dataset_original testés | R HAM; adaptateurs PAD/DDI/ISIC/SCIN non validés sur images réelles |
| Données inconnues en quarantaine | schema.usage_status, split.py, evaluation.py | test_quarantine_and_blank_id_prevent_splitting | S; Drive reste explicitement non utilisable |
| Registre/catalogue global | catalogue.unify | manifest réel HAM; test_cleaning_is_reversible_and_cross_source_overlap | R HAM seul, pas de fusion non autorisée |
| Images manquantes/corrompues | data.audit/quality | cas corrompus synthétiques, audit réel 10 015/10 015 lisibles | R; lisible ne signifie pas cliniquement utile |
| Résolutions/tailles/formats | data.quality | catalogue réel, dimensions 600×450 | R |
| Flou/luminosité/contraste/exposition/bordures | data.quality | audit réel et valeurs du rapport | R indicateurs techniques seulement; seuils cliniques non validés |
| Cheveux/marqueurs/compression clinique | revue visuelle, dashboard | inspection ciblée de 3 paires | P, pas de détecteur clinique ni de certification automatisée |
| Démographie et valeurs manquantes | source_* et champs harmonisés | audit réel : patients/phototypes absents, sexe/âge source conservés | R; aucun phototype déduit des pixels |
| Doublons SHA-256 | data.audit/identity_groups | deux groupes exacts mesurés; tests d’images identiques | R |
| pHash/dHash sans comparaison exhaustive | data.near_duplicates | BK-tree, limite de candidats, fusion de méthodes | R : 17 702 paires non confirmées; pas des doublons prouvés |
| Revue manuelle des candidats | dashboard Data Quality, review.py | rapport réel, 3 paires à double hash inter-partitions inspectées | P, confirmation par équipe en attente; forte suspicion d’alias de lésion |
| Ledger de nettoyage sans suppression brute | catalogue.apply_decisions | tests retained/excluded; confirmations groupées documentées | S; aucun nettoyage clinique réel validé |
| Augmentations rattachées à l’original | data.identity_groups | test_augmentation_is_grouped_with_original | S; aucune augmentation réelle déclarée identifiée dans Drive |
| Découpage par patient/lésion/doublon | split.freeze_split, identity_groups | candidat HAM réel, tests transitivité/reproductibilité | R lésion/empreinte; patient inconnu |
| Test candidat puis approbation | split.approve_split, CLI | test_candidate_requires_two_named_reviewers | S mécanisme; B vraie approbation et gel final |
| Contrôle des chevauchements connus | split.verify_split | tests/real et validation des 4 fichiers attendus | R zéro groupe connu inter-partitions; candidats perceptuels non résolus |
| Fichiers train/validation/test/externe | split.py | Parquet et manifestes réels; SHA-256 | R, partitions candidates 6 998/1 503/1 514; externe vide |
| Split calibration séparé | protocole | choix à justifier avec P3 | P, validation utilisée; pas de séparation supplémentaire arbitraire |
| Évaluation M0–M3 sur mêmes observations | evaluation.align/evaluate | tests IDs exacts, ordre inversé, classes absentes | S; B prédictions/modèles officiels |
| Inférence native PyTorch/ONNX | contrat P3 | aucun poids livré ou chargé | B/P, fichiers de probabilités opérationnels; adaptateur natif à P3 |
| AUROC/AP/precision/recall/F1/confusion/MCC | metrics.py | tests de valeurs de référence, cas limites et multiclasse | S, aucune performance clinique réelle |
| Sensibilité à spécificité fixée et inverse | select_threshold/fit_artifact | ties/all-negative, test dont la cible n’est pas atteinte | S, paramètres exclusivement issus de validation |
| Calibration avant/après, Brier/ECE/NLL | calibration.py, metrics.py | test_temperature_reduces_overconfidence, cas probabilité 1 | S; ECE top-label et conventions documentées |
| Rejet/couverture/risque accepté | risk_coverage/select_rejection | égalités et zéro accepté; résultats complets conservés | S, pas de garantie prospective |
| IC 95 % groupés reproductibles | metrics.group_bootstrap | test_grouped_bootstrap_keeps_patient_images_together | S; fraction valide publiée, petites classes fragiles |
| Comparaisons appariées modèles | evaluation.compare | comparaison identique nulle / modèle dégradé | S; mêmes tirages/IDs; pas de p-value inventé |
| McNemar/DeLong | EVALUATION_PROTOCOL.md | hypothèses étudiées | N comme tests statistiques : indépendance inter-images non garantie; bootstrap groupé retenu |
| Équité par phototype/type/dataset | evaluation.py, FAIRNESS_PROTOCOL.md | sous-groupes et valeurs inconnues testés | S; B vraie analyse phototype faute de données et prédictions |
| IC des écarts intergroupes | subgroup_gap_intervals | test_subgroup_gap_ci_resamples_same_subjects | S, groupes participants fixes et tirages communs |
| Platt/isotonique/MAPIE/Cleanlab | protocoles / décisions | aucune exécution revendiquée | N, besoin et hypothèses non établis; température implémentée |
| Robustesse transformations | robustness.py | cinq variantes déterministes et refus DDI | S; B ré-inférence et validation clinique P3 |
| MLflow | tracking.py/local_runs | tests de confidentialité, run d’audit HAM réel | R données, S modèles; pas de service distant |
| DVC | dvc.yaml, dvc.lock, .dvc/config | pipeline réel exécuté; cache local | R; remote absent; avis diskcache non corrigé documenté |
| Benchmark temps/mémoire | benchmark.py | JSON réels : cache audit et requêtes concordantes | R temps; mémoire Python tracée, pas RSS native totale |
| Dashboard à 12 vues | dashboard/app.py | AppTest, séparation explicite réel/synthétique | R vues données, S vues modèles; absence rendue « Non évalué » |
| Rapports Markdown/HTML/figures | audit_report.py, reporting.py | rapports réels HAM et démo synthétique | R audit, S évaluation; PDF officiel non généré |
| Exports agrégés P4/P5 | aggregate_export, schema JSON | allowlist et exclusion des nouveaux champs privés | S performances; aucune route P4 ou page P5 remplacée |
| CLI/aide/erreurs/dry-run | cli.py, scripts/ | tests CLI et environnement propre | O; dry-run d’acquisition sans écriture |
| Docker/Linux/CI distante | Dockerfile.p2, workflow, setup.sh | configuration et syntaxe; moteur Docker non démarré, Git READ | P/B exécutions distantes non revendiquées |
| Revue sécurité/dépendances | SECURITY_REVIEW.md | pip-audit core/DVC, Bandit, tests d’archives | O contrôle; risque résiduel DVC explicitement ouvert |
| Technologies et modèles récents | TECHNICAL_DECISIONS.md, MODEL_OPTIONS.md | sources officielles et benchmarks | P étude; pas de remplacement automatique P3 ni empilement de frameworks |
| Installation propre/reproductibilité | uv.lock, REPRODUCIBILITY.md | nouvel environnement 116 paquets, CLI/import, tests finaux | O Windows; pas une validation médicale |
| Publication branche/PR/tickets | GitHub permissions, instructions d’intégration | READ initialement confirmé, dernière requête 401/404; commits/ZIP/patch locaux | B publication; aucun accès WRITE démontré, aucune fusion main |

## Problèmes détectés dans la version initiale

Le gel implicite du test réel, l’audit exclusivement synthétique, les conditions d’usage non confirmées, l’absence d’IC des écarts, l’absence de reprise après transfert déjà complet, les collisions de noms ZIP, l’export public par simple liste d’exclusion, l’absence de données dans le dashboard avant modèles et le coût répétitif des décodages ont été corrigés ou renforcés.

Des limites restent réelles : sources non acquises, labels de risque non approuvés, zéro modèle officiel reçu, artefacts cliniques non certifiés, soupçons de doublons et absence d’identifiants patient dans HAM. Un taux de couverture ne remplace aucune de ces validations.

L’inventaire détaillé des 39 fichiers du point de départ, avec empreintes et tailles, est enregistré dans `reports/verification/baseline_file_inventory.json`. Les fichiers applicatifs ont été relus et exercés; le lock a été traité comme un inventaire de dépendances, pas comme une preuve de maintenance ou d’innocuité des extensions non installées.
