# Avancement P2 0.4.0 — 10 décembre 2026

Reprise de **9d741d9**, branche `feat/p2-data-evaluation`. Les 118 tests historiques ont été reproduits. Le rapport de référence actuel est [REPORT_V04.md](REPORT_V04.md); les bilans 0.3 restent dans [archive/v0.3.0](archive/v0.3.0/PROGRESS.md).

**État vérifié : 139 tests réussis (103.86 s), mêmes 139 tests réussis dans un environnement vierge (61.89 s), couverture 91.48 %, Ruff et MyPy validés (34 modules).** Le dashboard a été parcouru par AppTest sur les douze vues avec les artefacts réels et son panneau de revue ouvert, sans décision soumise. Les cinq figures PNG ont été inspectées visuellement; pas de capture navigateur du dashboard revendiquée.

| Lot | Développement / preuves | Validation réelle / limite |
|---|---|---|
| Reprise et intégrité | 118 tests initiaux; reverification.json | 13 592 SHA recalculés, zéro changement, archive originale intacte |
| Unicité globale | Catalogue Parquet + test global | 3 sources, 13 571 SHA distincts globalement, zéro groupe exact croisé |
| Similarités | wHash/SSIM/ORB, cache sûr, règles A–D testées | 7 030 paires/1 042 images, toutes C; 52 groupes de revue, pas d'identité confirmée |
| Revue persistante | SQLite, corrections, deux noms, consensus, transitivité testés | Interface ouverte sur données réelles; zéro revue humaine réelle |
| Calibration de triage | Isotone pondérée, séparation groupée, tests synthétiques | Bloquée par absence de référence humaine; aucune précision réelle annoncée |
| Masques | Licence et SHA officiels, audit morphologique, métriques testées | 10 015 correspondances; 0 vides, 2 tout-avant-plan, 119 multicomposantes; extension équipe à valider |
| PAD | Nouveaux accès publics documentés, comparaison miroir | Toujours en quarantaine; CSV/image officiel manquant, aucune levée fictive |
| ISIC 2016 | Origines train/test et doublons documentés | 1 279 photos, 1 275 SHA; 3 paires exactes entre anciennes partitions; externe candidat |
| Découpage | Trois stratégies, distributions/groupes/empreintes | Candidat unique 7 673 / 1 161 / 1 179; zéro lien hash connu traversant; pas de gel |
| Paquet P3 | Manifestes et test aveugle, poids train, loader et export testés | Chargement PyTorch CPU réel; aucun modèle/poids/optimiseur; entraînement bloqué avant accord |
| Évaluation / biais / robustesse | Moteur existant vérifié, segmentation ajoutée | Validation synthétique; pas de prédictions P3 ni d'équité mesurable réelle |
| MLOps | uv, Parquet/Polars/Pandera/DuckDB, Streamlit/Plotly, MLflow/DVC | Run d'audit réel 30fdda4a1f684868880f69eccad1f13f; DVC agrégats puis skip |
| Sécurité | pip-audit core et torch : aucun avis connu remonté; Bandit | DVC diskcache non corrigé, venv/cache séparés, pas de confinement OS |
| Documentation / figures | Rapports sources, modèles, schémas, guide P2/P3/P1/P4/P5 | Aucun résultat publié incompatible transformé en performance du projet |
| GitHub / Docker | Vérifications exécutées | REST 404, WRITE non démontré, pas de push/PR/merge; daemon Docker arrêté |

## Données et artefacts locaux

Photographies : HAM10000 10 015/10 013 SHA, ISIC 2016 1 279/1 275, PAD 2 298/2 283. Total 13 592/13 571. **11 288** fichiers distincts HAM/ISIC ont des droits revus, sans garantie d'éligibilité clinique finale; PAD demeure en quarantaine. Les masques sont des ressources auxiliaires, pas un quatrième corpus photographique.

Catalogue : `data/unified/v0.4.0/`. Candidats : `data/splits/v0.4.0/`. Paquet P3 : `data/packages/P3-v0.4.0/`. Preuves : `reports/v0.4.0/` et `reports/verification/`. Ces catalogues et données individuelles restent locaux; code/preuves ZIP utilisent des listes autorisées sans photos, masques, labels individuels ou vignettes.

Le candidat 0.3 gardait les 10 015 IDs, avec deux paires de fichiers identiques co-groupées pour traçabilité. Le candidat 0.4 proposé garde 10 013 représentants et les correspondances d'alias. Le groupe provisoire maximal de 2 297 images impose environ 76,6/11,6/11,8 au lieu de 70/15/15. Ce compromis doit être validé; il ne prouve pas l'absence de patients communs inconnus ni de contamination de préentraînement.

## Travail restant précisément identifié

1. Deux P2 examinent indépendamment l'échantillon de 60 paires puis les groupes prioritaires. Résoudre les conflits, calibrer sur une référence suffisante; aucun résultat humain ne peut être simulé.
2. P2/P3 approuvent mapping clinique, endpoint, groupes conservateurs, exclusions et réserves. Geler ensuite une nouvelle version via la procédure d'approbation existante; régénérer le paquet P3 approuvé.
3. Obtenir les octets officiels PAD et comparer annotations ET pixels; traiter le tag EXIF dans une copie dérivée autorisée avant proposition de levée de quarantaine.
4. Chaque utilisateur DDI suit la procédure officielle d'autorisation; importer et auditer seulement après accès, sans redistribution.
5. Revoir les 3 883 candidats perceptuels inter-datasets et les corpus de préentraînement avant de finaliser les évaluations externes. Le zéro SHA croisé ne suffit pas.
6. P3 fournit les prédictions M0–M3 et les métadonnées des poids/prétraitements. P2 ajuste sur calibration, évalue une fois sur test approuvé, produit IC/équité/robustesse réels et fait relire les chiffres.
7. L'équipe décide l'extension segmentation; revoir les deux masques blancs et les composantes, définir invites/ROI et métriques avant essai. Aucun masque réel au test photo seule.
8. Confirmer l'accès GitHub WRITE puis publier la branche et une PR brouillon, sans fusion main. Le dépôt officiel demandé est dermascan-ece/DermaScan_AI; le remote historique naura84 est conservé sans le supposer accessible.
9. Démarrer Docker pour valider l'image; exécuter la CI distante Windows/Linux et la recette visuelle/utilisateur. L'audit local ne prouve pas ces exécutions.
10. Maintenir DVC isolé ou suspendre son usage; aucun correctif diskcache vérifié. Les SHA/manifestes + Git suffisent en alternative sans exécuter DVC.

La validation scientifique finale (F) et l'approbation humaine (H) ne sont pas acquises. Aucun test gelé ni score clinique officiel. Les travaux encore dépendants sont explicitement distingués du développement testé et des audits réels.
