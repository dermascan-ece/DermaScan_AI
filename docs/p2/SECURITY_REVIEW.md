# Revue de sécurité locale

## Corrections appliquées

- ZIP : validation de tous les membres avant écriture, refus des chemins absolus/traversants, liens et fichiers spéciaux, chiffrement, collisions de casse/Unicode, noms réservés Windows et conflits fichier/dossier. Limites de nombre et de volume décompressé; contrôle CRC en flux, SHA-256 et manifeste. Les originaux ne sont pas modifiés.
- Refus d’écraser un fichier existant ou un reste d’extraction ambigu. Vérification des liens sur les chemins temporaires également.
- HTTPS obligatoire, y compris les redirections; digest source et SHA-256 local distincts; récupération d’un téléchargement partiel déjà complet sans nouveau transfert.
- Manifestes de split : liste fermée de quatre noms locaux, empreintes et recalcul des relations connues. Un manifeste ne peut pas faire lire `../fichier`.
- Les données sans statut d’usage explicite sont en quarantaine. Les informations d’image calculées avant une corruption ne restent plus dans un nouvel audit échoué.
- Exports publics et suivi MLflow filtrés par liste explicite de champs agrégés. L’ajout d’un champ d’erreurs ne le rend pas public automatiquement. Les images, identités par image et archives restent hors Git.
- Aucune exécution de code découvert dans une archive. Pas de chargement automatique de poids pickle. Le sous-processus de provenance Git utilise un exécutable résolu et des arguments fixes, sans shell.
- Aucun remote DVC, secret ou transfert de données médicales vers un service externe configuré. Le dashboard est destiné à une utilisation locale; ne pas le publier tel quel.

## Audit des dépendances

Le scanner pip-audit a été exécuté avec un cache local autorisé. L’environnement propre P2 avec acquisition, analytics, dashboard et tracking ne signale **aucune vulnérabilité connue** dans les dépendances auditées. Le package local dermascan-p2 n’est pas une distribution PyPI : il est exclu du verdict du registre et fait l’objet de la revue de code/tests.

L’environnement incluant DVC signale `PYSEC-2026-2447` sur `diskcache 5.6.3`, deux entrées du scanner pour le même avis. Aucune version corrigée n’est annoncée dans ce résultat. L’avis décrit l’exécution de code possible si un attaquant peut modifier un cache désérialisé par pickle. Il n’est **pas corrigé** par le projet et n’est pas masqué.

DVC reste optionnel, avec cache local de confiance sous le contrôle du seul utilisateur, sans import de caches inconnus ni partage distant. Cela réduit le scénario d’exposition mais ne constitue pas un correctif de la bibliothèque. Vérifier l’avis et une éventuelle version corrigée avant utilisation dans un environnement partagé. Le cache d’audit P2, distinct, utilise SQLite et JSON plutôt que pickle.

Les résultats bruts sont locaux : `reports/verification/dependency-audit.json`, `dependency-audit-core.json` et `bandit.json`. Un scanner sans alerte ne prouve pas l’absence de faille ni la confidentialité de tous les fichiers. Les métadonnées source, noms de fichiers, EXIF et documents de Drive devront être revus avant toute transmission à l’équipe ou publication.

## Revue Bandit

Bandit a retourné deux alertes LOW : B404 (import subprocess) et B603 (appel subprocess) dans evaluation.py. L’appel résout Git avec shutil.which, passe les arguments constants rev-parse/HEAD et ne lance pas de shell. Aucun texte fourni par un dataset n’est interpolé. Ces alertes sont conservées dans le JSON brut; elles ne sont pas masquées par une exclusion du scanner. Le PATH et l’exécutable Git local doivent rester de confiance.
