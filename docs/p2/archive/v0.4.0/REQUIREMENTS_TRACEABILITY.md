# Matrice des exigences P2 0.4.0

D = développement implémenté et documenté; S = validation synthétique; R = vérification sur artefacts/données réels; H = approbation ou revue humaine requise; B = dépendance externe bloquante. **F = validation scientifique finale : aucune ligne ne revendique F.** Une méthode testée ne valide pas cliniquement un système sans prédictions réelles ni protocole approuvé.

Les détails, limites et tâches restantes sont dans PROGRESS.md. Les preuves locales sont sous reports/v0.4.0 et reports/verification; seuls leurs agrégats autorisés sont livrés.

| Exigence | État | Réalisation | Code / preuve | Limite |
|---|---|---|---|---|
| Reprise / audit des chiffres | D/S/R | 118 tests reproduits, 13 592 SHA recalculés | reverification.json, baseline XML | Pas de changement des originaux |
| Unicité globale / exact inter-source | D/S/R | 13 571 SHA globalement, 21 alias, zéro groupe exact croisé | tests/real/test_v04_release.py | Pas des patients uniques |
| Priorisation 7 030 candidats | D/S/R/H | wHash/SSIM/ORB, niveaux, cache, benchmark | similarity.py, prioritization_summary.json, similarity_benchmark.json | Tous C; règles non calibrées humainement |
| Revue croisée et reprise | D/S/R/H | SQLite, historique, filtres, pagination, groupes, exports | dashboard_review.py, review_store.py, AppTest | Noms déclaratifs; zéro revue réelle |
| Calibration du triage | D/S/H | Échantillon probabiliste, isotone groupée, blocages | review_calibration.py, calibration_status.json | Référence humaine absente, qualité réelle inconnue |
| Relations transitives / quarantaine | D/S/R/H | Consensus et contraintes conservatrices | pair_review.py, review_store.py, candidats | Contrainte provisoire ne confirme pas une identité |
| Provenance/licence des masques | D/R | 10 015 SHA identiques au ZIP officiel, CC BY-NC 4.0 | mask_provenance.json, source Dataverse | Curation un dermatologue, génération initiale inconnue |
| Morphologie et métriques segmentation | D/S/R/H | 10 015 audits; Dice/IoU/précision/rappel fixtures | segmentation.py, MASKS_V04.md | 2 blancs, 119 multicomposantes; extension non approuvée |
| PAD officiel | R/H/B | Tentatives publiques et digests comparés | PAD_ISIC_V04.md, pad_access.json | 403; CSV et authenticité pixels manquants, quarantaine |
| ISIC 2016 | D/R/H | 900 train+379 test historiques; 3 paires exactes traversantes | PAD_ISIC_V04.md, preuves 0.3 | Identités absentes, perceptuels à revoir, externe candidat |
| Sources supplémentaires / DDI | Étude/H/B | Comparaison sources et procédure officielle personnelle | DATASET_COMPARISON.md, DDI_IMPORT.md | 0 acquis; pas d'accord juridique accepté |
| Catalogue et droits | D/S/R | Parquet versionné, types séparés, masques liés aux parents | catalogue_summary.json, finalization_execution.json | PAD exclu du train; aucun phototype inventé |
| Comparaison de découpages | D/S/R/H | 3 stratégies sans performances modèles | split_study.py, split_comparison.json | Groupe maximal 2 297; compromis de classes/fractions |
| Candidat final et gel | D/S/R/H | 10 013 uniques, 7 673/1 161/1 179, zéro lien connu croisé | manifestes et tests réels | Non gelé; protocole à approuver par deux P2 et P3 |
| Data Package P3 et test aveugle | D/S/R/H | Allowlist test, poids train, réserves groupées, SHA | data_package.py, INTEGRATION_P3_V04.md | Paquet candidat, training_allowed=false |
| Adaptateur PyTorch / export | D/S/R | Vrais DataLoader CPU [2,3,450,600]; export sans labels testé | pytorch-loader-v0.4.0.json, p3_loader.py | Aucun poids/modèle/optimiseur; HF non nécessaire |
| Étude modèles récents | Étude/H | Sources, licences, paramètres vérifiés ou inconnus explicites | MODEL_BENCHMARK_V04.md | GPU/ONNX non mesurés; checkpoints non acquis |
| Évaluation classification | D/S/B | Sens/spéc/AUC/AUPRC/F1/BA, calibration/rejet, IC groupés | metrics.py, evaluation.py, tests références sklearn | Prédictions officielles P3 absentes, F non acquise |
| Équité et changement de domaine | D/S/B | Sous-groupes, écarts et IC; politique de données manquantes | FAIRNESS_PROTOCOL.md | Pas de phototype HAM/ISIC, PAD miroir; pas de score réel |
| Robustesse | D/S/B | Perturbations déterministes et restrictions licences | robustness.py et tests | Ré-inférence P3 et revue clinique nécessaires |
| MLflow / DVC | D/S/R/B | Run audit réel et snapshot agrégé puis skip | mlflow-v0.4.0.log, dvc-v0.4.0*.log | diskcache non corrigé, séparation sans confinement OS |
| Dashboard 12 vues | D/S/R | AppTest toutes vues réelles + reprise revue synthétique | dashboard-v0.4.0.json, tests AppTest | Pas de capture navigateur ni test utilisateur |
| Installation / qualité / sécurité | D/S/R | 139 tests, env vierge, couverture, Ruff/MyPy, audits | XML, coverage, dependency-audit, bandit | CI distante et Docker non exécutés |
| Documentation / figures / échanges | D/R | Rapports P1/P3/P4/P5, deux P2, 5 figures ×3 formats | REPORT_V04.md, ARCHITECTURE.md, figures | Pas de validation scientifique finale F |
| GitHub et livraison | D/B | REST 404, ZIP/patch cumulatifs vérifiés localement | github-v0.4.txt, manifeste de livraison | WRITE absent; aucun push/PR/merge |
