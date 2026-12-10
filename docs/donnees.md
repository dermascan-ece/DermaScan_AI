# Jeux de données — vérification du 10 décembre 2026

Les effectifs mesurés sont séparés des effectifs annoncés par les publications. Aucun jeu médical n’est inclus dans Git. Voir le [catalogue détaillé](p2/DATASET_CATALOG.md), les [licences](p2/DATA_LICENSES.md) et le [guide P2](p2/README.md).

| Source | Disponibilité locale vérifiée | Droits / limite |
|---|---|---|
| HAM10000 Dataverse v4.0 | 10 015 images acquises, toutes lisibles; 7 470 lésions; deux groupes de doublons exacts | CC BY-NC 4.0, conditions vérifiées sur l’API officielle; attribution et usage non commercial |
| ISIC collection 66 | 10 015 lignes de métadonnées, toutes recouvrant les IDs HAM; pas d’images supplémentaires | CC-BY-NC pour les lignes acquises; aucune indépendance externe |
| PAD-UFES-20 v1 | Aucun fichier de données acquis; plan et licence vérifiés, transfert HTTP 403 | CC BY 4.0. Effectif publié 2 298 images : non audité ici |
| DDI | Aucune acquisition | Accord individuel Stanford requis, restrictions de redistribution/dérivés; aucun accord accepté |
| raw.zip Drive | Métadonnées vérifiées, 7 250 511 955 octets; contenu inconnu | Provenance et licence inconnues, quarantaine; connecteur limité à 256 MiB |
| SCIN, Fitzpatrick17k, Derm7pt, BCN20000, SIIM-ISIC | Sources étudiées, pas de téléchargement revendiqué | Termes et bénéfices spécifiques dans le catalogue; pas de fusion automatique |

HAM ne fournit aucun identifiant patient ni phototype dans la distribution acquise. Les regroupements utilisent les lésions et les relations connues; ils ne prouvent pas l’absence de patients partagés. Aucune teinte de peau n’est estimée à partir des images.

Le découpage HAM proposé compte 6 998 / 1 503 / 1 514 images en entraînement / validation / test. Il est **non figé**, en attente de revue des similarités inter-partitions, des exclusions et des classes avec P3. La présence d’une image dans un catalogue global n’autorise pas son entraînement.

Sources officielles : [HAM10000](https://doi.org/10.7910/DVN/DBW86T), [PAD-UFES-20](https://data.mendeley.com/datasets/zr7vgbcyr2/1), [DDI](https://ddi-dataset.github.io/), [ISIC collection 66](https://api.isic-archive.com/collections/66/). Manifestes, digests et preuves d’exécution restent locaux dans `data/` et `reports/`.
