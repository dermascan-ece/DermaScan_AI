# Rapport scientifique P2 0.4.0 — 10 décembre 2026

La reprise de `9d741d9` conserve le socle 0.3.0 et ses données originales. Les 118 tests historiques ont été reproduits avant modification. Aucun modèle officiel n'a été entraîné, aucune performance clinique ni validation humaine n'est produite.

## Population réellement disponible

| Source | Photos lisibles | SHA-256 distincts | Statut |
|---|---:|---:|---|
| HAM10000 | 10 015 | 10 013 | Recherche non commerciale, droits revus |
| ISIC 2016 Part 3 | 1 279 | 1 275 | Droits revus, candidat externe à examiner |
| PAD-UFES-20 local | 2 298 | 2 283 | Quarantaine de provenance |
| Global | **13 592** | **13 571** | Unicité de fichiers, pas de patients |

Tous les SHA des 13 592 photographies ont été recalculés : aucun fichier changé. L'unicité a été calculée globalement; aucun groupe SHA exact ne traverse les datasets. La somme des uniques par source coïncide donc ici avec le total global. Les 21 alias exacts restent traçables; les originaux ne sont pas supprimés. 11 288 fichiers distincts HAM/ISIC ont des droits revus; leur exploitabilité clinique dépend encore du protocole et des chevauchements perceptuels.

L'archive originale de 7 250 511 955 octets conserve son SHA-256 `8add9dd8f2156aedf9b9de1d2b8afd2bdf224b20011df392c48bd6cba0c09f5d`. Les 1 514 AppleDouble sont exclus du pipeline. Aucun PDF ni licence interne n'était présent; les sources officielles externes établissent les droits. Les audits de qualité photographique 0.3 sont réutilisés explicitement après recontrôle des SHA, sans prétendre les avoir recalculés.

HAM : nv 6 705; mel 1 113; bkl 1 099; bcc 514; akiec 327; vasc 142; df 115. ISIC source train : benign 727 / malignant 173; test : 0.0 304 / 1.0 75. PAD miroir : BCC 845; ACK 730; NEV 244; SEK 235; SCC 192; MEL 52. Les codes sources sont conservés sans mapping clinique implicite.

HAM comporte 7 470 identifiants de lésions, aucun identifiant patient ni phototype. ISIC n'a pas ces identifiants dans les CSV fournis. Le miroir PAD comporte 1 373 patients, 1 891 couples patient/lésion et 804 phototypes absents. Aucune annotation démographique n'est estimée sur image. Le tag GPSInfo PAD signalé en 0.3 reste en quarantaine; aucune coordonnée n'est lue/exportée.

## Similarités et charge de revue

Les 7 030 candidats dHash traversants du candidat 0.3 ont été réellement analysés : wHash, SSIM et transformations prédéfinies, ORB/RANSAC, dimensions, identités disponibles et provenance. Ils concernent **1 042 images**, organisées en **52 groupes de navigation**, dont un grand groupe de 895 images/6 928 liens. Aucun lien n'est automatiquement confirmé : **A=0, B=0, C=7 030, D=0** avec les critères conservateurs fixés. Les signaux sont corrélés et ne représentent pas des probabilités indépendantes.

Une file ordonnée, une revue SQLite persistante et un échantillon probabiliste de 60 paires sont disponibles. La calibration humaine est implémentée et testée synthétiquement, mais bloquée faute de deux relecteurs réels. Sa précision réelle est inconnue. Voir [protocole de revue](SIMILARITY_REVIEW.md).

Le benchmark contrôlé de deux exécutions du même code passe de **57,57 s** (cache applicatif vide) à **38,81 s** (1 042 entrées réutilisées), facteur **1,48**; classements identiques. Préparation : 24,15 → 2,72 s; comparaisons : 32,93 → 35,57 s. Les pics RSS de processus sont environ 159 et 200 Mio respectivement; le cache n'améliore pas la mémoire ici. Cache système non purgé, une machine, aucune généralisation de performance. Les figures agrégées sont en `reports/v0.4.0/figures/` (SVG/PNG/PDF).

## Masques et découpage proposé

Les 10 015 masques locaux correspondent octet par octet à la distribution officielle Harvard Dataverse, sous CC BY-NC 4.0. Ils sont décrits comme relus par un dermatologue; la méthode initiale de génération demeure partiellement inconnue. Zéro masque vide, zéro décalage de dimensions, deux entièrement au premier plan et 119 à composantes multiples. Leur utilisation en recherche devient documentée; l'extension segmentation exige encore l'accord de l'équipe. Voir [rapport des masques](MASKS_V04.md).

| Stratégie HAM | Train | Validation | Test | Plus grand groupe provisoire | Liens suspects traversants |
|---|---:|---:|---:|---:|---:|
| Garde pHash, tous les IDs (0.3) | 7 078 | 1 474 | 1 463 | 112 | 7 030 |
| Garde pHash+dHash, tous les IDs | 7 673 | 1 162 | 1 180 | 2 297 | 0 |
| Garde pHash+dHash, fichiers uniques | **7 673** | **1 161** | **1 179** | **2 297** | **0** |

Le candidat proposé est `allhash_guard_unique`. Les deux alias HAM ne sont plus pondérés deux fois, leurs liens demeurent conservés. Le candidat 0.3 avait volontairement gardé les 10 015 IDs avec les fichiers identiques dans un même groupe. Aucune fuite exacte en résultant n'était signalée, mais cela pouvait surpondérer ces fichiers.

Le grand groupe conservateur impose une répartition proche de 76,6/11,6/11,8 plutôt que 70/15/15. Tous les choix sont comparés sur les effectifs, classes, groupes et chevauchements, jamais sur une performance test. Les responsables doivent accepter cette perte de flexibilité ou revoir les liens. Zéro lien connu traversant n'est pas une garantie d'indépendance patient ou de couverture exhaustive des similarités. **Aucun test n'est gelé.**

Le [Data Package P3](INTEGRATION_P3_V04.md) est généré et vérifié : test sans labels, poids de classes issus uniquement du train, validation séparée par groupes en 589 tuning / 572 calibration. Son chargement par un véritable PyTorch CPU DataLoader a été exécuté, sans entraînement. Le paquet reste bloqué pour l'entraînement avant approbation.

## Conclusions à transmettre à P1, P4 et P5

P1 dispose d'une infrastructure et de résultats d'audit réels, pas d'un modèle cliniquement validé. La revue croisée, le mapping clinique, l'approbation du candidat, l'accès DDI et les prédictions P3 restent des dépendances explicites. PAD reste en quarantaine malgré les noms correspondants; voir [rapport de provenance](PAD_ISIC_V04.md).

P4 conserve le contrat de prédiction et fournit ultérieurement version/empreinte des poids, prétraitement et latence CPU. Les métriques P2 doivent être recalculées sur les mêmes références approuvées. P5 peut afficher les agrégats d'audit, droits et limites; ses pages modèles doivent afficher « Non évalué ». Aucune photo ni donnée individuelle ne doit être publiée via `/metrics` ou un rapport public.

L'évaluation, les IC groupés, les comparaisons appariées, calibration, rejet, sous-groupes et robustesse sont testés sur des fixtures. Aucune métrique réelle de classification, segmentation ou équité n'est calculable sans prédictions et annotations appropriées. Les résultats d'audit ne doivent pas être présentés comme une validation scientifique finale.
