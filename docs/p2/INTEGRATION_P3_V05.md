# Intégration P3 0.5.0 — contrat prêt, modèles officiels absents

Le paquet actuel est **`data/packages/P3-v0.5.0-final/`**, schéma `p3-1.1`, candidat avec `training_allowed=false`. Les manifestes correspondent au candidat A : 7 673 train, 1 161 validation, 1 179 test; la validation est réservée par groupes en 589 tuning / 572 calibration. Les versions, licences, hashes, mapping et limites sont fournis. Le mapping clinique reste non approuvé. Après la procédure de gel, générer un nouveau paquet approuvé, sans modifier ce candidat.

Le test remis à P3 contient seulement image_id, dataset, image_path, image_hash, image_type, split et group_id. Pas de diagnostic ni de JSON source cachant un label. Les fichiers supplémentaires sont refusés. Les références privées test restent dans la livraison gelée P2. P2 ne transmet ni son catalogue complet ni le CSV d'annotations original dans l'espace de travail d'optimisation P3. Les identifiants publics restent recherchables : cette protection empêche l'exposition accidentelle par le paquet, pas une recherche volontaire des annotations publiques.

## Chargement et environnements

```powershell
uv sync --project tools/p3-pytorch --frozen
tools/p3-pytorch/.venv/Scripts/python examples/p3_loader.py --package data/packages/P3-v0.5.0-final
```

Cet exemple inspecte des lots train/test aveugle, sans modèle ni entraînement. PyTorch reste dans une venv CPU facultative; le core P2 n'en dépend pas. P3 choisit son prétraitement, avec le même ordre de classes que le paquet. Les poids de classes sont calculés uniquement sur train. Ne pas cumuler automatiquement pondération de loss et échantillonnage pondéré. Réserver tuning à la sélection du modèle et calibration au calibrage/seuil/rejet; aucune optimisation sur test.

Colab/Kaggle : uniquement si l'équipe a vérifié les droits du dataset et le traitement par le service choisi. Pour HAM, respecter les conditions [CC BY-NC 4.0 de la distribution](https://doi.org/10.7910/DVN/DBW86T) et l'attribution. Utiliser un espace privé autorisé, apporter seulement les images autorisées et le paquet approprié; ne pas joindre le CSV complet des labels au travail P3. Ne pas publier un dataset Kaggle ou un notebook contenant les images, labels test, URL signées ou secrets. DDI ne doit pas être téléversé/redistribué sans autorisation écrite spécifique; PAD reste en quarantaine. Aucun environnement cloud n'a été exécuté ici. Depuis un notebook privé autorisé, installer uv, décompresser le ZIP du code puis exécuter `uv sync --frozen`; adapter les chemins au point de montage. Le chargement est identique au local, sans réacquisition automatique des annotations originales.

## Export officiel des probabilités

P3 fournit un module Python de confiance, par exemple `my_adapter.py`, avec une fonction `predict_batch(images)` retournant NumPy [N,C] de probabilités. Le callback reçoit des PIL RGB sans EXIF. M0 : extraire les mêmes caractéristiques qu'à l'entraînement; M1/M2 : eval(), inference_mode(), prétraitement et softmax explicitement fournis. M3 : confirmer auparavant l'accès et les droits du checkpoint PanDerm, notamment les restrictions d'adaptation/diffusion; ne pas présumer que des poids publics sont librement redistribuables.

Créer `model_info.json` avec exactement `model_version`, `dataset_version` (version approuvée), `weights_sha256`, `preprocessing` (objet décrivant resize/normalisation/etc.), `classes` (ordre approuvé), `package_manifest_sha256`. Calculer les deux SHA sur les véritables poids et le manifeste, par `Get-FileHash`; aucun exemple de faux digest ne vaut une provenance. Le script ne charge aucun poids pickle automatiquement. Un callback reste du code exécutable fourni par P3 : utiliser uniquement un module de confiance.

```powershell
python -m examples.export_probabilities --package data/packages/P3-v0.5.0-approved --partition calibration --image-root data/raw/ham10000 --adapter my_adapter:predict_batch --model-info model_info.json --weights chemin/poids_du_modele --output predictions/M1-calibration.parquet
python -m examples.export_probabilities --package data/packages/P3-v0.5.0-approved --partition test_inputs --image-root data/raw/ham10000 --adapter my_adapter:predict_batch --model-info model_info.json --weights chemin/poids_du_modele --output predictions/M1-test.parquet
```

Ces commandes s'exécutent dans l'environnement du modèle P3 ayant le code P2 installé. Elles refusent le paquet candidat. Chaque image est vérifiée par SHA **avant inférence**. Le SHA des poids, les classes, versions, prétraitement et référence approuvée sont contrôlés, puis enregistrés dans le sidecar `.provenance.json`. Remettre à P2 les deux Parquet **et leurs sidecars**. Les sorties de callback technique sans ces informations restent marquées non éligibles à une évaluation officielle.

## Une commande côté P2

```powershell
.\scripts\evaluate-p3.ps1 -Split data/splits/ham-v0.5.0-frozen -Package data/packages/P3-v0.5.0-approved -CalibrationPredictions predictions/M1-calibration.parquet -TestPredictions predictions/M1-test.parquet -Config configs/M1-approved.json -Output reports/M1-approved-run1
```

Le config contient l'endpoint, classes, positifs et version de données approuvés, la version M1 exacte et les paramètres statistiques préspécifiés. Le moteur vérifie reçu/sceau, appartenance exacte des références, réserve de calibration, versions et sidecars, puis calibre, évalue, enregistre MLflow et génère le rapport. L'artefact de calibration est lié au split, au paquet, au modèle, aux poids et au prétraitement. Des prédictions déplacées avec leur sidecar peuvent rester portables; une référence non inscrite ou altérée ne devient pas approuvée par déplacement.

Pour `compare`, les données réelles exigent `--release`, `--package`, `--left-model`, `--right-model`, le fichier test exact du manifeste et les sidecars compatibles. Les anciennes commandes fit/evaluate ne servent plus aux évaluations officielles; leur mode synthétique reste explicite. Une cohorte externe sans identifiants fiables exige une politique descriptive explicite, sans IC groupés ni affirmation d'indépendance patient; voir EVALUATION_PROTOCOL.md. ISIC/PAD/DDI restent soumis à leur propre protocole externe, sans résultats réels disponibles.
