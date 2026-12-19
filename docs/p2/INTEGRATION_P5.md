> **Version actuelle : P2 0.5.0.** Voir [PROGRESS.md](PROGRESS.md), [REPORT_V05.md](REPORT_V05.md), [FREEZE_PROTOCOL.md](FREEZE_PROTOCOL.md) et [INTEGRATION_P3_V05.md](INTEGRATION_P3_V05.md). Les procédures historiques ci-dessous ne remplacent pas le gel à trois approbations et les contrôles de provenance actuels.

> **Situation 0.4.0 :** voir [PROGRESS.md](PROGRESS.md) et [REPORT_V04.md](REPORT_V04.md). Les sections 0.3 ci-dessous décrivent l'historique : les masques sont désormais identifiés et autorisés pour la recherche CC BY-NC 4.0; PAD reste en quarantaine. Candidat actuel : 7 673 / 1 161 / 1 179, non gelé. Paquet P3 et documentation actuelle : [INTEGRATION_P3_V04.md](INTEGRATION_P3_V04.md).

# Transmission à P5

La page Performances du frontend officiel utilisera les agrégats de `performance_public.json`, les courbes ROC/PR/calibration/risque-couverture et les figures HTML autonomes du rapport. Le dashboard P2 reste un outil d’analyse séparé, sans remplacer le site P5.

Afficher ensemble effectifs, IC, spécificité observée et cible choisie sur validation. Afficher « Indéfinie » pour null, « Effectif insuffisant » pour les groupes concernés, et conserver les limites près des graphiques. Les résultats après rejet ne doivent pas masquer les performances globales.

HAM10000 n’offre pas de phototypes annotés dans la version acquise : aucune courbe réelle de performance par teinte ne peut encore être affichée. Les jeux réels et les démonstrations doivent rester dans des espaces distincts. Aucune image médicale brute ne doit être embarquée dans les ressources du frontend.

P1 peut utiliser `audit_summary.html` et `audit_summary.md` pour présenter les effectifs et limites. Le rapport d’évaluation clinique/expérimental officiel attend les prédictions P3 et la validation croisée P2.

## Mise à jour 0.3.0

P1/P5 peuvent utiliser data_report.html/md et data_summary.json pour montrer les trois sources, 13 592 photos et les statuts de provenance. Le rapport human_review/review.html contient des vignettes et reste local, hors ressources frontend et hors ZIP. Les phototypes du miroir PAD sont des distributions d’annotations en quarantaine, pas des performances d’équité. Les pages de modèles continuent d’afficher « Non évalué ».
