# Correctifs ciblés après audit indépendant

Base exacte : `55e8a8da2568fa05a7887f74103edde036ecdfdf`. Aucun changement des partitions médicales, des approbations ou des décisions humaines. Streamlit et les technologies existantes sont conservés. Les rapports historiques restent à leurs chemins et gardent leurs octets d'origine.

## Références et provenance

Le contrôle de génération couvre le catalogue, les projections, les images, l'évaluation, les graphes et sous-graphes, les revues et leur historique, les masques, le pipeline, la synthèse et les rapports. Les réponses réelles sont vérifiées avant et après lecture. Un jeton périmé ou une génération remplacée pendant la lecture donne une erreur sans restituer l'ancien résultat.

Les artefacts déclarés sont vérifiés par SHA-256 à chaque résolution, y compris les accès au cache. Chaque lecteur vérifie les empreintes hors du verrou partagé et la boucle réseau reste disponible pendant ces lectures. Les tests de concurrence vérifient que chaque lecteur contrôle les quatre partitions.

Les files historiques, leurs catalogues parents, les masques, leur provenance et les documents servis utilisent des références explicites. Une paire exige que l'empreinte photographique corresponde au catalogue historique. Le graphe utilise ces mêmes populations vérifiées. Les anciens journaux SQLite restent consultables selon leur protocole d'origine.

Après examen des artefacts par l'opérateur local, `python scripts/bind-research-history.py <racine>` actualise uniquement les références et écrit un reçu de liaison. Cette action ne constitue pas une approbation scientifique. Ne pas l'utiliser pour blanchir un fichier modifié sans examiner sa provenance.

La transaction SQLite valide de nouveau la génération et le protocole de population avant son commit. Un changement détecté annule l'insertion. Un test synchronise réellement une activation concurrente avec cette validation. Les fichiers de référence et SQLite ne constituent pas une transaction distribuée : l'opérateur doit suspendre les écritures pendant un remplacement administratif des fichiers par un autre processus.

## Frontière P2/P3

Cette API est un outil privé de l'opérateur P2. Elle refuse les pairs réseau distants, même si le serveur est accidentellement lié à une adresse publique. Ne pas la placer derrière un proxy public ou la partager entre comptes de confiance différente. Les noms de reviewers, les en-têtes et les pseudonymes ne sont pas des identités authentifiées.

Le réglage serveur `DERMASCAN_RESEARCH_AUDIENCE=p3` interdit les routes de revue, de graphe et de masques ainsi que les images demandées avec `purpose=review`. Aucun paramètre ni nom déclaré ne peut modifier ce réglage du processus. Ce réglage n'isole pas deux personnes partageant le même compte système ou les mêmes fichiers : ce cas nécessite des comptes et droits système séparés, ou une authentification dédiée avant tout déploiement partagé.

P3 reçoit le paquet d'entraînement autorisé, pas le répertoire brut ni un accès à l'instance privée P2. Les données réservées et les registres de revue restent sous contrôle P2. Les écritures de revue réelle restent désactivées par défaut. Aucun modèle officiel n'est présenté comme évalué en l'absence de sa chaîne de preuves.

## Interface et validation

Le chargement initial attend la détermination du mode avant d'afficher le contenu. Le bandeau synthétique ne déplace plus un espace déjà affiché et le lien direct synthétique lance uniquement les requêtes de ce mode. Les graphiques hors écran sont différés avec un espace réservé. Sur mobile, la détection GPU intervient lors de la demande de 3D. Le pipeline réserve sa géométrie pendant son chargement. Les titres utilisent des niveaux cohérents tout en conservant leur échelle visuelle.

Le cache des requêtes inactives expire après 30 secondes. Les snapshots privés et le script `heap-cycles.mjs` comparent douze cycles de huit vues, avec collecte forcée avant chaque snapshot et 35 secondes d'inactivité finale. L'analyse distingue les données de cache accessibles et le code chargé. Elle ne calcule pas les tailles retenues par dominateur et ne mesure pas la mémoire GPU. Les snapshots bruts ne doivent pas être publiés.

Vitest utilise deux workers au maximum pour limiter les démarrages simultanés sur Windows ; les assertions restent identiques. Les captures de référence Playwright ne sont pas mises à jour automatiquement. Après reconstruction du build, redémarrer l'instance détenue par l'opérateur afin de recharger les empreintes CSP des scripts : servir de nouveaux fichiers depuis un ancien processus peut empêcher l'hydratation.

Le rapport de clôture et les rapports structurés joints à la livraison donnent les résultats réellement exécutés, les premiers échecs et les limites. Aucun score clinique, vote ou approbation n'est produit par cette recette technique. Le travail scientifique suivant concerne les validations humaines, les droits PAD/DDI et les modèles réels P3.
