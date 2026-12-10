# Priorisation et revue croisée 0.4.0

## Méthode et limites

L'entrée est la liste existante de candidats du catalogue HAM conservateur 0.3; seuls les 7 030 dHash traversants sont priorisés. Aucune recherche quadratique supplémentaire. SHA-256 établit une identité de fichiers; les identifiants fiables de patient/lésion établissent une relation documentée. Les hashes perceptuels, SSIM et ORB proposent une ressemblance technique, sans établir à eux seuls cette relation.

`similarity.py` calcule wHash, SSIM gaussienne (fenêtre 11, sigma 1,5, moments population) sur gris 128×128 et hypothèses identité, miroir horizontal, rotations 90°/180°. Le redimensionnement carré et ces transformations peuvent favoriser une ressemblance non clinique. ORB utilise au plus 384 points, côté maximal 512, ratio de Lowe 0,75 et homographie RANSAC à 3 pixels, seed 42. Des lésions lisses donnent peu de points; les artefacts peuvent se correspondre. Les quatre signaux visuels ne sont pas statistiquement indépendants.

Les règles A/B/C/D sont explicites dans `priority()` et enregistrées avec les versions de bibliothèques. A nécessite SHA identique ou relation métadonnée fiable; B exige une convergence géométrique et perceptuelle forte; D exige une faible suspicion sur plusieurs signaux. Les autres cas restent C. Les seuils ont été fixés avant la lecture des résultats; ils ne sont **pas calibrés sur référence humaine**. Dans cette population : tous C. Aucun faible score ne produit une décision d'indépendance.

L'ordre interne est un score ordinal documenté par `organize_queue()`, sans interprétation en probabilité. La médiane pHash est 24, wHash 10, SSIM maximale environ 0,714; ORB fournit une médiane d'un match. Aucun résultat de précision/rappel réel du système de triage n'est revendiqué.

Le cache SQLite contient uniquement des tableaux NumPy compressés lus avec `allow_pickle=False`, taille bornée; les SHA des sources sont revérifiés avant réutilisation. Il reste local et hors Git/livraison. Le protocole est lié aux versions et aux empreintes des catalogues et candidats. Le benchmark reproductible est dans `reports/v0.4.0/similarity_benchmark.json`.

## Guide des deux responsables P2

1. Lancer le dashboard depuis la racine du dépôt (`uv run streamlit run dashboard/app.py --server.address 127.0.0.1`). Choisir Résultats réels → Data Quality → « Ouvrir la revue persistante et croisée P2 ».
2. Examiner en priorité l'échantillon de calibration humaine (60 paires, 20 par tiers de rang, seed 42, probabilités d'inclusion enregistrées). Les 52 groupes sont des unités de navigation, pas des identités patient. Le grand groupe peut nécessiter plusieurs séances; la pagination donne accès à toutes les paires.
3. Comparer les images autorisées côte à côte, métadonnées et signaux. Saisir son nom, justification et confiance déclarée. Choisir doublon confirmé, même lésion, même patient, indépendant, incertain ou quarantaine. Le traitement par lot exige de sélectionner explicitement chaque paire déjà examinée.
4. Chaque responsable rend sa propre décision. SQLite conserve l'historique; la dernière décision par nom normalisé compte pour le protocole actif. Deux noms distincts concordants sont nécessaires. Ces noms sont déclaratifs : ce mécanisme n'authentifie pas les personnes.
5. Reprendre via la même base locale `data/reviews/v0.4.0.sqlite3`. Exporter les décisions JSON. Les conflits et avis uniques restent ouverts; incertain/quarantaine ne deviennent jamais des négatifs d'indépendance.
6. Après revue, P2 applique explicitement le consensus dans une nouvelle version via `apply_consensus()`, puis régénère un candidat. Les relations confirmées sont transitives; une indépendance contradictoire à une identité connue est refusée. La quarantaine exclut les deux extrémités concernées. L'interface ne modifie ni le catalogue ni le test automatiquement.

La version du protocole combine le SHA de la file et celui du catalogue, empêchant une réutilisation silencieuse des décisions sur des entrées différentes. Sauvegarder la base fermée et ses exports dans l'espace privé de l'équipe; elle contient les noms des réviseurs, jamais à publier par défaut.

## Calibration prévue, sans validation inventée

`review_calibration.calibrate_review()` utilise seulement les décisions binaires concordantes de l'échantillon préspécifié. Il exige au moins 50 paires, 10 de chaque classe, six composantes distinctes et les deux classes dans chaque sous-ensemble. Les paires partageant des images restent groupées; séparation 70/30 seed 42, régression isotone pondérée par inverse de probabilité d'inclusion. Le seuil 0,95 est préspécifié, pas optimisé sur la réserve. Les nœuds de la fonction sont exportés en JSON sans pickle.

Brier et précision pondérés sur réserve seront descriptifs; un petit échantillon, les non-réponses et les patients inconnus limitent la validité. Pour une estimation d'erreur avec IC, augmenter l'échantillon par composantes et fixer le plan statistique avant toute adaptation des critères. L'accord entre relecteurs n'est pas un étalon clinique. Actuellement : **zéro paire doublement revue, calibration non ajustée, précision/rappel inconnus**. Les essais de calibration automatisés n'utilisent que des fixtures synthétiques.

Le candidat final conserve tous les liens pHash+dHash dans un même groupe provisoire. Cela réduit le risque connu sans demander de déclarer arbitrairement 7 030 indépendances. Cette règle conservatrice, son grand groupe et ses conséquences sur la répartition doivent être approuvés par les deux P2 et P3.
