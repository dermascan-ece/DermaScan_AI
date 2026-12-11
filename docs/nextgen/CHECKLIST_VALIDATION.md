# Checklist de livraison

| Contrôle | État / preuve |
|---|---|
| Sauvegarde avant modifications | Bundle Git et archive source de 18e2da1 conservés localement |
| Tests historiques | 234/234 reproduits avant modification |
| Dernière suite Python | 259 tests, 0 erreurs/échecs ; lire XML final |
| Couverture | 90.27 %, périmètre élargi à l’API |
| Build, strict TS, Ruff, MyPy | Rapports dédiés et lanceur complet |
| Vitest / Rust expérimental | 5 / 2 tests exécutés |
| Navigateurs et axe | Rapport Playwright et huit vues par moteur ; dernière recette fait foi |
| Chrome natif | Huit espaces inspectés, démo isolée |
| Sécurité | pip-audit, npm audit, Bandit ; DVC suspendu |
| Données | Vérification locale rapide ; photos et archives initiales conservées |
| Lanceurs | Sept commandes Windows ; codes de sortie dans les preuves |
| Archives | Code et preuves séparés, SHA-256, aucune donnée médicale incluse |
| Publication | Aucune tentative de push/PR/merge pendant cette mission |

## Validations réservées à l’équipe

- Deux réviseurs humains pour les similarités et désaccords ; aucun vote réel fabriqué.
- Approbation du protocole et traitement conservateur des cas suspects avant gel. Aucun nouveau découpage médical décidé ici.
- Autorisations PAD/DDI et indépendance de l’évaluation externe ; DDI non acquis, PAD quarantaine.
- P3 : poids, prétraitements, classes ordonnées et prédictions avec provenance, puis évaluation officielle selon protocole signé.
- P4/P5 : intégration de leurs contrats existants, hors remplacement par l’API de recherche.
- Utilisateurs volontaires, lecteurs d’écran, matériels GPU faibles, sessions de plusieurs heures et sécurité indépendante complète.
- Validation humaine des captures, des textes et du protocole ; scores Lighthouse à consulter, cible 90 non garantie.

Les fonctionnalités d’exploration avancée encore limitées sont listées dans RECETTE_FRONTEND. Aucun résultat absent ne doit être remplacé par un chiffre de démonstration.
