# Procédure de gel du test — trois approbations réelles requises

**État actuel : aucun gel.** Les trois signataires requis sont P2-A, P2-B et un représentant P3, avec trois identités distinctes. Les formulaires locaux sont des attestations déclarées, pas une authentification ni une preuve de validation clinique. Le protocole conservateur peut être approuvé sans inventer des décisions individuelles sur les 7 030 cas; les inconnus doivent rester co-localisés ou explicitement exclus selon la politique approuvée.

## Préparation par P2

Depuis la racine du dépôt :

```powershell
.\scripts\generate-reports.ps1
```

Le dossier **`data/reviews/freeze-v0.5.0-audit/`** contient `protocol.json` et trois modèles `approval-P2-A.template.json`, `approval-P2-B.template.json`, `approval-P3.template.json`. Aucune case n'est préapprouvée. Le protocole lie le manifeste candidat, son catalogue, distributions, licences, décisions consolidées, éventuelles exclusions et les paires connues par empreintes. L'export consolide les deux registres HAM sans fabriquer de vote; les protocoles originaux sont conservés dans sa provenance.

P2-A et P2-B examinent les décisions réellement enregistrées, conflits et ambiguïtés. Les désaccords bloquent le gel. Un accord d'indépendance contradictoire à une identité connue est refusé. Une quarantaine approuvée doit être exclue de la livraison. Les contraintes sur les paires sont recalculées; un lien non résolu ne peut traverser les partitions. Les exclusions et distributions doivent être relues, notamment df/vasc et le grand groupe de 2 297 images. Les identifiants patients inconnus restent une limite.

## Approbation, sans automatisation des signatures

1. Compléter `dataset_version` et le mapping `labels`, `classes`, `positive_labels`, `endpoint` dans le protocole. Le choix médical, notamment mélanome versus autres catégories, appartient à l'équipe; aucun mapping de risque n'est rempli automatiquement.
2. Relire le protocole final ensemble. Calculer son SHA :

```powershell
(Get-FileHash -LiteralPath 'data/reviews/freeze-v0.5.0-audit/protocol.json' -Algorithm SHA256).Hash.ToLower()
```

3. Chacun remplit séparément une copie de son modèle, nommée `approval-P2-A.json`, `approval-P2-B.json` ou `approval-P3.json` : nom, rôle, date ISO avec fuseau, SHA exact du protocole final, critères effectivement vérifiés et notes. Ne pas remplacer les faux par des vrais sans effectuer les vérifications. P3 valide notamment mapping, endpoint, répartition et limites d'indépendance.
4. Si les décisions, références ou exclusions changent, préparer une **nouvelle version** du bundle. Les anciennes signatures ne sont pas réutilisées silencieusement. La commande `data prepare-freeze --help` indique les quatre entrées et le nouveau répertoire de sortie; ne pas écraser un protocole déjà relu.

## Commandes à exécuter seulement après les trois approbations

```powershell
uv run dermascan data freeze-test data/reviews/freeze-v0.5.0-audit/protocol.json data/reviews/freeze-v0.5.0-audit/approval-P2-A.json data/reviews/freeze-v0.5.0-audit/approval-P2-B.json data/reviews/freeze-v0.5.0-audit/approval-P3.json data/splits/ham-v0.5.0-frozen
uv run dermascan data verify-split data/splits/ham-v0.5.0-frozen
uv run dermascan data p3-package data/splits/ham-v0.5.0-frozen data/packages/P3-v0.5.0-approved
```

Le gel crée un **nouveau dossier**, conserve le candidat, applique le mapping approuvé et écrit les quatre références, un reçu des décisions/approbations et un sceau du manifeste. Les hashes et distributions sont vérifiés. Conserver indépendamment le SHA de `freeze_seal.json` dans l'espace privé de P2/P1. Des modifications accidentelles de références, manifeste ou reçu sont détectées; une personne pouvant remplacer tous les fichiers et leurs empreintes n'est pas arrêtée par de simples hashes. Il ne s'agit pas de signatures cryptographiques d'identité.

Les anciens appels directs `freeze_split` ne peuvent geler des données réelles. Un mode `synthetic=True`, réservé aux images explicitement synthétiques et marqué dans le manifeste, demeure pour les tests. `approve-split` historique ne sert plus au gel réel.

Les labels test et reçus privés restent côté P2. Le paquet P3 ne contient qu'un test sur liste blanche sans labels. La réserve de calibration est couverte par le manifeste du paquet, vérifiée contre la validation source; aucun fichier non suivi n'est ajouté au dossier gelé. Une modification nécessite une nouvelle version. Le gel interne ne valide ni les cohortes externes encore ambiguës ni l'utilisation clinique du prototype.
