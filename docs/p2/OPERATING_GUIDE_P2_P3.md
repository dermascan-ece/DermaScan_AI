# Guide opérationnel P2 — revue, gel et transmission à P3

Ce guide décrit une procédure reproductible pour deux membres P2. Il ne constitue ni une approbation clinique, ni une autorisation de dataset, ni un vote humain. Les noms, comptes et décisions sont à renseigner par l'équipe.

## 1. Répartition équitable de la revue

1. Exporter la liste de paires autorisée par la référence active et conserver son empreinte SHA-256.
2. Trier les paires par empreinte de paire, puis attribuer alternativement les lignes aux membres P2-A et P2-B. Chaque membre reçoit la même cible de volume et les niveaux de priorité sont équilibrés.
3. Les deux membres ne voient pas la décision de l'autre avant l'enregistrement de leur propre décision. Une paire critique ou incertaine reste dans le lot des deux membres.
4. Consigner pour chaque paire l'identifiant pseudonymisé, la décision, la confiance, le motif, la référence scientifique et la révision de la file.

Le nombre de paires attribuées, revues et restantes est contrôlé avant chaque session. Un changement de référence ou de file invalide la session et impose un rechargement.

## 2. Désaccords et incertitudes

- Une décision `uncertain` est conservée comme incertaine et n'est pas transformée en accord par défaut.
- Toute paire avec deux décisions incompatibles passe dans la file de conflit. Les deux membres écrivent séparément un motif factuel, sans inférer une identité de patient.
- Le désaccord est discuté avec les images et métadonnées autorisées uniquement. Si aucun accord documenté n'est atteint, la paire reste en quarantaine et son statut est rapporté comme tel.
- Les changements de protocole, de population ou de référence sont enregistrés comme une nouvelle révision. Ils ne réécrivent pas les preuves historiques.

## 3. Validation du protocole avec P3

Avant tout gel, P2 fournit à P3 la version et l'empreinte du protocole, les critères de groupes, la cible de spécificité, la méthode de calibration, les paramètres du bootstrap et le critère de rejet. P3 confirme par écrit que la signature d'entrée et les labels attendus correspondent à ce protocole. Une confirmation manquante bloque le gel.

La validation porte sur le contenu et les empreintes, pas sur un nom déclaré dans une requête. L'instance P2 reste locale. Le rôle d'une instance est fixé au démarrage par `DERMASCAN_RESEARCH_AUDIENCE=p2` ou `p3`; toute autre valeur est refusée.

## 4. Gel reproductible du jeu de test

1. Vérifier la référence active, le catalogue, les partitions et leurs empreintes.
2. Vérifier l'absence de doublons patient/lésion entre partitions et traiter les cas suspects conservativement.
3. Générer le manifeste de gel avec les fichiers, les SHA-256, la version du protocole et la date UTC.
4. Faire contrôler le manifeste par le second membre P2, puis le transmettre à P3 en lecture seule.
5. Ne pas remplacer un fichier pointé par le manifeste. Toute correction produit une nouvelle version et un nouveau manifeste.

Le gel n'est définitif qu'après validation réelle de l'équipe. Les artefacts de ce dépôt restent des candidats tant que cette étape n'est pas signée.

## 5. Transmission du paquet d'entraînement approuvé

P2 transmet uniquement le paquet dont le manifeste et les droits ont été vérifiés. Le paquet ne contient pas les files de revue identifiées, les données brutes réservées ni les secrets. P3 vérifie les empreintes, la liste des fichiers, le namespace, les labels d'entraînement autorisés et l'absence de partitions de test.

Le reçu de transmission contient la version, les SHA-256, le protocole et l'identifiant de la personne qui a effectué le contrôle. Il ne constitue pas une autorisation de publier ou d'entraîner un modèle clinique.

## 6. Réception et contrôle des prédictions M0, M1, M2 et M3

Pour chaque modèle, P3 remet un paquet séparé avec la version du code, l'empreinte du modèle, l'environnement, les labels, les probabilités, le seuil, la calibration et le journal d'exécution. P2 vérifie d'abord le contrat et les empreintes, puis l'association exacte au manifeste de test gelé.

Un paquet incomplet, une probabilité hors domaine, une ligne manquante, un doublon ou une référence différente est rejeté sans imputation. Les modèles non reçus ou non vérifiés restent `not_evaluated`.

## 7. Performances et écarts entre groupes

P2 exécute le même moteur sur le jeu de test gelé pour M0–M3, puis sur les jeux externes autorisés séparément. Le rapport donne les effectifs, la sensibilité à spécificité fixée, l'AUC par catégorie, la calibration, le taux de rejet et les intervalles de confiance. Les résultats sont ventilés par teinte de peau et type d'image uniquement lorsque les annotations et les effectifs le permettent.

Chaque tableau conserve le dénominateur, les valeurs manquantes, la règle de seuil et la méthode bootstrap. Un écart entre groupes est décrit avec son incertitude et ses limites; aucun seuil de décision clinique n'est inventé.

## 8. Rapport et recalcul indépendant

Le membre P2-A produit le rapport et le membre P2-B recalcule les métriques depuis les prédictions et le manifeste, dans un environnement séparé. Ils comparent les fichiers de sortie et les empreintes, puis consignent les divergences. Une divergence non résolue bloque la publication du rapport.

Le livrable final contient le manifeste, le protocole, les journaux, les tables, les figures, le recalcul indépendant et la liste des limites. Toute approbation humaine, licence de dataset ou performance clinique doit provenir de l'équipe compétente et être jointe séparément.
