# Guide P2-A : données, graphe et provenance

1. Lancer `verify-data.ps1`, puis le dashboard. Vérifier la version, les effectifs et le candidat non gelé. Choisir le profil local P2-A; chaque étudiant saisit sa propre identité, sans se substituer à son binôme. Le profil n'est pas une authentification.
2. Dans Data Quality, charger le graphe seulement si nécessaire. Commencer les ponts structurels prioritaires puis l'échantillon de calibration historique. Un pont entre groupes peut être supporté par plusieurs paires : examiner tout le paquet de support. Le degré ou une communauté Louvain ne prouve pas une relation clinique.
3. Examiner les photos autorisées et métadonnées. Les partitions actuelles sont affichées séparément des partitions historiques des signaux. Les photos PAD restent masquées en quarantaine. Filtrer « Paires que je n’ai pas encore examinées » pour reprendre la session.
4. Enregistrer pour chaque paire une décision, justification et confiance : doublon, même lésion, même patient, indépendant, incertain ou quarantaine. Un doute reste incertain; une faible similarité ne suffit pas à affirmer une indépendance. Le traitement par lot doit sélectionner explicitement des paires déjà examinées.
5. Vérifier provenance PAD, anomalies de métadonnées et masques avec les rapports. Les cas atypiques ne sont pas supprimés. Les 3 883 candidats inter-datasets exigent une revue avant toute évaluation externe finale.
6. Exporter le journal puis demander une revue indépendante à P2-B par les moyens habituels de l'équipe. Aucun message n'est envoyé automatiquement. Conserver les noms et décisions en privé.

La politique conservatrice peut conserver les cas non tranchés dans le même groupe. L'approbation de cette politique n'est pas une confirmation individuelle des 7 030 paires. Le gel nécessite ensuite les trois approbations P2-A/P2-B/P3, le mapping et les preuves, selon FREEZE_PROTOCOL.md.
