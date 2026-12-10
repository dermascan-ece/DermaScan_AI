# Transmission à P3

1. Lire EVALUATION_PROTOCOL.md et DATA_QUALITY.md. Le découpage réel est candidat, pas approuvé. Ne pas entraîner les modèles officiels sur cette proposition avant la revue des doublons et de l’endpoint.
2. Sources locales : `data/acquired/ham10000/` contient les originaux et leurs empreintes; `data/raw/ham10000/` les extractions vérifiées; `data/metadata/ham10000-v4.parquet` les annotations harmonisées; `data/splits/ham10000-v4-candidate/` les partitions proposées. Rien de cela n’est inclus dans le ZIP du code.
3. Approuver le mapping des sept classes et le positif binaire avec P2, sans assimiler mélanome et toutes malignités. Fournir `reviewed_by`, `endpoint`, `labels`. Les `standardized_label` et `risk_label` sont encore null dans les données réelles : c’est intentionnel.
4. Après approbation, produire un fichier de prédictions validation et un fichier test par modèle, avec exactement les IDs P2 et `prob_<classe>` dans l’ordre déclaré. Voir CONTRACTS.md. Les labels de référence ne doivent pas être recopiés depuis les prédictions.
5. Transmettre modèle/version, dataset/version, empreinte des poids, prétraitement, classes, données de préentraînement connues et temps d’inférence mesuré. Les exports PyTorch/ONNX natifs et leur exécution relèvent de l’adaptateur P3; P2 ne charge pas automatiquement des poids pickle provenant d’archives inconnues.
6. P2 exécute fit puis evaluate. Toute nouvelle tentative motivée par les résultats du test doit être documentée; ne pas déplacer des images ou ajuster les seuils pour améliorer un chiffre.

P2-A livre acquisition/audit/groupes; P2-B livre le contrat et les métriques. Les deux vérifient les hashes avant transmission. Aucun accès aux poids ni entraînement M0–M3 n’a été effectué dans cette phase.
