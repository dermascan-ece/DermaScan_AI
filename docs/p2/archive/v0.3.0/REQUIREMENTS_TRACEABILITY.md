# Traçabilité P2 0.3.0 — 10 décembre 2026

Reprise de 428444c. D : développement technique terminé; S : validation synthétique; R : validation sur données réelles; F : validation scientifique définitive; P3 : dépend de la modélisation; H : intervention humaine; B : blocage externe. **Aucune fonctionnalité n’est déclarée validée cliniquement au statut F.**

| Exigence | Statut | Implémentation | Tests | Preuves locales | Données | Blocage / suite |
|---|---|---|---|---|---|---|
| Reprise 428444c, branche dédiée | D | Git, pyproject | 93 tests reproduits | phase3-baseline.xml | Socle 0.2 | Aucun remplacement P3/P4/P5 |
| Import local volumineux et original intact | D/S/R | local_import.py, cli.py | test_local_import*, tests/real | manifest .p2-import, original-archive-v0.3-final.json | raw.zip 7,25 Go | Terminé techniquement; entrées inconnues restent en quarantaine |
| Reprise et erreurs sans écrasement | D/S/R | local_import.py | interruption/journal/corruption/espace | phase3-real-pipeline-final.log | 25 125 fichiers | Journal local de confiance; aucune désérialisation de code |
| Identification des sources et PDF | D/S/R | drive_catalogue.py | test_archive_adapter*, test_observed_archive* | inventory_summary.json | 3 sources, aucun PDF | Aucun texte PDF fictivement analysé; licence CDC vide toujours invérifiable |
| Métadonnées et provenance | D/S/R/H | drive_catalogue.py, DATA_LICENSES | test_local_phase_end_to_end | PAD provenance JSON, CSV ISIC officiels | HAM/ISIC/PAD miroir | PAD non byte-identique à l’éditeur : quarantaine, revue humaine |
| Acquisition DDI | B/H | ingestion.py, DATA_LICENSES | Adaptateur fixture existant | Sources officielles et accord décrits | DDI absent | Inscription/accord individuels par les utilisateurs |
| Sources supplémentaires | Étude/H | DATASET_CATALOG, MODEL_OPTIONS | Aucun téléchargement revendiqué | Sources primaires documentées | SCIN/Fitz17k/Derm7pt/BCN/SIIM | Sélection à justifier, pas de quantité ajoutée sans valeur |
| Audit structurel et visuel technique | D/S/R | data.py, audit_report.py | test_data*, tests réels | audit.json, catalogue.parquet | 13 592 photos lisibles | Pas de certification clinique des heuristiques/cheveux/marqueurs |
| Masques distincts des photos | D/S/R/H | phase3.audit_masks | test_archive_adapter*, réel | mask_audit.json | 10 015 masques | Licence annotation non confirmée; deux masques blancs à revoir |
| Confidentialité EXIF | D/S/R/H | privacy.py, p3_export.py | test_gps_tag* | privacy_exif_audit.json | 13 592 en-têtes, un tag GPS PAD | Coordonnées non lues/exportées; revue de redaction nécessaire |
| Déduplication exacte et vues propres | D/S/R | phase3.write_unique_views | mini archive + réels | cleaning_manifest, exact_aliases | 21 paires, 13 571 représentants | Aucune suppression brute ou fusion de labels; pondération à décider |
| Similarités inter-datasets | D/S/R/H | data.near_duplicates | tests BK-tree et réels | duplicate_candidates.json, data_summary | 3 883 candidats croisés | Ce ne sont pas 3 883 doublons confirmés |
| Interface de revue humaine | D/S/R/H | pair_review.review_html | test_review_html* | human_review/review.html + manifeste | 113 paires HAM prioritaires | Vignettes locales, propositions seulement, deux P2 attendus |
| Traitement conservateur pHash | D/S/R/H | pair_review.conservative_constraints, data.identity_groups | transitivité + test réel | conservative_review | HAM seul | Zéro pHash traversant; 7 030 dHash ouverts; règle non approuvée |
| Découpage et prévention des fuites | D/S/R/H | split.py, split_constraint_group | verify_split, gel, identité PAD | split_manifest et empreintes | 7 078 / 1 474 / 1 463 | Non figé; patients HAM inconnus; aucun entraînement officiel |
| Identités PAD | D/S/R | data.identity_groups | test_pad_reused_lesion_numbers* | Statistiques miroir | 1 373 patients, 1 891 couples | Numéros de lésion bruts non globaux, source miroir à revoir |
| Catalogue et séparation externe/quarantaine | D/S/R | phase3.py, schema.py | mini archive + test réel | unified_catalogue, external_test_manifest, quarantine | 13 592 observations | Ne pas assimiler manifeste externe à indépendance patient garantie |
| Métriques et cas limites | D/S | metrics.py, evaluation.py | test_metrics*, test_evaluation*, références sklearn | pytest-v0.3.0.xml | Fixtures déséquilibrées, scores ex aequo | F/P3 : aucun résultat officiel réel |
| Calibration et seuils | D/S | calibration.py, fit_artifact | température, validation-only, NLL référence | pytest-v0.3.0.xml | Fixtures seulement | NLL epsilon float64; aucune sélection sur test |
| IC et comparaisons appariées | D/S | metrics.group_bootstrap, subgroup_gap_intervals | tirages groupés, petits groupes, mêmes sujets | Tests et protocole | Fixtures seulement | Paramètres validation fixes; pas de garantie clinique |
| Biais et incertitude | D/S/B/P3 | evaluation.py, FAIRNESS_PROTOCOL | sous-groupes, rejet, IC | Fixtures / audit annotations | HAM sans phototype; PAD miroir | Pas de performance fictive par phototype; équité réelle bloquée |
| Robustesse | D/S/P3 | robustness.py | variantes et blocage DDI | Tests existants | Fixtures | Ré-inférence et validation clinique/conditions des sources nécessaires |
| Export de prédictions P3 | D/S/P3 | p3_export.py, INTEGRATION_P3 | lots/ordre/classes/probas invalides | Tests + contrat stable | Callback synthétique | P3 fournit modèle/prétraitement; pas d’adaptateur officiel torch/ONNX validé |
| Modèle technique de smoke test | H/P3 | Décision documentée | E2E miniature sans modèle clinique | test_local_phase_end_to_end | Archive synthétique | Pas de P2_SMOKE_TEST_BASELINE entraîné avant revue du protocole |
| MLflow | D/S/R | tracking.py | confidentialité, runs locaux | mlflow-v0.3-run.json | Audit unifié réel | Data audit seulement, aucun score de modèle officiel |
| Versionnement et DVC | D/S/R/B | manifestes, tools/dvc, dvc.yaml | absence modules moteur, snapshot/reprise | dvc-v0.3-*.log, locks | Agrégats uniquement dans DVC | Avis diskcache non corrigé; venv séparé sans confinement OS |
| Dashboard 12 vues | D/S/R | dashboard/app.py | AppTest 12 vues + réel sans modèle | Suite pytest | Résumé réel et synthétique distincts | Contrôle visuel navigateur non validé; pas de modèle réel affiché |
| Rapports et exports P1/P4/P5 | D/S/R | phase3.write_release_report, reporting.py | mini workflow, allowlist | data_report.html/md, data_summary.json | Audit réel / métriques synthétiques | Rapport scientifique définitif et PDF final à rédiger avec l’équipe |
| Installation et qualité | D/S/R | uv.lock, scripts, workflow | 118 tests, Ruff/MyPy, env vierge | XML, couverture, audit dépendances | Windows Python 3.12.14 | Linux, Docker et CI distante non exécutés |
| Publication GitHub | B/H | ZIP/patch/manifeste | Application patch + comparaison Git | Preuves de packaging | Code sans datasets | REST 404, WRITE non démontré; aucun push/PR/merge |
| Validation scientifique définitive | F absente / H / P3 | Protocoles, fiches, PROGRESS | Aucun verdict clinique inventé | Matrice actuelle | Données observées seulement | Deux P2/P1, mapping, indépendance externe et modèles P3 requis |

Les chemins de preuves abrégés correspondent à reports/verification, reports/real/unified-v0.3.0 ou data/unified/v0.3.0. Les rapports à vignettes et catalogues médicaux ne font partie d’aucun ZIP de livraison. Les tests ne constituent pas une revue humaine indépendante du second P2. Le PDF CDC initial de zéro octet demeure non analysable.
