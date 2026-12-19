# NextGen 4.0 — baseline backend

La branche `feat/benji-v4-backend` part de `90b59a5` et fournit le point de départ backend pour la collaboration.

- API FastAPI : `src/dermascan/research_api.py`
- Génération déterministe du contrat : `python scripts/generate-openapi.py --output <path>/openapi.json`
- Vérification locale : `GET /api/v1/health`, `GET /api/openapi.json`
- Audience : `DERMASCAN_RESEARCH_AUDIENCE=p2|p3` ; valeur invalide refusée au démarrage.
- Le mode synthétique est utilisé pour les essais locaux ; les données réelles restent liées aux références et aux contrôles d’intégrité.

Ce baseline n’ajoute aucune route et ne modifie aucun découpage médical.
