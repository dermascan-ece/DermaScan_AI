> **Version actuelle : P2 0.5.0.** Voir [PROGRESS.md](PROGRESS.md), [REPORT_V05.md](REPORT_V05.md), [FREEZE_PROTOCOL.md](FREEZE_PROTOCOL.md) et [INTEGRATION_P3_V05.md](INTEGRATION_P3_V05.md). Les procédures historiques ci-dessous ne remplacent pas le gel à trois approbations et les contrôles de provenance actuels.

> **Situation 0.4.0 :** voir [PROGRESS.md](PROGRESS.md) et [REPORT_V04.md](REPORT_V04.md). Les sections 0.3 ci-dessous décrivent l'historique : les masques sont désormais identifiés et autorisés pour la recherche CC BY-NC 4.0; PAD reste en quarantaine. Candidat actuel : 7 673 / 1 161 / 1 179, non gelé. Paquet P3 et documentation actuelle : [INTEGRATION_P3_V04.md](INTEGRATION_P3_V04.md).

# Tickets P2 prêts à importer

Ces tickets sont préparés localement; **ils n’ont pas été créés sur GitHub**. Les lots techniques livrés sont détaillés dans PROGRESS.md.

| Titre | Responsable | Créneau | Critère de fin | Dépendances |
|---|---|---|---|---|
| P2-A : confirmer HAM10000 et acquérir les données autorisées | P2-A | S1-4 | version, termes, empreintes et effectifs réels consignés; DDI acquis individuellement | accès/accords |
| P2-A/B : revue humaine de l’audit et des doublons | P2-A, revue P2-B | S3-4 | catalogue nettoyé avec décisions, provenance des phototypes et liste des exclusions | acquisition |
| P2-A/B : figer le découpage v1 | P2-A, revue P2-B | S4 | aucun chevauchement connu, manifestes et hashes approuvés par les deux membres | audit |
| P2/P3 : approuver endpoint et correspondances des classes | P2-B + P3 | S4-6 | mapping signé, traitement des diagnostics ambigus et préentraînement documentés | labels sources |
| P2-B : évaluer M0/M1/M2/M3 sur le même test | P2-B | S7-14 | fit sur validation, exports test appariés, rapport complet et rejet | prédictions P3 |
| P2-B : évaluation externe PAD et DDI | P2-B | S7-14 | indépendance vérifiée, paramètres internes figés, groupes et IC correctement interprétés | accords, mapping, IDs |
| P2-B : analyse des écarts et figures finales | P2-B | S13-16 | effectifs, IC, facteurs de confusion et limites présentés; décider du besoin d’IC des écarts | résultats réels |
| P2-A/B + P1 : recalcul indépendant et rapport officiel | P2-A/B | S16-20 | chiffres reproduits par le second membre, rapport relu, exports P4/P5 validés | évaluations réelles |

Chaque ticket doit être clos sur une preuve (artefact, empreinte, commande et relecteur), pas uniquement sur l’existence d’un fichier.

## Tickets prioritaires après l’audit réel du 10 décembre

- P2-A/P2-B : revoir les trois paires « both_hashes » inter-partitions, puis les 110 pHash; documenter les décisions avant toute approbation du test. Le candidat actuel reste non figé.
- P2-A : importer raw.zip après transfert Drive authentifié local; vérifier inventaire, provenance, licences et documents. Le contenu n’a pas été inspecté ici.
- P2-A : résoudre l’accès PAD HTTP 403 et l’autorisation individuelle DDI, sans partage non autorisé.
- P2/P3 : approuver les classes/risques et fournir les prédictions appariées. Les IC des écarts sont maintenant implémentés; leur interprétation réelle reste à faire.
- P1/P2 : rétablir l’authentification GitHub et confirmer WRITE avant publication. Aucun de ces tickets n’a été créé à distance.

## État après livraison 0.3.0

Le ticket d’import raw.zip est réalisé (CRC/SHA, catalogue, audit, originaux intacts). Le ticket de téléchargement des images PAD est remplacé par la revue de provenance des métadonnées miroir et du tag GPS; pas besoin de retélécharger les images. Les tickets ouverts actuels et leurs dépendances figurent dans PROGRESS.md : revue du candidat/7 030 dHash, droits des masques, DDI individuel, mapping/prédictions P3, recalcul humain et publication Git autorisée. Ces tickets restent locaux.
