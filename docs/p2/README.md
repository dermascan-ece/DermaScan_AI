# P2 Données et évaluation — DermaScanAI 0.6.0

Commencer par [le lancement Windows](../../GUIDE_LANCEMENT_WINDOWS.md), [l'avancement vérifié](PROGRESS.md), [le rapport](REPORT_V06.md), [le second audit](../../AUDIT_CORRECTIONS_V2.md), [la revue](../../GUIDE_REVUE_HUMAINE.md) et [la soutenance](../../GUIDE_SOUTENANCE_P2.md). Le test médical reste non gelé et les modèles officiels non évalués.

```powershell
.\scripts\setup.ps1
.\scripts\launch-dashboard.ps1
.\scripts\verify-data.ps1
.\scripts\run-tests.ps1
.\scripts\generate-reports.ps1
```

Les données sont privées et absentes du ZIP du code. Pour le détail des prérequis, de la restauration et des limites, lire QUICKSTART_V05.md. Les tests sans corpus restent synthétiques; les tests réels indiquent leurs prérequis absents, sans téléchargement automatique.

- [P2-A](REVIEW_P2_A.md) et [P2-B](REVIEW_P2_B.md) : examiner, reprendre et résoudre les désaccords.
- [Graphe](GRAPH_V05.md) : comprendre les 2 297 photos et prioriser les ponts sans supprimer de lien.
- [Gel](FREEZE_PROTOCOL.md) : trois approbations réelles, hashes, mapping et nouvelles versions.
- [P3](INTEGRATION_P3_V06.md) : paquet aveugle, exports vérifiés et évaluation en une commande.
- [Provenance](PROVENANCE_V05.md), [métriques](EVALUATION_PROTOCOL.md), [équité](FAIRNESS_PROTOCOL.md), [masques](MASKS_V04.md), [sécurité](SECURITY_REVIEW.md).
- [Synthèse équipe](TEAM_SUMMARY_V05.md), [architecture](ARCHITECTURE.md), [intégration Git](INTEGRATION_GIT.md), [matrice](REQUIREMENTS_TRACEABILITY.md).

Le dashboard reste à douze vues et sépare données réelles et démonstration synthétique. Revue historique, ponts et inter-datasets sont dans Data Quality. Le graphe détaillé est chargé à la demande. Les profils sont déclaratifs; aucune revue ou signature n'est fabriquée.

Les rapports historiques 0.3/0.4 restent archivés. Les noms de certains artefacts source 0.4 sont conservés pour ne pas modifier leur identité; le paquet courant est P3-v0.6.0-candidate, schéma p3-1.1. La documentation actuelle prévaut sur les procédures historiques de fit/gel sans ces contrôles.

Recette approfondie après livraison : **208 tests réussis depuis le Bureau**, corrections des parcours d’interface et des lanceurs Windows. Lire [les détails et limites](../../RECETTE_COMPLETE_P2.md). Les chiffres 192 et 90,65 % ci-dessus décrivent la première validation 0.6; la nouvelle mesure de couverture est 90.46 %.

Clôture après audit final de 8d6a338 : **234 tests réussis**, couverture 90.50 %, protocole statistique lié aux approbations, sources de paires complètes contrôlées et arrondis cohérents. Aucun changement du découpage médical. Voir [la recette actualisée](../../RECETTE_COMPLETE_P2.md) et [le retour GitHub / branche personnelle](../../RETOUR_GITHUB.md). Le push est autorisé; sa réalisation dépend du droit Write du compte connecté.
