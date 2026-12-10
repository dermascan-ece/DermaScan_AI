# Bilan d’exécution P2 0.3.0 — 10 décembre 2026

Reprise du commit **428444c** sur `feat/p2-data-evaluation`. Les 93 tests de la version 0.2 ont été reproduits avant modification (19,74 s). Le travail des autres pôles n’a pas été remplacé. Cette phase passe de HAM seul à un audit local multi-sources réel, sans modèle officiel.

## Données réellement observées

| Source | Photographies | SHA-256 uniques | Situation |
|---|---:|---:|---|
| HAM10000 v4.0 | 10 015 | 10 013 | Identiques à la copie officielle; droits revus |
| ISIC 2016 Part 3 | 1 279 | 1 275 | CSV officiels vérifiés; patients/lésions inconnus |
| PAD-UFES-20 | 2 298 | 2 283 | CSV miroir en quarantaine de provenance |
| Total | **13 592** | **13 571** | Toutes les photographies sont lisibles |

11 288 fichiers photographiques uniques ont des droits revus (HAM/ISIC). Ce nombre ne représente pas des exemples cliniquement validés ni des patients uniques. Les 2 298 photos PAD restent en quarantaine; 2 283 SHA y sont distincts. Aucune valeur manquante n’est remplacée par une annotation inventée.

L’archive originale fait **7 250 511 955 octets**. Son SHA-256 a été vérifié avant et après traitement et correspond à Drive : `8add9dd8f2156aedf9b9de1d2b8afd2bdf224b20011df392c48bd6cba0c09f5d`. Environ 345,7 Go libres au départ. Le répertoire central comporte 25 142 membres, dont 25 125 fichiers. Volume décompressé annoncé : 7 263 068 651 octets. L’import complet a pris environ 151,55 s sur cette machine, dont vérifications; pas de benchmark universel ni de mesure RSS revendiqués.

10 015 photos HAM ont été réutilisées par référence après contrôle d’identité des octets, sans copie ni lien. Les fichiers supplémentaires ont été extraits de manière sûre, CRC et SHA vérifiés. Le journal de reprise a été exercé sur la vraie archive. Aucun original n’a été supprimé ou modifié.

Ressources distinctes : **10 015 masques de segmentation** binaires, lisibles, non vides et 600 × 450; deux entièrement blancs à revoir; **1 514 fichiers AppleDouble** identifiés par leur signature, dont des noms suffixés jpg/png; quatre autres fichiers (métadonnées et .gitkeep). Les AppleDouble ISIC2018 ne prouvent pas la présence d’un quatrième dataset. Aucun PDF, README, contrat ni licence dans raw.zip. HAM10000_metadata, sans extension, contient du CSV. Les masques restent en quarantaine de licence spécifique.

Catégories HAM : nv 6 705; mel 1 113; bkl 1 099; bcc 514; akiec 327; vasc 142; df 115. ISIC source train : benign 727 / malignant 173; source test : 0.0 304 / 1.0 75. Ces encodages originaux sont préservés, pas fusionnés implicitement en une nouvelle catégorie médicale. PAD miroir : BCC 845, ACK 730, NEV 244, SEK 235, SCC 192, MEL 52.

HAM : 7 470 lesion_id, aucun patient_id/phototype. ISIC CSV : patients/lésions/phototypes absents. PAD observé : 1 373 patient_id, 1 641 numéros bruts lesion_id, 1 891 couples patient/lésion; 804 phototypes absents. La logique d’identité PAD ne fusionne plus différents patients ayant le même numéro de lésion. Le Fitzpatrick fourni n’est pas assimilé à une teinte de peau mesurée; aucune estimation sur image.

## Déduplication et candidat

21 paires exactes : HAM 2, ISIC 4, PAD 15. Trois paires ISIC traversent les anciennes partitions officielles train/test. Aucun SHA exact inter-dataset. 22 122 paires perceptuelles non confirmées dans l’ensemble unifié; 3 883 inter-datasets, dont 7 both_hashes, 96 phash_only, 3 780 dhash_only. Aucun de ces candidats n’est supprimé ou déclaré même patient/lésion automatiquement.

Les vues propres contiennent 13 571 représentants déterministes et 21 alias exacts, avec annotations complètes conservées dans le catalogue original. La pondération/déduplication à l’entraînement doit être décidée avant la release définitive.

Le nouveau candidat **HAM seul** maintient ensemble toutes les paires pHash signalées via `split_constraint_group`, sans transformer ces relations en doublons confirmés. Répartition : **7 078 train / 1 474 validation / 1 463 test**, 5 097 / 1 093 / 1 093 composantes. Zéro pHash ni exact traversant les partitions; 7 030 dHash seuls restent à revoir. Les patients HAM restent inconnus. Le candidat 0.2 est conservé; aucun modèle officiel n’a utilisé les candidats, et **aucun test n’a été figé**.

Le rapport HTML de revue montre les 113 paires prioritaires inter-partitions de l’ancien candidat (3 both_hashes + 110 phash_only), images et métadonnées connues, choix explicites et export JSON avec deux noms distincts. Il conserve des propositions locales; aucune décision clinique ou approbation de split n’est fabriquée. Les vignettes restent hors ZIP/Git.

## Confidentialité, licences et limites d’accès

Un tag EXIF GPSInfo est présent dans un fichier PAD, déjà en quarantaine. Coordonnées non lues ni exportées; les originaux restent intacts. Le callback P3 reçoit du RGB sans EXIF. La présence d’un tag n’établit pas que ses valeurs sont renseignées.

Les deux CSV ISIC sont byte-identiques aux fichiers officiels. Le CSV PAD miroir contient les 2 298 IDs d’images locaux, mais diffère du digest éditeur connu; sa provenance reste à examiner. La tentative officielle demeure HTTP 403; une corroboration par un service de métadonnées a rencontré sa limite de scan, sans récupérer les images à nouveau. DDI est absent et exige une inscription/acceptation individuelle par l’utilisateur. Aucun accord n’a été accepté ici. Les sources supplémentaires sont étudiées, pas téléchargées sans justification.

## Réalisation technique et vérifications

| Lot | État vérifié | Suite / limite |
|---|---|---|
| Import local, reprise, CRC/SHA, sécurité ZIP | Réel + synthétique | Pas de copie du ZIP, ni de suppression brute |
| Harmonisation et catalogue unifié | Réel, 13 592 photos | Mapping médical à approuver avec P3 |
| Vues uniques / alias / quarantaine | Réel | Provenance PAD et masques en attente |
| Candidat conservateur / revue | Réel et testé | Règle et cas restants à valider par deux P2 |
| Évaluation, calibration, IC, équité, robustesse | Testé sur fixtures | Pas de prédictions officielles ni d’équité réelle annoncée |
| Export de probabilités P3 par lots | Testé avec callback | Aucun poids torch/ONNX ou prétraitement deviné |
| Dashboard 12 vues | AppTest, données réelles et synthétiques séparées | Pas de capture visuelle navigateur validée |
| MLflow | Run d’audit unifié réel `b3a036bcf23e4d1f95ffaf0332df1efc` | Aucun score de modèle officiel |
| DVC | Environnement séparé, snapshot agrégé puis skip | Avis diskcache ouvert, pas de confinement OS |
| Sécurité core | Aucun avis connu remonté; DVC/diskcache absents | Un scanner sans alerte n’est pas une preuve d’absence de faille |
| Tests complets | **118/118**, 51.81 s, **91.20 %** de couverture (arrondi 91 %) | 110 tests P2 + 8 contrôles réels |
| Installation propre 0.3.0 | 116 paquets, **118/118**, 40.35 s | Windows Python 3.12.14 |
| Ruff, format, MyPy | Réussis, 26 modules typés | MyPy non strict intégral |
| PowerShell | Analyse syntaxique réussie | Linux/Bash non vérifiés |
| Docker / CI distante | Configurations conservées | Moteur Docker indisponible; aucun succès distant annoncé |
| GitHub | REST 404, WRITE non démontré | Aucun push, ticket distant, PR ou merge |

Les comparaisons avec scikit-learn couvrent classes déséquilibrées, scores ex aequo, accuracy/balanced accuracy/F1/MCC/AUC/AP/Brier/NLL. L’écart de NLL aux probabilités 0/1 a été corrigé par l’usage d’epsilon float64; le plancher est documenté. Les seuils restent sélectionnés sur validation; la spécificité obtenue accompagne la sensibilité et ses IC. Les IC groupés et écarts appariés restent conditionnels aux paramètres de validation.

DVC/diskcache sont retirés de pyproject/lock/environnement principal. `tools/dvc` garde un environnement facultatif distinct et ne manipule que le résumé agrégé sans images ni IDs par image. L’avis CVE-2025-69872 / GHSA-w8v5-vhqr-4h9v / PYSEC-2026-2447 demeure sans correctif annoncé. Les manifestes JSON/SHA assurent le versionnement réel indépendamment de ce composant. Aucun cache inconnu ni remote n’a été importé.

## Fichiers et commandes

Nouveaux modules : `local_import.py`, `drive_catalogue.py`, `pair_review.py`, `phase3.py`, `privacy.py`, `p3_export.py`. Modules modifiés : CLI, identités de données, calibration, métriques, version. Dashboard, scripts Windows/Linux, pyproject/lock, pipeline DVC agrégé, environnement DVC séparé et documentation actualisés. Nouveaux tests dans `test_phase3.py` et `tests/real/test_phase3_release.py`. L’inventaire machine donne les empreintes exactes des fichiers livrés.

Commandes exécutées :

```text
python -m pytest tests/p2 --junitxml=reports/verification/phase3-baseline.xml
python -m dermascan.cli data local-phase --archive C:/Users/USER/Downloads/raw.zip --pad-metadata data/acquired/pad_ufes_20/metadata-mirror.csv --expected-sha256 8add9dd8f2156aedf9b9de1d2b8afd2bdf224b20011df392c48bd6cba0c09f5d
uv sync --frozen --group dev --extra acquisition --extra analytics --extra dashboard --extra tracking
uv sync --project tools/dvc --frozen
tools/dvc/.venv/Scripts/dvc repro
python -m pytest tests/p2 tests/real --cov=dermascan --cov-report=json:reports/verification/coverage-v0.3.0.json --junitxml=reports/verification/pytest-v0.3.0.xml
ruff check .
ruff format --check .
mypy
```

Les en-têtes EXIF et vues finales ont aussi été traités par les fonctions Python dédiées après la première exécution réelle du workflow. Aucun recalcul de modèle ni entraînement n’a été fait. Les logs JUnit, dépendances, Bandit, DVC, hash final de l’original, métadonnées MLflow et faits de release sont dans `reports/verification/`. Le rapport de données est dans `reports/real/unified-v0.3.0/`. Les sorties par image restent hors ZIP.

## Tâches restantes précises

1. Deux P2 : revoir les 113 cas prioritaires, les 7 030 candidats dHash traversants et les candidats inter-datasets; approuver ou remplacer la règle conservatrice. Les groupes provisoires ne constituent pas une décision médicale.
2. P2 : valider une provenance exploitable pour les métadonnées/images PAD, traiter le tag GPS dans une copie dérivée autorisée et vérifier la licence des masques. Ne pas modifier les originaux.
3. Utilisateurs autorisés : acquérir DDI individuellement et clarifier les droits de transformations; conserver les accès personnels hors Git.
4. P2/P3/P1 : approuver endpoint/mapping, exclusions, pondération des alias, protocole, préentraînement et indépendance externe. HAM/ISIC sans patients ne permettent pas d’inventer des groupes.
5. P3 : livrer les prédictions de validation/test des mêmes M0–M3 et leur provenance. Le modèle technique optionnel n’a pas été entraîné, car le protocole n’est pas approuvé; le parcours synthétique de bout en bout passe.
6. P2/P1 : recalcul indépendant, évaluation externe/équité, rapport scientifique définitif, fiches et validation collective. Aucun AUROC 0,90 atteint ni résultat clinique n’est revendiqué.
7. Exploitation : valider Linux/Docker/CI sur leurs environnements et rétablir les permissions GitHub avant publication d’une branche/PR en brouillon. Ne jamais fusionner main directement.
8. Cahier des charges spécifique : le PDF fourni initialement reste vide; aucune lecture complète inventée. Les rapports PDF finaux et la conformité formelle TRIPOD+AI/CLAIM ne sont pas déclarés livrés/validés.

La [matrice de traçabilité](REQUIREMENTS_TRACEABILITY.md) distingue développement, synthétique, réel, validation scientifique définitive absente, dépendances P3 et interventions humaines. Les ZIP/patch versionnés et leurs contrôles de contenu sont fournis séparément du catalogue médical.
