# Synthèse à P1, P3, P4 et P5

P2 0.5 stabilise l'infrastructure et corrige l'audit indépendant de 0.4. Les données restent trois sources, 13 592 photos lisibles et 13 571 fichiers uniques; les 10 015 masques sont des ressources auxiliaires sous droits de recherche vérifiés. PAD reste en quarantaine, DDI absent.

Le candidat interne recommandé conserve 10 013 fichiers HAM, répartis 7 673/1 161/1 179. La composante de 2 297 photos représente 1 118 identifiants de lésions; le graphe révèle un noyau dense, pas seulement quelques ponts fragiles. Les 7 030 paires C et 3 883 inter-datasets ne sont pas scientifiquement résolues. Le candidat C exclut 19 cas de l'évaluation, avec un biais de sélection possible; B attend la revue réelle. Aucun score modèle n'a servi au choix.

**P1** : preuves d'exécution, guide de soutenance et matrice de clôture disponibles. Coordonner revue croisée, signatures P2/P3 et relecture des chiffres. Une bonne couverture logicielle n'est pas une validation médicale.

**P3** : paquet candidat sans labels test, adaptateur PyTorch inspecté, export officiel avec contrôle des images/poids/prétraitement/versions et évaluation en une commande. Avant entraînement officiel : approuver mapping, endpoint, limites d'indépendance et gel. M0–M3 restent la responsabilité de P3. `P2_SMOKE_TEST_BASELINE` apprend réellement sur des images synthétiques, n'est pas M0 et n'a ouvert aucun test médical.

**P4** : conserver le contrat de prédiction et la traçabilité modèle. Les métriques publiques proviendront des agrégats P2 après évaluation approuvée, pas des références ou erreurs individuelles. Aucune garantie ONNX/latence CPU de modèle officiel n'est revendiquée sans ses poids et mesures.

**P5** : les douze vues scientifiques restent opérationnelles localement; modèles officiels « Non évalué ». Utiliser agrégats autorisés, statuts et limites. Ne pas publier de photos, labels test, journaux nominatifs ou graphes individuels sans droit spécifique.

Le gel attend trois approbations réelles. GitHub n'a reçu aucune écriture; l'intégration se fait par branche/patch et revue du propriétaire. La recette utilisateur, CI distante et Docker restent des validations distinctes, sans résultat inventé.
