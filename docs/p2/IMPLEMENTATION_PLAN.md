> **Version actuelle : P2 0.5.0.** Voir [PROGRESS.md](PROGRESS.md), [REPORT_V05.md](REPORT_V05.md), [FREEZE_PROTOCOL.md](FREEZE_PROTOCOL.md) et [INTEGRATION_P3_V05.md](INTEGRATION_P3_V05.md). Les procédures historiques ci-dessous ne remplacent pas le gel à trois approbations et les contrôles de provenance actuels.

> **Situation 0.4.0 :** voir [PROGRESS.md](PROGRESS.md) et [REPORT_V04.md](REPORT_V04.md). Les sections 0.3 ci-dessous décrivent l'historique : les masques sont désormais identifiés et autorisés pour la recherche CC BY-NC 4.0; PAD reste en quarantaine. Candidat actuel : 7 673 / 1 161 / 1 179, non gelé. Paquet P3 et documentation actuelle : [INTEGRATION_P3_V04.md](INTEGRATION_P3_V04.md).

# Plan d’implémentation P2

État des lieux du 9 décembre 2026, base `934dd47` du dépôt `naura84/DermaScan_AI`.

## Existant vérifié

Le dépôt contient le README, une licence MIT, deux listes de dépendances, une fiche des données et un modèle de ticket. Les répertoires API, modèles, évaluation, tests, frontend et notebooks ne contiennent que des `.gitkeep`. Aucun pipeline, modèle, test ni CI exécutable n’existe. Les branches distantes sont `main` et `Marie_Bch`; cette dernière correspond au squelette initial. L’historique complet a été consulté (9 commits). Aucun AGENTS.md dans le dépôt.

Le connecteur GitHub lié à Francklovve ne voit pas ce dépôt (404). Le transport Git fonctionne avec le compte local `benjAttack667`. Le dépôt fourni `naura84/DermaScan_AI` redirige vers `dermascan-ece/DermaScan_AI`. La permission vérifiée est READ. La branche locale de travail est `feat/p2-data-evaluation`; aucune publication distante n’est possible avec ce niveau d’accès. L’erreur initiale d’authentification de gh était due à la restriction réseau du bac à sable.

## Références et limites

- La demande dans le chat définit le périmètre P2 et les dépendances P1/P3/P4/P5. Le texte de mission joint est une proposition technique de référence, avec un périmètre plus large.
- `themes_pfe (2).pdf` : thèmes généraux ECE, dont santé et analyse de données non sensibles.
- `Livrable1_PFE (1).pdf` : cadrage Design Thinking / cahier des charges, passage TRL1 vers TRL2; aucune métrique clinique imposée.
- Le PDF spécifique de cahier des charges fourni est vide (0 octet), donc non analysable. Ne pas prétendre avoir vérifié ses exigences.
- Aucun dataset ni aucune prédiction de P3 n’est présent. Les résultats d’essai seront exclusivement synthétiques et signalés comme tels.
- `docs/donnees.md` contient des points à vérifier : phototypes HAM10000, effectif ISIC figé sans collection, date PAD invalide. Les licences des données ne sont pas couvertes par MIT.

## Backlog et critères de fin

| Lot | Responsable | Planning | Critère de fin | Dépendance |
|---|---|---|---|---|
| Environnement isolé, CLI, CI et lock | P2-A/B | S1-2 | installation uv reproductible, tests synthétiques | aucune |
| Registre, sources et licences | P2-A | S1-2 | sources officielles datées, accès restreints bloqués | validation des accords |
| Ingestion manuelle et téléchargements vérifiés | P2-A | S3-4 | manifestes SHA256, chemins sûrs, reprise | accès données |
| Audit / doublons / métadonnées | P2-A | S3-4 | Parquet, JSON, HTML/Markdown, décisions traçables | données ou fixtures |
| Découpage groupé figé | P2-A puis revue P2-B | S4 | patient/lésion/doublons inséparables, hashes, refus d’écrasement | audit |
| Métriques / seuils / bootstrap | P2-B | S4-6 | tests de valeurs connues, seuils issus de validation | contrat P3 |
| Calibration / rejet / groupes / comparaisons | P2-B | S7-14 | résultats complets et acceptés, IC groupés | prédictions P3 |
| Rapports / figures / export P4-P5 / dashboard | P2-B | S13-16 | lecture sans images, mentions des limites | évaluations |
| Recette réelle et vérification croisée | P2-A/B + P1 | S16-20 | mêmes test/IDs pour M0-M3, PAD et DDI indépendants | données, modèles, second membre |

## Décisions initiales

Ajouter un package `src/dermascan` sans modifier les squelettes P3/P4/P5. Environnement P2 distinct des requirements existants pour éviter d’imposer les dépendances d’entraînement. Python 3.12, uv, Polars/Parquet, Pydantic/Pandera, NumPy/scikit-learn/SciPy, Pillow/OpenCV/ImageHash, Typer/Rich. Dashboard/MLflow et DVC optionnels et locaux. Pas de service payant ni de transfert de données.

Le endpoint binaire doit être approuvé avec P3 : mélanome-vs-reste et malignité ne sont pas interchangeables. Aucun mapping médical ambigu n’est activé automatiquement. Les données externes restent en `external`. Phototypes absents conservés comme inconnus. La teinte n’est jamais inférée des pixels. Détection perceptuelle = candidat à revoir, aucune suppression automatique.

## Ordre de réalisation

Construire d’abord validation, audit et découpage; ensuite évaluation et exports; enfin intégration, tests, documentation et suivi. Les tâches conditionnées à des accès ou à un choix scientifique restent explicitement ouvertes dans PROGRESS.md.

## Mise à jour du 10 décembre 2026

Ce plan décrit le point de départ historique. HAM v4.0 est désormais acquis et audité, le dashboard a 12 vues et les IC des écarts sont implémentés. Le bilan actuel et ses blocages remplacent les hypothèses initiales : voir [PROGRESS.md](PROGRESS.md) et [REQUIREMENTS_TRACEABILITY.md](REQUIREMENTS_TRACEABILITY.md).
