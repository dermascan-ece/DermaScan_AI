> **Version actuelle : P2 0.5.0.** Voir [PROGRESS.md](PROGRESS.md), [REPORT_V05.md](REPORT_V05.md), [FREEZE_PROTOCOL.md](FREEZE_PROTOCOL.md) et [INTEGRATION_P3_V05.md](INTEGRATION_P3_V05.md). Les procédures historiques ci-dessous ne remplacent pas le gel à trois approbations et les contrôles de provenance actuels.

> **Situation 0.4.0 :** voir [PROGRESS.md](PROGRESS.md) et [REPORT_V04.md](REPORT_V04.md). Les sections 0.3 ci-dessous décrivent l'historique : les masques sont désormais identifiés et autorisés pour la recherche CC BY-NC 4.0; PAD reste en quarantaine. Candidat actuel : 7 673 / 1 161 / 1 179, non gelé. Paquet P3 et documentation actuelle : [INTEGRATION_P3_V04.md](INTEGRATION_P3_V04.md).

# Fiche des données et limites scientifiques — 0.3.0

Cette fiche décrit une release d’audit académique, pas un dispositif médical ni un dataset cliniquement validé.

## Composition et provenance

Trois sources observées, 13 592 photos lisibles : HAM 10 015, ISIC2016 1 279, PAD 2 298. SHA uniques : 13 571. Les copies HAM officielles identiques sont réutilisées. Les masques de segmentation (10 015) et les ressources AppleDouble (1 514) sont séparés. DDI absent. Les annotations originales sont conservées; aucune race, origine ethnique, teinte ou diagnostic n’est estimé à partir de l’apparence.

Sources/licences/digests : DATA_LICENSES.md. Les deux CSV ISIC sont identiques aux fichiers officiels; le CSV PAD miroir diffère du digest éditeur et reste en quarantaine. Les masques ont une licence spécifique non établie. La présence d’un tag GPS dans PAD impose une revue de confidentialité sur une copie autorisée; aucun original n’a été modifié.

## Collecte et représentativité

Les modalités diffèrent : dermoscopie pour HAM/ISIC et photos cliniques pour PAD. Les populations, appareils et modes de recrutement sont ceux des sources, pas un échantillonnage organisé par ce projet. Aucun effet de généralisation ou de causalité n’est démontré. Les identités patient sont absentes de HAM et des deux CSV ISIC. PAD fournit des identifiants pseudonymes dans la copie observée; les numéros de lésion ne sont pas uniques entre patients.

## Préparation et usages

Les indicateurs de flou/luminosité/contraste/exposition sont des signaux techniques non validés cliniquement. Les doublons exacts donnent des alias et vues propres; les autres similarités restent des propositions. Le candidat HAM maintient les pHash suspects ensemble par précaution, sans confirmer une même lésion. Aucun test final gelé, aucun modèle officiel entraîné/évalué. Les externes restent séparés et la quarantaine bloque les usages finaux.

Usages envisagés : recherche académique, audit, évaluation après protocole approuvé. Usages non justifiés : diagnostic individuel, triage clinique opérationnel, décision de prise en charge, inférence de caractéristiques démographiques, publication de vignettes ou métadonnées par image sans revue des droits et de confidentialité.

## Points de contrôle inspirés de TRIPOD+AI, CLAIM et Datasheets

| Information à rapporter | Disponible | Manque pour un rapport définitif |
|---|---|---|
| Sources, versions et critères d’éligibilité | Licences et provenance décrites, SHA, effectifs réels | Validation PAD/masques et exclusions médicales |
| Définition des classes et référence clinique | Labels source préservés | Endpoint/mapping et limites de référence à approuver avec P3 |
| Unité d’analyse et indépendance | Lésions HAM, identités PAD disponibles dans miroir, groupes exacts | Patients HAM/ISIC inconnus, cas suspects et préentraînement |
| Partition et prévention des fuites | Candidat versionné, hash, contraintes connues testées | Approbation par deux P2, règle conservatrice, revue inter-datasets |
| Données manquantes et sous-groupes | Nulls et distributions explicites | Pas de phototypes HAM/ISIC; PAD limité et en quarantaine |
| Description du modèle et entraînement | Contrat de prédictions stable | Modèles officiels P3, architecture/poids/prétraitement et provenance |
| Calibration, seuils, métriques, IC | Code testé et méthodes documentées | Résultats réels et recalcul indépendant |
| Validation externe et biais | Manifestes séparés, garde-fous et méthodes | Autorisation DDI, indépendance et prédictions réelles |
| Accès, sécurité, reproductibilité | Locks, tests, rapports, audit sécurité et confidentialité | Linux/Docker/CI distante, recette collective |

Cette checklist aide la rédaction; elle ne revendique pas une conformité formelle aux recommandations. La fiche du modèle officiel et le rapport final relèvent de la validation collective P1/P2/P3 après livraison des modèles.
