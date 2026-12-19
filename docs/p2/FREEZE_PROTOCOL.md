# Procédure de gel du test — trois approbations réelles requises

**État actuel : aucun gel.** Les trois signataires requis sont P2-A, P2-B et un représentant P3, avec trois identités distinctes. Les formulaires locaux sont des attestations déclarées, pas une authentification ni une preuve de validation clinique. Le protocole conservateur peut être approuvé sans inventer des décisions individuelles sur les 7 030 cas; les inconnus doivent rester co-localisés ou explicitement exclus selon la politique approuvée.

## Préparation par P2

Depuis la racine du dépôt :

```powershell
.\scripts\generate-reports.ps1
```

Le dossier historique **`data/reviews/freeze-v0.5.0-audit/`** contient un ancien brouillon, pas une approbation. Après les correctifs de l’audit final, préparer un **nouveau bundle** avec `data prepare-freeze CANDIDAT PAIRES DECISIONS NOUVEAU_BUNDLE`. `generate-reports.ps1` vérifie les artefacts locaux mais ne remplit ni les paramètres scientifiques ni les approbations humaines. Les anciennes signatures ne couvrent pas les nouvelles exigences.

À côté de `paires.json`, fournir `paires.sources.json`, inventaire complet des sources amont distinctes du fichier de gel. Exemple de structure uniquement, les effectifs et empreintes doivent venir des fichiers réellement audités :

```json
{
  "candidate_manifest_sha256": "SHA256_REEL_DU_MANIFESTE_CANDIDAT",
  "coverage_statement": "Décrire les audits couverts, les alias canoniques et les exclusions à examiner",
  "sources": [
    {"path": "chemin/vers/source_complete.json", "sha256": "SHA256_REEL", "pair_count": 123}
  ]
}
```

Le code vérifie chaque empreinte et effectif, puis l’égalité exacte de l’ensemble des paires non orientées du gel avec l’union des sources. Les doublons dans le fichier de gel, listes tronquées, sources modifiées et absence d’inventaire sont refusés. Les chemins relatifs sont résolus depuis l’inventaire. La provenance est liée au protocole et revérifiée au gel. **Les humains doivent confirmer que l’inventaire couvre tous les audits connus**, notamment les comparaisons entre datasets; un hash ne peut découvrir une source volontairement omise. Ne pas utiliser un échantillon de calibration humaine ou une page filtrée comme source complète. Les liens concernant des observations exclues restent dans l’inventaire, sans réintroduire ces observations.

P2-A et P2-B examinent les décisions réellement enregistrées, conflits et ambiguïtés. Les désaccords bloquent le gel. Un accord d'indépendance contradictoire à une identité connue est refusé. Une quarantaine approuvée doit être exclue de la livraison. Les contraintes sur les paires sont recalculées; un lien non résolu ne peut traverser les partitions. Les exclusions et distributions doivent être relues, notamment df/vasc et le grand groupe de 2 297 images. Les identifiants patients inconnus restent une limite.

## Approbation, sans automatisation des signatures

1. Compléter `dataset_version`, le mapping `labels`, `classes`, `positive_labels`, `endpoint` et `statistical_parameters`. Ce dernier est initialement `null` : aucun réglage scientifique n’est approuvé par défaut. Il doit contenir `target_specificity`, `target_sensitivity`, `max_validation_risk`, `rejection_objective`, `temperature_scaling`, `bootstrap_repeats`, `seed`, `min_subgroup_size`, `min_subgroup_groups`, `external_identity_policy`, ainsi que les méthodes explicites `calibration_method` (`temperature_scaling` ou `identity`, cohérente avec le booléen), `bootstrap_method` (`grouped_percentile`), `bootstrap_confidence_level` (`0.95`) et `subgroup_dimensions` (`["skin_tone", "dataset", "image_type"]`). La fonction `scientific_parameters(config.model_dump())` extrait le format canonique depuis un `EvaluationConfig` validé. Le choix médical et ces valeurs appartiennent à l’équipe.
2. Relire le protocole final ensemble. Calculer son SHA :

```powershell
(Get-FileHash -LiteralPath 'data/reviews/freeze-v0.5.0-audit/protocol.json' -Algorithm SHA256).Hash.ToLower()
```

3. Chacun remplit séparément une copie de son modèle, nommée `approval-P2-A.json`, `approval-P2-B.json` ou `approval-P3.json` : nom, rôle, date ISO avec fuseau, SHA exact du protocole final, critères effectivement vérifiés et notes. Ne pas remplacer les faux par des vrais sans effectuer les vérifications. Les deux critères supplémentaires `statistical_parameters_approved` et `known_pair_sources_complete` doivent être réellement examinés, comme les autres critères.
4. Si les décisions, références ou exclusions changent, préparer une **nouvelle version** du bundle. Les anciennes signatures ne sont pas réutilisées silencieusement. La commande `data prepare-freeze --help` indique les quatre entrées et le nouveau répertoire de sortie; ne pas écraser un protocole déjà relu.

## Commandes à exécuter seulement après les trois approbations

```powershell
uv run dermascan data freeze-test data/reviews/freeze-v0.5.0-audit/protocol.json data/reviews/freeze-v0.5.0-audit/approval-P2-A.json data/reviews/freeze-v0.5.0-audit/approval-P2-B.json data/reviews/freeze-v0.5.0-audit/approval-P3.json data/splits/ham-v0.5.0-frozen
uv run dermascan data verify-split data/splits/ham-v0.5.0-frozen
uv run dermascan data p3-package data/splits/ham-v0.5.0-frozen data/packages/P3-v0.5.0-approved
```

Le gel crée un **nouveau dossier**, conserve le candidat, applique le mapping approuvé et écrit les quatre références, un reçu des décisions/approbations et un sceau du manifeste. Les hashes et distributions sont vérifiés. Conserver indépendamment le SHA de `freeze_seal.json` dans l'espace privé de P2/P1. Des modifications accidentelles de références, manifeste ou reçu sont détectées; une personne pouvant remplacer tous les fichiers et leurs empreintes n'est pas arrêtée par de simples hashes. Il ne s'agit pas de signatures cryptographiques d'identité.

Les anciens appels directs `freeze_split` ne peuvent geler des données réelles. Un mode `synthetic=True`, réservé aux images explicitement synthétiques et marqué dans le manifeste, demeure pour les tests. `approve-split` historique ne sert plus au gel réel.

Le manifeste gelé conserve `approved_statistical_parameters`, lié au protocole dans le reçu et le sceau. Les appels officiels de calibration, d’évaluation interne/externe et de comparaison refusent une configuration différente; `compare` vérifie aussi ses arguments effectifs de bootstrap. Un changement scientifique nécessite un nouveau protocole approuvé, sans réécrire le jeu de test existant.

Les labels test et reçus privés restent côté P2. Le paquet P3 ne contient qu'un test sur liste blanche sans labels. La réserve de calibration est couverte par le manifeste du paquet, vérifiée contre la validation source; aucun fichier non suivi n'est ajouté au dossier gelé. Une modification nécessite une nouvelle version. Le gel interne ne valide ni les cohortes externes encore ambiguës ni l'utilisation clinique du prototype.
