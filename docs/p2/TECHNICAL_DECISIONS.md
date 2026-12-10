> **Version actuelle : P2 0.5.0.** Voir [PROGRESS.md](PROGRESS.md), [REPORT_V05.md](REPORT_V05.md), [FREEZE_PROTOCOL.md](FREEZE_PROTOCOL.md) et [INTEGRATION_P3_V05.md](INTEGRATION_P3_V05.md). Les procédures historiques ci-dessous ne remplacent pas le gel à trois approbations et les contrôles de provenance actuels.

> **Situation 0.4.0 :** voir [PROGRESS.md](PROGRESS.md) et [REPORT_V04.md](REPORT_V04.md). Les sections 0.3 ci-dessous décrivent l'historique : les masques sont désormais identifiés et autorisés pour la recherche CC BY-NC 4.0; PAD reste en quarantaine. Candidat actuel : 7 673 / 1 161 / 1 179, non gelé. Paquet P3 et documentation actuelle : [INTEGRATION_P3_V04.md](INTEGRATION_P3_V04.md).

# Décisions techniques et limites

| Décision | Valeur observée / justification | Coût et limite |
|---|---|---|
| Conserver Python 3.12 + uv | Environnement initial puis environnement propre installés depuis uv.lock | Les paquets sont figés; aucune promesse de compatibilité Linux non testée localement |
| Polars + Parquet comme moteur principal | Sur le catalogue réel : groupement médian 13,61 ms en eager, 4,75 ms en lazy | Cache disque chaud; un benchmark local ne prédit pas tous les volumes |
| DuckDB optionnel, requête SQL bornée | Même résultat vérifié, médiane 25,01 ms, donc pas de remplacement de Polars | Utile pour requêtes interop SQL; coût de démarrage et allocation supérieur sur ce petit catalogue |
| Pydantic + Pandera | Contrats sémantiques et tabulaires; IDs uniques, provenance du phototype, quarantaine | MyPy est configuré pour vérifier les corps, pas en mode strict intégral |
| Cache SQLite JSON des mesures d’image | Benchmark contrôlé, même code et mêmes 1 000 images : 14,00 s puis 2,48 s (×5,64), catalogues identiques; 1 000 hits et zéro décodage au second passage | Cache du système de fichiers non purgé; résultat local sur un sous-ensemble, sans extrapolation. Protocole/version des bibliothèques dans la clé |
| pHash + dHash avec index BK-tree | Pas de comparaison exhaustive stockée; 17 704 paires uniques mesurées | Le dHash seul produit de nombreux faux candidats; limite de volume et revue humaine, aucun retrait automatique |
| Groupes transitifs | Patient, lésion, SHA-256, doublon confirmé et parent d’augmentation | Les IDs fournis peuvent être erronés; une suspicion visuelle inter-partitions a été trouvée malgré les contraintes connues |
| Candidat puis approbation | Empreintes et anti-fuite vérifiés; évaluation finale bloquée avant revue | La déclaration de deux relecteurs n’est pas une signature cryptographique ni une validation médicale |
| Bootstrap groupé explicite | Tirages appariés, métriques indéfinies à null, contrôle des tirages valides | IC conditionnels aux paramètres de validation; pas de garantie clinique |
| MLflow local | Run d’audit réel enregistré, expériences de modèles testées sur fixtures | Pas de serveur externe; UI MLflow serveur non validée ici, lecture du file store dans Streamlit |
| DVC optionnel et local | Pipeline réel prepare → audit → candidat exécuté, dvc.lock produit | Dépendance diskcache : avis de sécurité non corrigé signalé; voir SECURITY_REVIEW.md. Pas de remote ni de push de données |
| Plotly + Streamlit | Figures hors ligne, dashboard à 12 vues, espaces réels/synthétiques distincts | Figures testées par AppTest; données de modèles réels absentes |
| Pillow/OpenCV/ImageHash | Mesures par image, aucun chargement de toutes les images en RAM | Heuristiques techniques, pas un score validé de qualité clinique |
| PyArrow | Interop Parquet/SQL et conversion des résultats DuckDB | Pas de seconde copie analytique persistante inutile |

FiftyOne n’est pas initialisé : sa pile et ses services ne sont pas nécessaires pour la revue locale de paires maintenant disponible dans Streamlit. L’extension reste optionnelle. FAISS/embeddings ne sont pas justifiés pour 10 015 images à ce stade. Aucun modèle de représentation n’est téléchargé sans vérifier licence et préentraînement.

Fairlearn, MAPIE, Cleanlab, TorchMetrics, Statsmodels, Albumentations, Quarto et Marimo ne sont pas des intégrations revendiquées. Les fonctions nécessaires ont des implémentations explicites et des tests; les bénéfices de ces outils restent à démontrer avec les modèles réels. Hydra peut être présent comme dépendance transitive de DVC, ce qui ne signifie pas que le projet l’utilise comme système de configuration.

Docker et GitHub Actions sont configurés. Le moteur Docker était indisponible et le dépôt distant est en lecture : aucune image construite ni CI distante réussie n’est annoncée. Aucun service payant ou entraînement GPU n’est requis par P2.

## Mesures et décisions 0.3.0

L’import a traité 7 250 511 955 octets compressés en flux; 25 125 fichiers, 10 015 photos HAM réutilisées sans copies/liens, 13 592 photos de classification, 10 015 masques et 1 514 AppleDouble. Les métadonnées du répertoire central ZIP sont chargées, jamais l’ensemble des images.

Une contrainte provisoire pHash a été préférée à un modèle d’embeddings supplémentaire pour le candidat : toutes les paires pHash signalées sont maintenues dans une partition, sans leur attribuer une identité clinique. Zéro pHash inter-partition dans cette proposition; 7 030 dHash restent ouverts. La revue HTML autonome évite un serveur FiftyOne additionnel. Aucun gain d’embeddings/FAISS ou performance clinique n’est revendiqué.

DVC est retiré du moteur et déplacé dans tools/dvc avec lock séparé, limité aux agrégats. Son avis diskcache reste ouvert; cette isolation n’est pas un confinement OS. Les manifestes JSON/SHA assurent le versionnement réel des données. Voir SECURITY_REVIEW.md.

L’exporteur d’inférence par callback permet à P3 d’utiliser PyTorch ou ONNX sans importer ces dépendances lourdes dans P2; seules les probabilités et leur contrat sont validés ici. La NLL utilise désormais epsilon float64, vérifiée contre scikit-learn sur déséquilibres et scores ex æquo incluant 0/1. Les anciens chronométrages ne sont pas extrapolés à cette version plus large.
