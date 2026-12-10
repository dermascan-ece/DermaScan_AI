> **Version actuelle : P2 0.5.0.** Voir [PROGRESS.md](PROGRESS.md), [REPORT_V05.md](REPORT_V05.md), [FREEZE_PROTOCOL.md](FREEZE_PROTOCOL.md) et [INTEGRATION_P3_V05.md](INTEGRATION_P3_V05.md). Les procédures historiques ci-dessous ne remplacent pas le gel à trois approbations et les contrôles de provenance actuels.

> **Situation 0.4.0 :** voir [PROGRESS.md](PROGRESS.md) et [REPORT_V04.md](REPORT_V04.md). Les sections 0.3 ci-dessous décrivent l'historique : les masques sont désormais identifiés et autorisés pour la recherche CC BY-NC 4.0; PAD reste en quarantaine. Candidat actuel : 7 673 / 1 161 / 1 179, non gelé. Paquet P3 et documentation actuelle : [INTEGRATION_P3_V04.md](INTEGRATION_P3_V04.md).

# Transmission à P4

Consommer `performance_public.json` après une évaluation officielle approuvée. Le JSON Schema versionné est dans `docs/p2/metrics.schema.json`; chaque évaluation le réexporte. Les champs principaux sont model_version, dataset_version, endpoint, metrics, thresholds, calibration, rejection_rate, confidence_intervals, subgroup_metrics, limitations et evaluation_date.

Le moteur exporte seulement les agrégats autorisés vers le fichier public; erreurs par image, champs nouveaux non explicitement autorisés et hashes de fichiers d’entrée restent locaux. Les données d’audit ne doivent pas être présentées comme des performances de modèle.

Une valeur null signifie indéfinie/indisponible. `synthetic=true` impose une mention visible de démonstration. La route `/metrics` ne doit pas servir un rapport synthétique comme version déployée. Le choix du modèle officiel et le branchement des routes `/metrics` et `/model-info` restent des tâches P3/P4.

Aucun JSON de performance réelle M0–M3 n’existe encore. L’absence doit être rendue comme « Non évalué », sans valeurs par défaut trompeuses.

## Mise à jour 0.3.0

Les effectifs désormais disponibles sont ceux de reports/shareable/data_summary.json (agrégats de données seulement) : 3 sources et 13 592 photos, sans performance de modèle. Ce fichier peut servir à afficher le statut d’acquisition, séparément de /metrics. Les 2 298 photos PAD restent en quarantaine et le candidat n’est pas approuvé; aucun score de risque clinique réel ne doit être fabriqué depuis ces effectifs.
