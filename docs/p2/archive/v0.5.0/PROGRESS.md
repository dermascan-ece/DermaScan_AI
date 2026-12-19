# Clôture technique P2 0.5.0 — 10 décembre 2026

Reprise de **391dd72**, sur `feat/p2-data-evaluation`, avec intégration des huit priorités de l'audit indépendant. **Aucun gel réel, aucune approbation fabriquée, aucun modèle officiel évalué, aucune écriture distante.** Les 139 tests historiques ont été reproduits avant modification (31,76 s); les fixtures ont ensuite été adaptées aux nouveaux contrats explicites de sécurité, sans affaiblir leurs assertions scientifiques.

Résultats finaux : **161 tests réussis**, puis **161** dans un environnement vierge. Couverture globale **90.75 %**, CLI **70.46 %**. Ruff et MyPy validés, 41 modules. Le parcours de gel, paquet, évaluation et comparaison est exécuté sur des fixtures; il ne représente aucune approbation humaine réelle. Le nombre de tests ou leur couverture ne démontrent pas une validité clinique. Les temps détaillés sont dans les XML; les mesures antérieures interrompues par une suspension prolongée du poste ne sont pas utilisées comme benchmarks.

## Données et exécutions réelles

Trois sources : HAM10000 **10 015 / 10 013 SHA**, ISIC 2016 **1 279 / 1 275**, PAD local **2 298 / 2 283**. Total **13 592 / 13 571**, unicité calculée globalement. Un nouveau scan de toutes les photos et de raw.zip confirme zéro changement. Archive : 7 250 511 955 octets, SHA `8add9dd8f2156aedf9b9de1d2b8afd2bdf224b20011df392c48bd6cba0c09f5d`. Les 11 288 fichiers distincts HAM/ISIC aux droits revus ne sont pas des patients uniques ni des exemples cliniquement validés. Les 10 015 masques restent distincts des photos; 1 514 AppleDouble sont exclus.

| Lot | Réalisation vérifiée | Limite restante |
|---|---|---|
| Graphe HAM | 10 013 sommets/20 138 liens; principale 2 297/18 663 | 1 118 IDs de lésions, aucun patient connu; 184 ponts contractés, noyau dense de 1 964 photos même après retrait hypothétique de tous les ponts |
| Revue | Profils locaux, trois populations, filtres, historique, reprise et consensus | Zéro vote réel; les 7 030 C et 3 883 croisés ne sont pas résolus |
| Découpages | A conservé 7 673/1 161/1 179; C 7 673/1 149/1 172 | C exclut 19 cas avec sélection; B non généré sans revue réelle; A recommandé sous approbation |
| Gel | Catalogue/distributions/licences/décisions/conflits/mapping/endpoint liés par hashes | Trois attestations P2-A/P2-B/P3 requises; contrôle déclaratif, pas authentification cryptographique |
| Paquet P3 | p3-1.1, licences/versions, test aveugle, tuning/calibration disjoints et références contrôlées | Candidat non autorisé à l'entraînement; paquet approuvé à générer après gel |
| Exports et évaluation | SHA image avant callback, poids/modèle/prétraitement/paquet liés; une commande officielle | Modèles/prédictions officiels P3 absents; pas de métrique clinique |
| Cohortes sans IDs | Politique externe descriptive explicite, IC groupés désactivés | Aucune indépendance patient inventée; protocole externe encore à valider |
| Démonstration | P2_SMOKE_TEST_BASELINE réellement entraîné sur 126 images synthétiques, 27 validation/27 réserve | Zéro photo médicale lue, pas M0; MLflow, rapports et dashboard vérifiés |
| PAD/DDI | Provenance PAD réétudiée; DDI en quarantaine par défaut sans attestation individuelle | PAD 403/404 et 250 numéros de lésion multi-patients du miroir; DDI absent |
| Masques | Provenance/licence antérieure reconfirmée, audit et métriques disponibles | 2 entièrement blancs, 119 multicomposantes; segmentation facultative, aucun Dice réel |
| Dashboard | Douze vues réelles, trois revues et graphe chargés par AppTest | Pas de capture navigateur ni certification WCAG/recette utilisateur |
| MLOps/sécurité | uv, NetworkX justifié, core scanné, DVC agrégats puis skip | diskcache vulnérable isolé, non corrigé; Docker daemon absent, CI distante non exécutée |

## Où travailler

- Catalogue versionné : `data/unified/v0.5.0/`.
- Candidat A : `data/splits/v0.4.0/allhash_guard_unique/`, conservé pour préserver son identité et l'historique.
- Étude B/C : `data/splits/v0.5.0/`; B n'existe pas physiquement sans décisions réelles.
- Paquet actuel : **`data/packages/P3-v0.5.0-final/`**, candidat p3-1.1. Les anciens paquets 0.4 et brouillons 0.5 sont conservés sans modification silencieuse.
- Gel à préparer : `data/reviews/freeze-v0.5.0-audit/`, trois formulaires faux par défaut.
- Preuves : `reports/v0.5.0/`, `reports/verification/`, `reports/synthetic-smoke-v0.5.0/`.

## Interventions restantes, sans développement facultatif supplémentaire

1. Deux P2 examinent les priorités/échantillon, conflits et règles conservatrices; préciser les cas restant incertains. Revoir les chevauchements inter-datasets avant test externe.
2. P2/P3 décident mapping clinique, endpoint, version, exclusions, distributions, préentraînement et politique de cas non résolus. Trois approbations réelles, puis nouvelle livraison gelée et paquet approuvé.
3. Récupérer le CSV PAD officiel et vérifier métadonnées et pixels; expliquer les discordances patient/lésion et le tag EXIF avant proposition de levée de quarantaine.
4. Chaque utilisateur DDI suit l'autorisation officielle; aucune acceptation/redistribution à sa place. L'adaptateur est testé uniquement sur fixtures.
5. P3 fournit M0–M3, poids/SHA/prétraitement et exports avec sidecars. P2 évalue sur protocole approuvé, fait relire les chiffres et produit les résultats réels d'équité/robustesse.
6. Recette des deux étudiants, contrôle visuel utilisateur/accessibilité, Docker et CI distante, puis intégration par le propriétaire. Aucun push/PR/merge sans autorisation explicite.
7. Extension segmentation seulement si l'équipe la retient; aucun masque réel dans le test photo seule. Maintenir DVC isolé ou le suspendre tant qu'aucun correctif n'est vérifié.

Guides : [démarrage](../../QUICKSTART_V05.md), [P2-A](../../REVIEW_P2_A.md), [P2-B](../../REVIEW_P2_B.md), [gel](../../FREEZE_PROTOCOL.md), [P3](../../INTEGRATION_P3_V05.md), [graphe](../../GRAPH_V05.md), [provenance](../../PROVENANCE_V05.md). Les corrections détaillées sont dans [AUDIT_CORRECTIONS.md](../../../../AUDIT_CORRECTIONS.md). Aucune validation scientifique finale n'est revendiquée.
