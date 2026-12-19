# Sécurité — P2 0.3.0

La revue du 10 décembre 2026 a consulté l’[avis GitHub officiel GHSA-w8v5-vhqr-4h9v](https://github.com/advisories/GHSA-w8v5-vhqr-4h9v) : CVE-2025-69872, diskcache <=5.6.3, sévérité modérée 5,2 (CVSS v4), aucune version corrigée annoncée. L’exploitation demande un accès en écriture au cache local, puis sa lecture par une application désérialisant du pickle. pip-audit répète deux entrées PYSEC-2026-2447 pour le même avis.

## Mesure appliquée

DVC/diskcache sont absents de l’environnement du moteur de données 0.3.0 et de son lock principal. Le test vérifie l’absence des deux modules. DVC est déplacé dans `tools/dvc`, avec son propre pyproject/lock/environnement. Son pipeline actif traite uniquement `reports/shareable/data_summary.json` et sa copie versionnée, sans images, données par patient ou identifiants d’image. Le cache des agrégats est distinct des anciens caches. Les pipelines DVC bruts 0.2 sont archivés et ne sont plus exécutés par les scripts de données.

Le snapshot d’agrégats a été exécuté puis ignoré à l’identique. Aucun remote, push ou téléchargement de cache n’est configuré. Un environnement virtuel sépare les dépendances, **sans constituer un confinement OS**. L’avis demeure ouvert dans cet outil optionnel; aucune alerte n’est masquée. Ne pas l’utiliser avec des caches partagés ou inconnus. Les manifestes JSON/SHA-256 du moteur assurent le versionnement réel indépendamment de DVC.

## Vérifications

- `dependency-audit-v0.3-core.json` : aucune vulnérabilité connue remontée; le package local n’est pas une distribution PyPI auditable par le registre.
- `dependency-audit-v0.3-dvc.json` : avis diskcache conservé; pas de faux verdict global vert.
- `bandit-v0.3.json` : alertes subprocess Git B404/B603 examinées; exécutable résolu, arguments fixes, shell absent. Les assertions ne servent pas à valider les entrées de l’importateur.
- Import : taille/digest source, CRC en flux, limites 40 Go/250 000 membres, chemins Windows/Unicode, liens et collisions contrôlés. Reprise avec journal, vérification des fichiers existants, refus d’écraser des données différentes. Archive originale jamais modifiée.
- Exports publics et MLflow par liste de champs agrégés. Catalogues, masques, images, identités et rapports avec vignettes restent locaux.

## Confidentialité des images

Le scan des en-têtes EXIF des 13 592 photographies a détecté **un fichier PAD portant un tag GPSInfo**. Les coordonnées n’ont été ni lues ni exportées; la présence du tag ne prouve pas qu’elles sont renseignées. Le fichier est déjà dans la quarantaine PAD et reçoit un indicateur de revue de confidentialité. Les originaux restent intacts. Le callback d’inférence P3 reçoit une copie RGB sans métadonnées EXIF.

Les identifiants PAD sont pseudonymes; les métadonnées médicales et démographiques restent sensibles même lorsqu’un dataset est public. La licence de publication ne vaut ni validation clinique ni autorisation de réidentifier une personne. Aucun PDF ni document de licence n’était présent dans raw.zip; les termes proviennent des sources externes documentées.

Docker, le contrôle d’accès d’un serveur partagé et la CI distante ne sont pas déclarés validés. Le serveur Streamlit reste lié à localhost avec télémétrie désactivée. La confidentialité d’un déploiement public exigerait un travail distinct.
