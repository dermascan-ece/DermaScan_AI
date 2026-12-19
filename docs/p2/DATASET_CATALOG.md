> **Version actuelle : P2 0.5.0.** Voir [PROGRESS.md](PROGRESS.md), [REPORT_V05.md](REPORT_V05.md), [FREEZE_PROTOCOL.md](FREEZE_PROTOCOL.md) et [INTEGRATION_P3_V05.md](INTEGRATION_P3_V05.md). Les procédures historiques ci-dessous ne remplacent pas le gel à trois approbations et les contrôles de provenance actuels.

> **Situation 0.4.0 :** voir [PROGRESS.md](PROGRESS.md) et [REPORT_V04.md](REPORT_V04.md). Les sections 0.3 ci-dessous décrivent l'historique : les masques sont désormais identifiés et autorisés pour la recherche CC BY-NC 4.0; PAD reste en quarantaine. Candidat actuel : 7 673 / 1 161 / 1 179, non gelé. Paquet P3 et documentation actuelle : [INTEGRATION_P3_V04.md](INTEGRATION_P3_V04.md).

# Catalogue des sources

## Disponibilité locale mesurée

| Source | Images acquises | Métadonnées acquises | Usage actuel |
|---|---:|---:|---|
| HAM10000 v4.0 | 10 015 | 10 015 lignes, 7 470 lésions | Audit et découpage candidat; aucun modèle officiel entraîné/évalué |
| ISIC collection 66 | 0 images supplémentaires téléchargées | 10 015 lignes | Contrôle d’IDs/licences; 10 015 IDs communs avec HAM, pas de test externe indépendant |
| PAD-UFES-20 v1 | 2 298 photos locales | 2 298 lignes miroir, non identiques au digest éditeur | Audit descriptif; quarantaine de provenance |
| ISIC 2016 Part 3 | 1 279 photos locales | CSV train/test vérifiés byte-identiques aux fichiers officiels | Externe potentiel; patients/lésions inconnus, doublons source train/test signalés |
| DDI | 0 | Description/accord publics uniquement | Inscription individuelle requise |
| Drive raw.zip | 13 592 photographies, dont HAM déjà acquis | 25 125 fichiers, 10 015 masques, 1 514 AppleDouble; aucun PDF | Import CRC/SHA vérifié, original préservé; 3 sources identifiées |

Le catalogue machine local est `data/unified/v0.3.0/unified_catalogue.parquet`. Il contient HAM, ISIC 2016 et PAD, avec statuts d’usage distincts et provenance explicite. Ce catalogue est un index de provenance, pas une fusion aléatoire autorisant un nouvel entraînement. Les manifestes d’acquisition, inventaires et rapports sont exclus de Git lorsqu’ils contiennent des données par image.

## Sources supplémentaires étudiées, non téléchargées

| Source | Valeur possible | Licence / limites / décision |
|---|---|---|
| [SCIN](https://github.com/google-research-datasets/scin) | Photos cliniques et annotations démographiques diversifiées | Licence SCIN spécifique; annotations estimées/déclarées à distinguer; pas une référence universelle de malignité confirmée. Facultatif après examen du périmètre |
| [Fitzpatrick17k](https://github.com/mattgroh/fitzpatrick17k) | Conditions cliniques et phototypes annotés | CC BY-NC-SA 3.0 annoncée par les auteurs; sources atlas, liens cassés, qualité/duplication à contrôler. Pas de téléchargement systématique; [étude critique de qualité](https://www.nature.com/articles/s41597-025-04382-5) |
| [Derm7pt](https://derm.cs.sfu.ca/Download.html) | Images appariées et critères sémiologiques | Formulaire d’accès; CC BY-NC-ND 4.0. Clarifier les transformations avant intégration; non acquis |
| [BCN20000](https://pmc.ncbi.nlm.nih.gov/articles/PMC11183228/) | Dermoscopie dans des situations difficiles | CC BY 4.0 dans la publication, [Figshare](https://doi.org/10.6084/m9.figshare.24140028). Une partie des labels test est masquée; contrôler chevauchements ISIC avant toute évaluation externe. Non acquis |
| [SIIM-ISIC 2020](https://challenge.isic-archive.com/data/) | Identifiants patients et contexte de nombreuses lésions | Volumes importants, recouvrements possibles et conditions par distribution; pas nécessaire au premier protocole smartphone. Non acquis |

Les effectifs des publications de ces sources ne sont pas présentés comme des effectifs audités localement. Leur valeur ajoutée doit être décidée avant de consommer stockage et temps de nettoyage.
