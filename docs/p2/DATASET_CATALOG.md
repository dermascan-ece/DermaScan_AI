# Catalogue des sources

## Disponibilité locale mesurée

| Source | Images acquises | Métadonnées acquises | Usage actuel |
|---|---:|---:|---|
| HAM10000 v4.0 | 10 015 | 10 015 lignes, 7 470 lésions | Audit et découpage candidat; aucun modèle officiel entraîné/évalué |
| ISIC collection 66 | 0 images supplémentaires téléchargées | 10 015 lignes | Contrôle d’IDs/licences; 10 015 IDs communs avec HAM, pas de test externe indépendant |
| PAD-UFES-20 v1 | 0 | Inventaire public des fichiers et empreinte du ZIP | Accès aux fichiers bloqué par 403 |
| DDI | 0 | Description/accord publics uniquement | Inscription individuelle requise |
| Drive raw.zip | Inconnu | Métadonnées Drive uniquement : 7 250 511 955 octets | Contenu non téléchargé, aucune hypothèse de composition validée |

Le catalogue machine local est `data/unified/v1/unified_catalogue.parquet`. Il contient actuellement HAM seulement. Ce catalogue est un index de provenance, pas une fusion aléatoire autorisant un nouvel entraînement. Les manifestes d’acquisition, inventaires et rapports sont exclus de Git lorsqu’ils contiennent des données par image.

## Sources supplémentaires étudiées, non téléchargées

| Source | Valeur possible | Licence / limites / décision |
|---|---|---|
| [SCIN](https://github.com/google-research-datasets/scin) | Photos cliniques et annotations démographiques diversifiées | Licence SCIN spécifique; annotations estimées/déclarées à distinguer; pas une référence universelle de malignité confirmée. Facultatif après examen du périmètre |
| [Fitzpatrick17k](https://github.com/mattgroh/fitzpatrick17k) | Conditions cliniques et phototypes annotés | CC BY-NC-SA 3.0 annoncée par les auteurs; sources atlas, liens cassés, qualité/duplication à contrôler. Pas de téléchargement systématique; [étude critique de qualité](https://www.nature.com/articles/s41597-025-04382-5) |
| [Derm7pt](https://derm.cs.sfu.ca/Download.html) | Images appariées et critères sémiologiques | Formulaire d’accès; CC BY-NC-ND 4.0. Clarifier les transformations avant intégration; non acquis |
| [BCN20000](https://pmc.ncbi.nlm.nih.gov/articles/PMC11183228/) | Dermoscopie dans des situations difficiles | CC BY 4.0 dans la publication, [Figshare](https://doi.org/10.6084/m9.figshare.24140028). Une partie des labels test est masquée; contrôler chevauchements ISIC avant toute évaluation externe. Non acquis |
| [SIIM-ISIC 2020](https://challenge.isic-archive.com/data/) | Identifiants patients et contexte de nombreuses lésions | Volumes importants, recouvrements possibles et conditions par distribution; pas nécessaire au premier protocole smartphone. Non acquis |

Les effectifs des publications de ces sources ne sont pas présentés comme des effectifs audités localement. Leur valeur ajoutée doit être décidée avant de consommer stockage et temps de nettoyage.
