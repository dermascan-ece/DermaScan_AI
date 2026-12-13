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

```bash
git clone "https://github.com/dermascan-ece/DermaScan_AI.git"
cd DermaScan-AI
python -m venv .venv
source .venv/bin/activate          # Windows (PowerShell) : .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt   # complet (entraînement, évaluation)
# ou : pip install -r requirements.txt  # API seule
```

## Lancer l'API

```bash
uvicorn [à compléter : module]:app --reload
```

Routes prévues : `POST /analyze`, `GET /health`, `GET /model-info`, `GET /metrics`, documentation interactive sur `GET /docs`.

Le fichier Drive historique est une archive de données, pas un modèle officiel vérifié. Les poids et leur prétraitement seront fournis par P3 avec leur provenance; ne pas les confondre avec `raw.zip`.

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

### P2 : données et évaluation

Le moteur P2, sa CLI, ses tests et son dashboard local sont documentés dans [docs/p2/README.md](docs/p2/README.md). Installation indépendante des dépendances API/entraînement :

```bash
uv sync --frozen --group dev --extra acquisition --extra analytics --extra dashboard --extra tracking --extra reports
uv run dermascan demo
uv run streamlit run dashboard/app.py
```

Le moteur P2 **0.6.0** corrige le second audit : risques multiclasse/binaire séparés, bootstrap dégénéré signalé, entrées statistiques contrôlées et garde-fous sur les appels Python directs. Trois sources, 13 592 photos, 13 571 SHA uniques; zéro altération lors du scan complet 0.6. Le paquet P3 reste candidat, le test non gelé et les modèles officiels non évalués. Aucun push/PR/merge. Lire [le lancement Windows](GUIDE_LANCEMENT_WINDOWS.md), [le suivi](docs/p2/PROGRESS.md), [le second audit](AUDIT_CORRECTIONS_V2.md), [la revue humaine](GUIDE_REVUE_HUMAINE.md), [P3](docs/p2/INTEGRATION_P3_V06.md) et [la soutenance](GUIDE_SOUTENANCE_P2.md).

Projet en cours (cadrage). Version du cahier des charges : 0.1.

## Licence

`MIT License`. Les jeux de données conservent leurs propres licences.

Recette approfondie après livraison : **208 tests réussis depuis le Bureau**, corrections des parcours d’interface et des lanceurs Windows. Lire [les détails et limites](RECETTE_COMPLETE_P2.md). Les chiffres 192 et 90,65 % ci-dessus décrivent la première validation 0.6; la nouvelle mesure de couverture est 90.46 %.

Clôture après audit final de 8d6a338 : **234 tests réussis**, couverture 90.50 %, protocole statistique lié aux approbations, sources de paires complètes contrôlées et arrondis cohérents. Aucun changement du découpage médical. Voir [la recette actualisée](RECETTE_COMPLETE_P2.md) et [le retour GitHub / branche personnelle](RETOUR_GITHUB.md). Le push est autorisé; sa réalisation dépend du droit Write du compte connecté.

## Plateforme scientifique P2 NextGen

Interface de recherche distincte de P4/P5, avec API locale, graphe 2D/3D, PCA d’entraînement et revue traçable. Streamlit reste disponible.

Voir [architecture](docs/nextgen/FRONTEND_ARCHITECTURE.md), [guide Windows](docs/nextgen/GUIDE_WINDOWS.md), [tests](docs/nextgen/RAPPORT_TESTS_COMPLETS.md) et [checklist](docs/nextgen/CHECKLIST_VALIDATION.md). Lanceurs dans `launchers/nextgen/`. Aucun gel ni score clinique officiel ajouté.

L’audit avancé reprend la base `258f136` : références scientifiques liées aux empreintes et approbations, découverte et reproduction des résultats enregistrés, pipeline fondé sur les preuves, exploration du graphe et trois populations de revue. Les [contrats d’intégration P3](docs/nextgen/REFERENCES_ET_INTEGRATION_P3.md) décrivent l’activation locale sans contourner le gel. Lire le [rapport actuel](docs/nextgen/AUDIT_EXHAUSTIF.md) pour les tests, mesures et limites. Les compteurs des paragraphes précédents sont historiques ; la consigne de cette phase est **aucun push, PR ou merge**.
