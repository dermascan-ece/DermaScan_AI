# Audit du périmètre P2 NextGen — 11 décembre 2026

Base sauvegardée : `18e2da110a9499d885c26107190ac7eb87c5c847`. Branche locale dédiée : `benji/p2-nextgen-research`. Aucun push, PR ou merge. La livraison FINAL antérieure est conservée.

## Méthode et portée

Les 234 tests historiques ont été reproduits avant les modifications. Inventaire AST de tous les 45 modules Python, Ruff, MyPy, couverture des tests, Bandit, audits des dépendances et comparaison des fichiers avec la base. Relecture ciblée des frontières de gel, probabilités, provenance des prédictions, partitions, imports sécurisés, écritures, registres de revue et nouvelle API. Les pages React sont séparées par espace ; les contrats d’accès aux images ont été testés avec des formes et fixtures générées.

Ce rapport couvre tout le périmètre inventorié ; il ne constitue pas une preuve formelle de correction de chaque fonction, ni une certification de sécurité. Les lignes non couvertes restent visibles dans le JSON de couverture. Les outils ne prouvent pas l’absence de bugs numériques, statistiques ou de fuite mémoire.

## Défauts reproduits et correctifs

| Défaut | Correction | Régression / preuve |
|---|---|---|
| Fichier temporaire JSON partagé entre écrivains | Temporaire unique dans le même dossier ; remplacement atomique ; nettoyage du seul temporaire créé | 100 écritures / 12 threads ; conservation du rapport en cas d’échec |
| Refus transitoire Windows pendant le remplacement | 8 tentatives au maximum sur WinError 5/32/33 ; les autres permissions restent des erreurs | Erreur transitoire injectée puis réussite ; erreur persistante et nettoyage |
| Export du registre mêlant deux instants | Un snapshot commun aux records et au consensus | Écrivain injecté entre snapshot et export |
| Deux sessions de revue écrasant la même révision | Transaction SQLite BEGIN IMMEDIATE et révision attendue | Deux sessions concurrentes : un succès, un conflit 409, reprise explicite |
| Risque d’exposer des labels retenus via l’exploration | Catalogue, export et PCA limités à l’entraînement ; graphe sans diagnostics | Fixtures avec label secret et quarantaine, invalidation après modification |
| PCA sur caractéristiques constantes | Refus explicite 409 ; pas de ratios NaN présentés | Fixture constante et contrôle de l’ajustement sur train uniquement |
| Masque hors provenance ou hors racine | Empreinte du catalogue approuvé, parent autorisé, SHA individuel et chemin confiné | Altération de catalogue puis tentative de chemin extérieur |
| Tableau non accessible au clavier | Zone de défilement focusable | axe sur les huit espaces |
| Interactions imbriquées dans le pipeline | Région interactive nommée, alternative textuelle | axe multi-navigateurs |
| Recherche sans nom sur petit écran | aria-label conservé quand le texte visuel est masqué | Lighthouse mobile et test clavier |
| Débordement responsive et tests trop précoces | Conteneurs bornés, attente d’hydratation avant raccourci global | 390/768/1366/1920/2560 px |

Les premiers échecs de recette ont été conservés localement. Les archives de preuves contiennent la recette finale, pas les traces d’erreur susceptibles de contenir des chemins locaux.

## Cartographie

Criticité haute : peut affecter les données, le gel, les décisions scientifiques ou les accès. Moyenne : calcul descriptif, interface, rapports ou orchestration. L’inventaire complet avec empreintes accompagne les preuves.

| Module | Criticité | Lignes | Fonctions |
|---|---|---:|---:|
| __init__.py | faible | 3 | 0 |
| acquisition.py | haute | 190 | 3 |
| audit_report.py | moyenne | 68 | 1 |
| benchmark.py | moyenne | 131 | 5 |
| calibration.py | haute | 129 | 10 |
| catalogue.py | moyenne | 99 | 2 |
| cli.py | moyenne | 548 | 42 |
| dashboard_inputs.py | moyenne | 224 | 8 |
| dashboard_review.py | moyenne | 246 | 3 |
| data.py | moyenne | 377 | 5 |
| data_package.py | haute | 321 | 6 |
| demo.py | moyenne | 80 | 1 |
| drive_catalogue.py | moyenne | 163 | 1 |
| evaluation.py | haute | 642 | 16 |
| evaluation_guard.py | haute | 213 | 7 |
| freeze_protocol.py | haute | 393 | 7 |
| graph_analysis.py | moyenne | 346 | 4 |
| ingestion.py | haute | 256 | 6 |
| inventory.py | haute | 243 | 5 |
| io.py | haute | 69 | 5 |
| local_import.py | haute | 171 | 1 |
| metrics.py | haute | 332 | 10 |
| model_pipeline.py | haute | 112 | 1 |
| p3_export.py | haute | 119 | 1 |
| pair_review.py | moyenne | 148 | 3 |
| phase3.py | moyenne | 263 | 5 |
| prediction_provenance.py | haute | 92 | 2 |
| privacy.py | haute | 42 | 1 |
| reporting.py | moyenne | 159 | 1 |
| research_api.py | haute | 862 | 31 |
| review.py | moyenne | 51 | 1 |
| review_calibration.py | moyenne | 106 | 2 |
| review_store.py | haute | 340 | 12 |
| robustness.py | moyenne | 59 | 1 |
| schema.py | moyenne | 63 | 3 |
| scientific_figures.py | moyenne | 166 | 3 |
| segmentation.py | moyenne | 157 | 4 |
| similarity.py | moyenne | 358 | 8 |
| smoke_training.py | moyenne | 110 | 2 |
| split.py | haute | 247 | 4 |
| split_closure.py | haute | 157 | 2 |
| split_study.py | haute | 99 | 1 |
| statistical_inputs.py | haute | 112 | 8 |
| tracking.py | moyenne | 124 | 3 |
| verification.py | haute | 59 | 1 |

Les formules scientifiques et les contrats P3/P4/P5 ne sont pas modifiés. Seuls `io.py` et `review_store.py` évoluent dans le socle historique ; leurs signatures restent compatibles. `research_api.py` est un adaptateur local distinct de P4. Le frontend officiel P5 reste intact.

## Derniers contrôles de robustesse et de reproduction

Le catalogue accepte désormais une catégorie absente sans exception pendant la recherche ; le client reflète les champs nullables du schéma et affiche un manque explicite. L’indicateur d’intégrité dépend de la présence réelle de la preuve historique. Les valeurs d’effectif non finies sont affichées comme indisponibles, jamais comme zéro. Ces cas ont des régressions API ou de rendu.

Le calcul de disposition est partagé entre le Worker et les tests, sans copie inactive de l’algorithme. L’URL du benchmark est analysée en tant qu’URL : une adresse contenant localhost dans les informations utilisateur ne peut pas cibler un domaine extérieur. Les contrôles de refus ne font aucune requête réseau.

L’installation froide a révélé un verrou npm incomplet pour des dépendances optionnelles et une incompatibilité Node/jsdom. Versions de développement épinglées, jsdom 29.1.1, verrou reconstruit dans un dossier vide et npm ci réellement exécuté dans la livraison. Les tests de copies différentes disposent de temporaires et fichiers de couverture propres. Deux recettes qui partageaient un temporaire ont été interrompues et exclues de la validation.
