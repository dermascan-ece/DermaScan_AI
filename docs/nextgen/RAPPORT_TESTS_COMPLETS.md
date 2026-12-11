# Recette logicielle finale

Base : 234 tests historiques réussis avant toute modification (108,83 s). Dernier XML Python : 259 tests, 0 échecs/erreurs. Couverture globale observée : 90.27 %. Le périmètre de couverture comprend la nouvelle API, il diffère de la référence historique 90,50 %. Cette variation ne doit pas être présentée comme une hausse artificielle du nombre de tests ni comme une comparaison identique.

Les tests ajoutés ciblent les écritures concurrentes, erreurs transitoires Windows, conservation du rapport antérieur, snapshots d’export, conflits de revue, CSRF/Host/taille, pagination, lecture arbitraire, JSON corrompu, séparation réel/synthétique, cache, labels retenus, PCA constante, images hashées sans EXIF et provenance des masques. Fixtures médicales remplacées par formes générées. Aucun vote médical saisi.

TypeScript strict, build de production, Ruff et MyPy sur les 45 modules sont vérifiés par les lanceurs. Vitest : 5 tests (disposition déterministe sur 10 000 nœuds, indices invalides, récupération d’erreur, rendu sûr des textes et absence de fausse preuve d’intégrité). Rust expérimental : 2 tests, fmt et clippy. Les 234 tests historiques restent dans la suite finale. Les temporaires pytest et la couverture sont isolés dans chaque copie du code ; les recettes ayant partagé un temporaire et échoué ne comptent pas comme validées.

Playwright : 10 parcours par projet, Chromium, Firefox, WebKit et Chrome Windows réel (`channel: chrome`), soit 40 cas. Dernier rapport disponible : {'startTime': '2026-12-11T18:36:51.610Z', 'duration': 202781.583, 'expected': 40, 'skipped': 0, 'unexpected': 0, 'flaky': 0}. Les parcours couvrent navigation, réel/synthétique, table, filtres, pagination, sauvegarde/reprise de démo, export téléchargé, PCA, masques, 2D/3D ou fallback, thème, raccourcis, indisponibilité réseau, cinq dimensions, axe sur huit espaces et comparaison de captures synthétiques. Les captures de référence ont été créées une fois par moteur, puis comparées sans mise à jour ; elles n’équivalent pas à une approbation visuelle par l’équipe.

Streamlit AppTest : 12 vues réelles, 12 synthétiques, trois populations de revue, filtres vides, graphe, contrôle de découpage et erreurs vérifiés sans soumettre de décision humaine. L’inspection native Chrome est distincte de ces tests automatisés.

Reproduction : `INSTALLER.cmd`, puis `EXECUTER_TESTS_COMPLETS.cmd -NoBrowser`. Le lanceur garde les codes d’erreur et s’arrête si un contrôle échoue. Les premiers échecs ont conduit à de vrais correctifs ; les sélecteurs ambigus des tests ont été rendus exacts et le raccourci attend l’hydratation. Les tests de mutation et campagnes de fuzzing ne sont pas exécutés ; pas de validation Linux native, GPU matériel bas de gamme, lecteur d’écran ni utilisateurs externes revendiquée.

## Lecture des preuves finales

La recette de référence provient de la copie Bureau et de son environnement installé indépendamment. Les logs marqués isolated et leur copie canonique réussie font foi. Les anciens essais interrompus ou échoués restent locaux ; ils ne sont pas inclus dans le ZIP de preuves. La collecte finale remplace le XML, la couverture et le rapport Playwright par ceux de cette recette, sans fusionner des compteurs de deux suites.
