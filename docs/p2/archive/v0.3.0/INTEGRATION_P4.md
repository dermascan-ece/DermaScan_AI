# Transmission à P4

Consommer `performance_public.json` après une évaluation officielle approuvée. Le JSON Schema versionné est dans `docs/p2/metrics.schema.json`; chaque évaluation le réexporte. Les champs principaux sont model_version, dataset_version, endpoint, metrics, thresholds, calibration, rejection_rate, confidence_intervals, subgroup_metrics, limitations et evaluation_date.

Le moteur exporte seulement les agrégats autorisés vers le fichier public; erreurs par image, champs nouveaux non explicitement autorisés et hashes de fichiers d’entrée restent locaux. Les données d’audit ne doivent pas être présentées comme des performances de modèle.

Une valeur null signifie indéfinie/indisponible. `synthetic=true` impose une mention visible de démonstration. La route `/metrics` ne doit pas servir un rapport synthétique comme version déployée. Le choix du modèle officiel et le branchement des routes `/metrics` et `/model-info` restent des tâches P3/P4.

Aucun JSON de performance réelle M0–M3 n’existe encore. L’absence doit être rendue comme « Non évalué », sans valeurs par défaut trompeuses.

## Mise à jour 0.3.0

Les effectifs désormais disponibles sont ceux de reports/shareable/data_summary.json (agrégats de données seulement) : 3 sources et 13 592 photos, sans performance de modèle. Ce fichier peut servir à afficher le statut d’acquisition, séparément de /metrics. Les 2 298 photos PAD restent en quarantaine et le candidat n’est pas approuvé; aucun score de risque clinique réel ne doit être fabriqué depuis ces effectifs.
