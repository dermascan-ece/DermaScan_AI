# Audit et décisions de qualité

HAM10000 v4 acquis : 10 015 fichiers d’images lisibles, aucune image manquante/corrompue détectée dans le catalogue référencé, toutes 600×450. Deux groupes de doublons exacts, sans conflit d’étiquette dans ces groupes. Les 10 015 identifiants patient et annotations de phototype sont absents; les 7 470 identifiants lésion sont disponibles.

Classes mesurées : nv 6 705; mel 1 113; bkl 1 099; bcc 514; akiec 327; vasc 142; df 115. Les annotations de sexe comprennent 5 406 male, 4 552 female et 57 inconnues. L’âge reste celui fourni par la source, sans imputation.

Les signaux heuristiques ont relevé 5 084 images sous le seuil technique de variance du Laplacien 50 et 5 images très lumineuses. **Cela ne signifie pas que 5 084 images sont cliniquement inexploitables.** Les seuils n’ont pas été validés par un dermatologue; aucune image n’a été retirée. Cheveux, marqueurs et compression clinique ne sont pas automatiquement certifiés par ce module.

## Similarité et fuite potentielle

À distance 4 : 425 correspondances pHash et 17 374 dHash, fusionnées en 17 704 paires uniques, dont 2 exactes déjà connues. Il reste 17 702 paires non confirmées. La plupart viennent du dHash seul, peu spécifique sur certaines textures; ce ne sont pas 17 702 doublons prouvés.

7 905 paires non confirmées traversent le découpage candidat : 3 sont détectées par les deux hashes, 110 par pHash seul et 7 792 par dHash seul. Les doublons exacts et les lésions connues ne traversent aucune partition. Ces deux constatations ne se contredisent pas : les métadonnées connues peuvent être incomplètes ou erronées.

Une inspection visuelle par l’assistant des trois paires à double hash a relevé une forte suspicion de même prise de vue avec couleur/contraste différent malgré deux `lesion_id` différents. C’est une **proposition à vérifier par l’équipe**, pas une validation médicale ni une approbation du test. Les deux autres paires restent ambiguës; une paire porte deux étiquettes source différentes. Les catégories ne sont pas fusionnées sur cette base.

Rapports locaux : `reports/real/ham10000-v4/review/`. La page Data Quality permet la comparaison locale de paires autorisées. Les images restent originales; aucune proposition n’a modifié le découpage.

## Ledger et nouvelle version

Créer CSV/Parquet avec `image_id,decision,reason,reviewer,date`, et `duplicate_group` pour `confirm_duplicate`. Les décisions possibles sont keep, exclude et confirm_duplicate. Les groupes confirmés exigent au moins deux images documentées; les images ne sont pas supprimées. `data clean` produit retained/excluded et le ledger. Les groupes existants ne sont pas remplacés silencieusement.

Après décisions, générer un nouveau candidat dans un nouveau dossier, contrôler les distributions et les liens, puis faire approuver par deux membres. L’actuel candidat n’est pas prêt pour une évaluation finale tant que ces points prioritaires restent ouverts.
