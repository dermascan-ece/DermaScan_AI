# Rapport de validation technique et limites scientifiques P2 0.6.0 — 11 décembre 2026

Reprise de `eb0cfbf` sur `feat/p2-data-evaluation`. Les trois problèmes du second audit ont été reproduits et corrigés, sans reconstruire le socle existant. **Aucun gel réel, aucune approbation inventée, aucun score clinique officiel et aucune écriture distante.**

## Vérification exécutée

Baseline **161/161**. Version finale **192 tests réussis**, puis **192** dans l’environnement installé vierge depuis uv.lock. Couverture globale **90.65 %**, CLI **71.07 %**. Ruff et MyPy validés (43 modules). La couverture n’est pas un indicateur clinique. Les temps détaillés sont dans les XML; ils dépendent du poste et des tâches concurrentes. Une dépréciation OpenTelemetry issue d’une dépendance reste signalée sans masquer un échec.

Le scan complet 0.6 relit les **13 592 photos**, confirme **13 571 SHA uniques**, zéro altération/manquant, et le SHA original de raw.zip. Trois datasets : HAM 10 015/10 013, ISIC 1 279/1 275, PAD 2 298/2 283. Les **11 288** fichiers HAM/ISIC aux droits revus ne sont pas un effectif de patients indépendants. Les originaux et leurs masques restent intacts; aucune nouvelle copie des images.

## Corrections finales

| Lot | Réalisation | Limite |
|---|---|---|
| Rejet | Risques multiclasse/binaire distincts, objectif explicite, deux courbes et couverture par catégorie/groupe | Sélection empirique sur validation, aucune garantie clinique |
| IC | Détection de dégénérescence, null pour bornes non fiables, groupes positifs/négatifs et avertissements | Aucun modèle d’incertitude groupée inventé; exact binomial réservé à une indépendance justifiée |
| Contrats | Probabilités/vides/annotations/groupes contrôlés dans les API numériques directes | Les résultats indéfinis restent null |
| Intégrité | CLI et fonctions réelles exigent contextes officiels, source et modèle/calibration liés | Hash/nom déclaratif sans authentification d’un signataire |
| Paquet P3 | Candidat 0.6 p3-1.1, tuning/calibration/test hashés, mapping/poids recalculés depuis source | Toujours interdit à l’entraînement avant gel approuvé |
| Externe | Contexte de cohorte revu, provenance et prédictions liées, mode image descriptif sans IDs | Sources externes non approuvées, indépendance/préentraînement à documenter |
| Graphe/revue | Preuves 0.5 inchangées réutilisées, 184 ponts prioritaires, guide humain opérationnel | Zéro vote; 7 030 candidats/52 groupes et 3 883 croisés non résolus |
| Dashboard | 12 vues réelles + 12 synthétiques par AppTest, filtres, graphe, erreurs, SHA; navigateur Chrome réel et export vérifiés | Pas une recette utilisateur à 5 personnes ni certification WCAG |
| MLOps/sécurité | Core sans avis connu dans le scan; MLflow local; DVC suspendu | 5 avis distincts dans l’environnement DVC isolé; aucune correction présumée |
| Livraison | Code, scripts Windows, guides, ZIP/patchs et preuves agrégées | Les données privées restent à leur emplacement d’origine |

Le candidat A reste 7 673/1 161/1 179, C 7 673/1 149/1 172, B non généré. Le noyau dense du graphe n’est pas artificiellement supprimé; les 2 297 photos de la grande composante ne sont pas une identité clinique. PAD officiel CSV HTTP 403 et liste HTTP 404 lors du contrôle 0.6 : quarantaine conservée. DDI absent, aucun accord accepté. Les contrôles et figures de masques 0.5 sont réutilisés comme tels, sans prétendre une nouvelle analyse médicale.

## Dernières actions de l’équipe

Deux P2 doivent réaliser la revue, conserver les désaccords/incertitudes et exporter les décisions. P2/P3 arrêtent mapping, endpoint, politiques de rejet/exclusions, puis trois personnes distinctes signent le protocole et créent un nouveau release gelé. P3 fournit prétraitement, poids et prédictions avec sidecars; P2 exécute la commande unique et un second membre recalcule les chiffres. PAD exige des preuves officielles, DDI une inscription/autorisation personnelle. P4/P5 intègrent les agrégats approuvés et l’avertissement. P1/P5 organisent la vraie recette utilisateur et les répétitions. La publication GitHub attend l’autorisation explicite du propriétaire.

Lire [le second audit](../../AUDIT_CORRECTIONS_V2.md), [le guide Windows](../../GUIDE_LANCEMENT_WINDOWS.md), [la revue](../../GUIDE_REVUE_HUMAINE.md), [P3](INTEGRATION_P3_V06.md), [les datasets externes](DATASETS_EXTERNES_V06.md), [la soutenance](../../GUIDE_SOUTENANCE_P2.md) et [la checklist finale](../../CHECKLIST_VALIDATION_FINALE.md).

Recette approfondie après livraison : **208 tests réussis depuis le Bureau**, corrections des parcours d’interface et des lanceurs Windows. Lire [les détails et limites](../../RECETTE_COMPLETE_P2.md). Les chiffres 192 et 90,65 % ci-dessus décrivent la première validation 0.6; la nouvelle mesure de couverture est 90.46 %.

Clôture après audit final de 8d6a338 : **234 tests réussis**, couverture 90.50 %, protocole statistique lié aux approbations, sources de paires complètes contrôlées et arrondis cohérents. Aucun changement du découpage médical. Voir [la recette actualisée](../../RECETTE_COMPLETE_P2.md) et [le retour GitHub / branche personnelle](../../RETOUR_GITHUB.md). Le push est autorisé; sa réalisation dépend du droit Write du compte connecté.
