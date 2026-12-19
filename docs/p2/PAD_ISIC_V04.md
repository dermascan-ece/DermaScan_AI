# PAD-UFES-20 et ISIC 2016 : décisions de provenance

## PAD : maintien justifié de la quarantaine

[Distribution officielle Mendeley, version 1](https://data.mendeley.com/datasets/zr7vgbcyr2/1), CC BY 4.0. Les 2 298 noms locaux correspondent au CSV miroir inspecté, avec six codes BCC/ACK/MEL/NEV/SCC/SEK. Le compte seul ne prouve pas l'authenticité des pixels ou annotations. Les 15 paires exactes locales ne sont pas supprimées dans les originaux; 2 283 SHA distincts.

Le CSV miroir fait 307 249 octets, SHA `2ebf3a473889e4c3f69a040595f22840a84f245ddf4f349d11e7e11791a83db2`. Le digest éditeur connu est `14d145235cedb022548257acb0d84dcd949e2c916f65d2baa7c38ed5339e9527`, 316 209 octets. L'identité des deux versions n'est donc pas établie; ni les fins de ligne ni une différence bénigne ne sont supposées expliquer l'écart.

Les tentatives 0.4 de téléchargement public du seul CSV rencontrent HTTP 403 et une page de contrôle Cloudflare. Les URL publiques d'archive renvoient AccessDenied; une redirection S3 de région a été suivie normalement, sans permettre l'accès. Ce constat est un blocage de l'accès automatisé actuel, pas une preuve que le dataset est devenu privé. Les preuves sont dans `reports/v0.4.0/sources/pad_*.json`. Aucun contrôle n'a été contourné, aucune nouvelle copie d'images acquise.

Pour proposer une levée de quarantaine, obtenir depuis l'éditeur le CSV versionné et vérifier ses octets/digest; comparer les valeurs par image et documenter toutes les divergences au miroir. Vérifier également l'authenticité des images locales avec la distribution officielle ou des empreintes éditeur, puis les annotations/relations et le traitement du tag EXIF signalé. Une comparaison des noms ne suffit pas à ce deuxième point. Conserver source, version, licence, SHA et décision des responsables.

Le futur usage privilégié est externe, clinique, avec groupes patient puis couples patient/lésion. Les 1 641 numéros bruts de lésion ne sont pas globaux : 1 891 couples sont observés. Les phototypes du miroir sont des annotations de Fitzpatrick, pas des mesures automatiques de teinte. Les 804 absents restent absents. Aucun entraînement/score externe PAD autorisé par le seul fait de ces statistiques.

## ISIC : fusion historique à rendre explicite

Les [données ISIC 2016 du challenge](https://challenge.isic-archive.com/data/) correspondent ici à la tâche Part 3 de classification : 900 images d'entraînement et 379 de test. Les deux CSV locaux ont été comparés octet par octet aux fichiers officiels en 0.3; leurs preuves restent conservées. Les codes source `benign`/`malignant` et `0.0`/`1.0` désignent l'annotation binaire du challenge; ne pas les transformer en sept catégories HAM ni assimiler automatiquement cette cible à toute malignité cutanée.

Ces anciennes partitions ont été réunies dans l'archive. Quatre paires exactes sont observées, dont trois traversent l'ancien train/test; 1 275 SHA distincts. Aucune identité patient/lésion n'est disponible dans ces CSV. Aucun SHA exact HAM–ISIC n'est retrouvé globalement; cela n'exclut ni recadrages ni photos différentes d'une même lésion. Les 3 883 candidats perceptuels inter-datasets du catalogue global (toutes paires de sources confondues) restent des hypothèses non confirmées. La revue doit les traiter avant un test externe final.

ISIC 2016 reste un candidat externe dermoscopique et de robustesse, séparé du train HAM. L'ajouter au train supprimerait sa valeur comme validation externe indépendante dans ce protocole; toute autre étude exige une nouvelle version et un test différent. Les anciens résultats du challenge ne sont pas des références directement comparables à notre candidat interne.

Les 10 015 masques acquis concernent HAM, pas les 1 279 photos ISIC 2016. Une étude de segmentation ISIC nécessiterait les masques officiels de la tâche dédiée et leurs correspondances/droits vérifiés. Aucun résultat de segmentation ISIC n'est revendiqué. La présence possible de corpus ISIC/HAM dans le préentraînement des modèles fondation doit être documentée par P3 avant de qualifier ces tests d'indépendants.
