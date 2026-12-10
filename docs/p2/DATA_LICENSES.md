> **Version actuelle : P2 0.5.0.** Voir [PROGRESS.md](PROGRESS.md), [REPORT_V05.md](REPORT_V05.md), [FREEZE_PROTOCOL.md](FREEZE_PROTOCOL.md) et [INTEGRATION_P3_V05.md](INTEGRATION_P3_V05.md). Les procédures historiques ci-dessous ne remplacent pas le gel à trois approbations et les contrôles de provenance actuels.

> **Situation 0.4.0 :** voir [PROGRESS.md](PROGRESS.md) et [REPORT_V04.md](REPORT_V04.md). Les sections 0.3 ci-dessous décrivent l'historique : les masques sont désormais identifiés et autorisés pour la recherche CC BY-NC 4.0; PAD reste en quarantaine. Candidat actuel : 7 673 / 1 161 / 1 179, non gelé. Paquet P3 et documentation actuelle : [INTEGRATION_P3_V04.md](INTEGRATION_P3_V04.md).

# Données et licences — mise à jour 0.3.0

| Source identifiée dans raw.zip | Observations mesurées | Provenance / droits / décision |
|---|---|---|
| HAM10000 | 10 015 photographies, 7 470 lesion_id, 10 013 SHA uniques | Octets identiques à la copie Dataverse v4.0 acquise; CC BY-NC 4.0, attribution requise. Copie déjà présente réutilisée sans nouvelle écriture |
| ISIC 2016 Part 3 | 900 photographies source train + 379 source test; 1 275 SHA uniques | Les deux CSV sont byte-identiques aux fichiers officiels. [Site du challenge](https://challenge.isic-archive.com/data/) : CC0. Patients/lésions inconnus; trois paires exactes entre anciennes partitions, indépendance à examiner |
| PAD-UFES-20 | 2 298 PNG; 2 283 SHA uniques | Licence officielle [CC BY 4.0](https://data.mendeley.com/datasets/zr7vgbcyr2/1). Les images locales correspondent exactement aux 2 298 noms du CSV miroir, mais aucun digest officiel par image n’a été obtenu. **Quarantaine de provenance** |
| Masques HAM | 10 015 PNG binaires lisibles, non vides, 600 × 450; deux entièrement blancs | Les noms sont appariés à HAM; la licence des annotations de segmentation n’est pas établie par celle des photographies. Quarantaine, aucun entraînement avec ces masques |
| AppleDouble | 1 514 fichiers techniques, dont certains suffixés jpg/png | Magic AppleDouble vérifié; pas des photographies. Les noms ISIC2018 dans ces ressources ne prouvent pas la présence d’un quatrième dataset |

Aucun PDF, README, contrat ou fichier de licence n’était présent dans l’archive. HAM10000_metadata, sans extension, contient un CSV et a été identifié comme tel. L’archive originale est conservée dans Downloads, SHA-256 `8add9dd8f2156aedf9b9de1d2b8afd2bdf224b20011df392c48bd6cba0c09f5d`.

## Métadonnées PAD

La récupération officielle du seul CSV reste HTTP 403. Une petite copie redistribuée publiquement sous les droits CC BY 4.0 a été acquise depuis [TalhaK-20, Data/metadata.csv](https://github.com/TalhaK-20/Skin-Lesion-Metadata-VS-Multimodal-DL/blob/main/Data/metadata.csv) : 307 249 octets, SHA-256 `2ebf3a473889e4c3f69a040595f22840a84f245ddf4f349d11e7e11791a83db2`.

Le digest éditeur connu est `14d145235cedb022548257acb0d84dcd949e2c916f65d2baa7c38ed5339e9527` (316 209 octets). Les fichiers ne sont pas déclarés identiques. Une corroboration indépendante par l’API de métadonnées Hugging Face a été interrompue au-delà des premières pages par la limite de lecture du service (422). Aucun corpus d’images supplémentaire n’a été téléchargé. La provenance reste à examiner; les statistiques des classes/phototypes sont celles de la copie effectivement lue, pas une validation médicale du miroir.

Le CSV observé comporte 1 373 patient_id, 1 641 numéros bruts lesion_id et 1 891 couples patient/lésion; 804 valeurs fitspatrick sont absentes. Le code évite de relier deux patients sur le seul numéro brut de lésion. Un tag EXIF GPSInfo a été détecté dans une photo PAD; coordonnées non lues/exportées, original préservé et photo maintenue en quarantaine.

## Sources encore absentes ou étudiées

DDI est absent de raw.zip. L’utilisateur doit suivre le lien officiel [AIMI depuis DDI](https://ddi-dataset.github.io/), s’inscrire individuellement, examiner et accepter lui-même l’accord. Aucun accord n’a été accepté ici. Usage de recherche non commerciale, aucune redistribution ni partage de lien; dérivés à clarifier avant transformations. Après autorisation, importer la distribution locale et vérifier le schéma par `data prepare ddi --help`; conserver l’accord et la version localement, jamais les liens personnels dans Git.

ISIC collection 66 reste un recouvrement complet HAM (10 015 métadonnées); aucune seconde copie d’images nécessaire. SCIN, Fitzpatrick17k, Derm7pt, BCN20000 et SIIM-ISIC restent des sources étudiées dans DATASET_CATALOG.md; leur téléchargement n’a pas été justifié tant que les données déjà disponibles demandent encore une revue. DDI ne peut être remplacé par des phototypes estimés.

Les 11 288 fichiers photographiques uniques aux droits revus ne sont pas 11 288 exemples validés pour un test clinique. La définition des classes, les exclusions, le préentraînement et le protocole doivent être revus avec P3/P1 et les deux P2.

## Preuve spécifique des masques — 0.4.0

[Dataverse officiel](https://doi.org/10.7910/DVN/DBW86T), v4, fichier 3838943 : 10 808 743 octets, MD5 officiel vérifié, SHA local `6d88d7df8cc806c938932939d50c17fb9ad206c143343e4702c81cf3453c1e7a`. Les 10 015 masques sont byte-identiques aux membres officiels; AppleDouble exclu. Distribution CC BY-NC 4.0, curation annoncée par un dermatologue; attribuer Tschandl et al. 2020. La quarantaine de licence spécifique peut être levée pour la recherche documentée; l'extension segmentation reste soumise au protocole équipe, sans prétendre une validation médicale indépendante. Voir MASKS_V04.md.
