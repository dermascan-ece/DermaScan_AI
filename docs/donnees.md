# Données — P2 0.3.0, 10 décembre 2026

Le [catalogue](p2/DATASET_CATALOG.md), les [licences](p2/DATA_LICENSES.md) et le [bilan](p2/PROGRESS.md) distinguent disponibilités mesurées, provenance et validation scientifique.

| Source locale | Photographies | SHA uniques | Usage |
|---|---:|---:|---|
| HAM10000 v4.0 | 10 015 | 10 013 | Droits revus, candidats de split en attente de l’équipe |
| ISIC 2016 Part 3 | 1 279 | 1 275 | Droits CC0 et CSV officiels vérifiés; indépendance clinique non démontrée |
| PAD-UFES-20 | 2 298 | 2 283 | CC BY 4.0; métadonnées miroir en quarantaine de provenance |
| Total | 13 592 | 13 571 | Aucun résultat de modèle officiel |

Le total ne recompte pas les 10 015 copies HAM de Drive : elles sont identiques aux fichiers officiels déjà présents et ont été réutilisées. Il n’inclut pas les 10 015 masques ni les 1 514 fichiers AppleDouble. Les masques sont en quarantaine de licence spécifique. Aucun PDF ni README/licence dans l’archive.

DDI est absent; accord individuel nécessaire. Les 10 015 métadonnées ISIC collection 66 recouvrent HAM et n’ajoutent aucun externe indépendant. SCIN/Fitzpatrick17k/Derm7pt/BCN/SIIM sont étudiés, pas téléchargés systématiquement.

HAM ne fournit ni patient_id ni phototype. ISIC 2016 ne fournit pas d’identifiants patient/lésion dans les deux CSV. Le CSV PAD observé contient 1 373 patients, 1 641 numéros bruts de lésion, 1 891 couples patient/lésion et 804 phototypes absents. Aucune annotation n’a été estimée depuis l’apparence. Un tag GPSInfo PAD a été signalé sans lecture des coordonnées.

Le candidat HAM conservateur (7 078 / 1 474 / 1 463) reste non figé, sans pHash signalé traversant les partitions; 7 030 candidats dHash seuls restent à revoir. Les contraintes provisoires ne confirment pas une même lésion et les identités patient inconnues empêchent une garantie d’indépendance à ce niveau.
