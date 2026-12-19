> **Version actuelle : P2 0.5.0.** Voir [PROGRESS.md](PROGRESS.md), [REPORT_V05.md](REPORT_V05.md), [FREEZE_PROTOCOL.md](FREEZE_PROTOCOL.md) et [INTEGRATION_P3_V05.md](INTEGRATION_P3_V05.md). Les procédures historiques ci-dessous ne remplacent pas le gel à trois approbations et les contrôles de provenance actuels.

> **Situation 0.4.0 :** voir [PROGRESS.md](PROGRESS.md) et [REPORT_V04.md](REPORT_V04.md). Les sections 0.3 ci-dessous décrivent l'historique : les masques sont désormais identifiés et autorisés pour la recherche CC BY-NC 4.0; PAD reste en quarantaine. Candidat actuel : 7 673 / 1 161 / 1 179, non gelé. Paquet P3 et documentation actuelle : [INTEGRATION_P3_V04.md](INTEGRATION_P3_V04.md).

# Transmission à P3

1. Lire EVALUATION_PROTOCOL.md et DATA_QUALITY.md. Le découpage réel est candidat, pas approuvé. Ne pas entraîner les modèles officiels sur cette proposition avant la revue des doublons et de l’endpoint.
2. Sources locales : `data/acquired/ham10000/` contient les originaux et leurs empreintes; `data/raw/ham10000/` les extractions vérifiées; `data/metadata/ham10000-v4.parquet` les annotations harmonisées; `data/splits/ham10000-v4-candidate/` les partitions proposées. Rien de cela n’est inclus dans le ZIP du code.
3. Approuver le mapping des sept classes et le positif binaire avec P2, sans assimiler mélanome et toutes malignités. Fournir `reviewed_by`, `endpoint`, `labels`. Les `standardized_label` et `risk_label` sont encore null dans les données réelles : c’est intentionnel.
4. Après approbation, produire un fichier de prédictions validation et un fichier test par modèle, avec exactement les IDs P2 et `prob_<classe>` dans l’ordre déclaré. Voir CONTRACTS.md. Les labels de référence ne doivent pas être recopiés depuis les prédictions.
5. Transmettre modèle/version, dataset/version, empreinte des poids, prétraitement, classes, données de préentraînement connues et temps d’inférence mesuré. Les exports PyTorch/ONNX natifs et leur exécution relèvent de l’adaptateur P3; P2 ne charge pas automatiquement des poids pickle provenant d’archives inconnues.
6. P2 exécute fit puis evaluate. Toute nouvelle tentative motivée par les résultats du test doit être documentée; ne pas déplacer des images ou ajuster les seuils pour améliorer un chiffre.

P2-A livre acquisition/audit/groupes; P2-B livre le contrat et les métriques. Les deux vérifient les hashes avant transmission. Aucun accès aux poids ni entraînement M0–M3 n’a été effectué dans cette phase.

## Contrat supplémentaire 0.3.0

`dermascan.p3_export.export_predictions(reference, image_root, predict_batch, classes, output, batch_size=32)` est un exporteur générique testé. Le callback reçoit une liste de PIL RGB sans EXIF et doit retourner un tableau NumPy [N, C] de probabilités dans l’ordre explicite des classes. Aucun redimensionnement, normalisation ou conversion de logits n’est supposé. Les sorties partielles, invalides, manquantes ou avec des probabilités ne sommant pas à un sont refusées avant écriture du fichier final.

Étapes pédagogiques : vérifier le manifeste candidat et attendre l’approbation du protocole; définir le mapping avec l’équipe; entraîner uniquement sur train; choisir/calibrer sur validation; créer le callback du modèle; exporter validation puis test; utiliser fit/evaluate. Pour PyTorch, placer eval() et inference_mode() dans le callback; pour ONNX, fournir une session et le prétraitement approuvé. Ces recettes n’ont pas été exécutées avec des poids officiels. Elles ne constituent pas une conversion ONNX testée ni un remplacement du travail P3.

Les contraintes `split_constraint_group` du candidat 0.3 relient provisoirement les candidats pHash, sans les qualifier de même lésion. HAM n’a pas d’ID patient. ISIC 2016 reste externe, avec identités patient/lésion inconnues; ses trois doublons exacts entre partitions source sont consignés. PAD et les masques restent en quarantaine. Le modèle technique optionnel P2_SMOKE_TEST_BASELINE n’a pas été entraîné : il ne doit pas anticiper une approbation de protocole encore absente.
