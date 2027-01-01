# DermaScan AI

Aide à l'orientation de lésions cutanées à partir d'une photo : un site web envoie l'image à une API (FastAPI) qui renvoie une catégorie de lésion, un niveau d'incertitude et une recommandation de consulter ou non.

> ⚠️ **DermaScan est un projet pédagogique expérimental. Ce n'est pas un dispositif médical et il ne remplace pas un diagnostic. En cas de doute sur une lésion, consultez un dermatologue.**

## Objectifs

- Comparer plusieurs modèles sur les mêmes données de test (voir ci-dessous).
- Évaluer sérieusement : sensibilité à spécificité fixée (mélanome en priorité), AUC par catégorie, calibration, taux de rejet, intervalles de confiance, résultats par teinte de peau et par type d'image.
- Fournir une API et un site simples, avec une réponse en moins de 3 s sur CPU.

## Modèles

| Modèle | Description |
|--------|-------------|
| M0 | Régression logistique sur caractéristiques (référence) |
| M1 | CNN pré-entraîné |
| M2 | Transformer de vision |
| M3 | PanDerm, selon l'accès aux poids |

## Données

| Jeu | Usage |
|-----|-------|
| HAM10000 | Entraînement, validation, test (découpage par `lesion_id`) |
| PAD-UFES-20 | Évaluation externe |
| DDI | Évaluation externe |
| Archive ISIC | Selon les licences |

Les images ne sont **pas** versionnées dans ce dépôt (licences, taille). Voir [docs/](docs/donnees.md) pour l'accès et les licences : `docs/donnees.md`.

## Structure du dépôt

```
docs/          cahier des charges, rapport d'audit, rapport d'évaluation, fiche du modèle
data/          données locales (non versionnées)
notebooks/     audit des données, évaluation
src/models/    entraînement et inférence
src/api/       API FastAPI
src/evaluation/ métriques et évaluation
frontend/      site web (HTML/CSS/JS)
tests/         tests unitaires, d'intégration et de bout en bout
```

## Installation

Version de Python utilisée pour le développement : 3.14.7.

```bash
git clone https://github.com/dermascan-ece/DermaScan_AI.git
cd DermaScan_AI
python -m venv .venv
```

Activer l'environnement :

```powershell
.venv\Scripts\Activate.ps1      # Windows (PowerShell)
```

```bash
source .venv/bin/activate       # macOS / Linux
```

Installer les dépendances :

```bash
pip install -r requirements.txt       # API seule
pip install -r requirements-dev.txt   # complet : entraînement, évaluation, tests (inclut requirements.txt)
```

## Lancer l'API

L'API (issue P4) est en cours de revue. Les commandes ci-dessous valent une fois ses branches fusionnées dans `main`. Sans modèle chargé, `POST /analyze`, `GET /model-info` et `GET /metrics` répondent `503`.

```bash
uvicorn src.api.main:app --reload
```

Puis ouvrir la documentation interactive sur http://127.0.0.1:8000/docs.

Tests :

```bash
pytest
```

Routes : `GET /health`, `POST /analyze`, `GET /model-info`, `GET /metrics`. Le contrat est décrit dans [docs/interface.md](docs/interface.md).

Poids du modèle : à télécharger depuis [Google drive](https://drive.google.com/drive/folders/1LtavU03EO1PNIopt2MtsSTckRvAjv_Pl?usp=drive_link) et à placer dans `data/raw`.

## Organisation de l'équipe

| Rôle | Responsable |
|------|-------------|
| P1 Coordination, documentation et qualité | Monteiro Marie-Christy |
| P2 Données et évaluation | Nikiema Benji et Monteiro Marie-Christy|
| P3 Modélisation | Mouchili Nabil et Kemayou Childeric |
| P4 Backend FastAPI | Mouchili Nabil et Kemayou Childeric |
| P5 Frontend | Sybel Ashley et Nikiema Benji |

### Règles de travail

- `main` est protégée : toute modification passe par une branche et une pull request, relue par au moins une personne.
- Branches : `type/sujet` (ex. `data/audit-ham10000`, `api/route-analyze`).
- Messages de commit : en français, à l'impératif, une ligne claire.
- Les tâches sont suivies dans les *issues* GitHub.

## Statut

Projet en cours. Cahier des charges : version 0.2 (10 décembre 2026). Conception UML faite (livrable 2) ; audit des données et code d'évaluation en cours (P2).

## Licence

`MIT License`. Les jeux de données conservent leurs propres licences.
