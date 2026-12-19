# Analyse du graphe des similarités — P2 0.5.0

Le graphe est construit sur les **10 013 fichiers HAM uniques**, sans lire de nouvelles images ni refaire les comparaisons exhaustives. Les alias exacts restent traçables. Il relie les identités documentées (SHA, identifiants patient/lésion lorsqu'ils sont fiables) et les hypothèses visuelles, dont le statut demeure distinct. NetworkX 3.7 apporte ici composantes, ponts, articulations et contraction des identités; aucun autre framework exploratoire n'est ajouté.

## Pourquoi 2 297 photographies ?

Le graphe complet possède 20 138 liens et 6 272 composantes. La principale contient **2 297 sommets et 18 663 liens** : 1 179 liens de lésion et 17 494 hypothèses visuelles, avec quelques liens portant les deux types de preuve. Elle rassemble **1 118 identifiants de lésions**, sept classes et **aucun identifiant patient disponible**. Le jeu unique n'a aucun fichier SHA répété; les deux alias HAM ont été retirés de la pondération, sans effacer leurs originaux.

Dans cette composante, 8 625 liens visuels relient des codes de catégorie différents. Cela signale une ressemblance peu spécifique; cela ne prouve pas une erreur d'annotation. Aucun conflit de catégorie n'est observé à l'intérieur des groupes d'identité documentée. Parmi les liens portant dHash, la plupart sont à distance 3 ou 4. La distribution détaillée des distances et degrés est conservée dans `graph_summary.json`; 872 sommets ont un degré 1, le degré maximal est 180.

Les relations d'identité sont représentées par des étoiles, suffisantes pour la connectivité. Les **980 articulations** du graphe photographique dépendent donc en partie de cette représentation; elles ne doivent pas être interprétées directement comme 980 décisions cliniques urgentes. Après contraction des identités, le graphe entre groupes possède **1 118 sommets, 17 161 liens, 184 ponts et 168 articulations**.

Le chaînage existe, mais un pont isolé ne détache au maximum que 13 photos du reste selon la file mesurée. Un diagnostic purement structurel retirant *tous* les paquets de ponts laisserait encore une composante de **1 964 photos**. **Aucun lien n'a réellement été supprimé.** La grande composante n'est donc pas expliquée uniquement par une poignée de raccords fragiles : un noyau visuel dense subsiste. Les 14 communautés Louvain, seed 42, restent des regroupements exploratoires, pas des patients ou des lésions indépendantes.

## Priorités de revue

Le dashboard Data Quality permet de charger le graphe interactif (zoom/survol) à la demande puis d'ouvrir la population « Ponts structurels du graphe ». Le tableau/file des liens contient impact de coupure, nombre de paires photographiques supportant un pont entre identités, articulations incidentes, distances et différence de catégorie. Si plusieurs paires supportent un pont contracté, retirer une seule paire ne coupe pas nécessairement le graphe; le champ `bridge_support_image_pairs` l'explicite.

Commencer par les ponts prioritaires et l'échantillon de 60 paires du protocole 0.4, puis examiner les groupes pertinents. Une ressemblance faible ne justifie jamais automatiquement une indépendance. Les 7 030 paires historiques restent C et scientifiquement non résolues. Le regroupement conservateur traite le risque de séparation, sans confirmer leur identité.

La revue inter-datasets est également disponible : **3 883 candidats**, dont HAM–ISIC 3 730, HAM–PAD 143, ISIC–PAD 10; 7 `both_hashes`, 96 `phash_only`, 3 780 `dhash_only`. Aucun SHA exact croisé. Aucun candidat n'est automatiquement confirmé ou rejeté. Les photographies PAD ne sont pas affichées tant que leur provenance reste en quarantaine.

Les graphes HTML/JSON et files individuelles restent locaux; seuls les résumés/figures agrégés sont livrables sans données individuelles. Les temps de graphe JSON mesurent l'analyse, avant mise en page/export interactif; ils ne constituent pas une mesure de vitesse de revue humaine. Zéro revue humaine fabriquée.
