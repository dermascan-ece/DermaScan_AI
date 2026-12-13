# Références scientifiques et intégration P3

Le schéma contrôlé est `configs/research-reference.schema.json`. Toutes les références sont des objets `{ "path": "chemin/relatif", "sha256": "64 caractères hexadécimaux" }`, résolus sous la racine des données. Aucun endpoint HTTP ne modifie ce registre.

## Activation locale

Préparer un JSON conforme : `namespace`, `catalogue_version`, `catalogue`, puis `candidate` et éventuellement `approved`. Le candidat désigne le manifeste et les empreintes des trois partitions. L’approbation exige aussi sceau, protocole, trois fichiers d’approbation P2-A/P2-B/P3 et Data Package P3. Ne pas créer de faux accords pour faire passer ces contrôles.

    .venv\Scripts\python.exe -m dermascan.cli activate-research-reference RACINE_DONNEES registre-propose.json

Cette commande valide la proposition avant remplacement atomique de `data/research/references.json`. Elle ne gèle aucun découpage, ne signe rien et ne crée aucune approbation. Les procédures existantes de revue, protocole, gel et package restent obligatoires. Une modification de partition, même avec mtime restaurée, invalide sa référence. Ne jamais actualiser une empreinte simplement pour faire taire une erreur.

## Résultats officiels M0–M3

Chaque entrée `models.M0` (ou M1/M2/M3) contient exactement dix références : `weights`, `model_info`, `config`, `calibration_predictions`, `test_predictions`, `calibration_provenance`, `test_provenance`, `validation_artifact`, `metrics`, `pipeline_provenance`. Les sidecars des prédictions doivent être les fichiers `.provenance.json` associés à leurs Parquet.

P3 fournit les vrais poids, version, prétraitement, mapping et prédictions. Utiliser le pipeline `evaluate-model` existant après gel réellement approuvé. Le dashboard vérifie les poids, sidecars, paramètres statistiques approuvés, mapping, package et indépendance calibration/test. Il refait l’ajustement sur calibration puis reproduit les métriques sur test avec le moteur Python existant. Un rapport rehashé mais numériquement falsifié est refusé. Aucun estimateur scientifique n’est recalculé en JavaScript.

Les états par modèle distinguent résultat vérifié, invalide, périmé, bloqué et non évalué. Un résultat manquant ne devient pas un zéro. Les sorties publiques sont des agrégats autorisés, sans chemins locaux ni identifiants individuels.

## État présent et relais

Le registre réel installé désigne un candidat cohérent ; aucun test médical n’est gelé et aucun résultat officiel M0–M3 n’est enregistré. Les transitions ont été testées avec des artefacts générés isolés, sans approbation réelle simulée dans les données du projet.

P2 doit terminer les trois revues et l’équipe valider le protocole avant le gel. PAD reste en quarantaine selon ses droits ; DDI attend l’autorisation requise. P3 peut préparer contrats et modèles sans consulter le test. P4 conserve son API clinique. P5 peut consommer les agrégats vérifiés et les états manquants explicites ; aucun score clinique n’est actuellement publiable.

## Pipeline

Un fichier enregistré prouve sa disponibilité, pas une exécution réussie. `research_pipeline.recorded_run` enregistre localement début/fin, durée, PID et date de création du processus, jeton de référence et empreintes des sorties. Une interruption devient périmée ; une sortie corrompue devient invalide. Cette API Python locale n’est pas une autorisation HTTP de lancer un traitement sensible. Les étapes historiques sans reçu restent disponibles/non disponibles avec durée inconnue.
