# Recette approfondie P2 0.6.0 — 11 décembre 2026

**État courant : 234 tests réussis après les correctifs ciblés de l’audit final.** La première recette ci-dessous décrit le commit 8d6a338; la clôture ajoutée à la fin décrit sa révision.

La recette a trouvé des défauts réels, corrigés avant la nouvelle livraison. Le périmètre vérifié est le socle P2 local : données, moteur d’évaluation, dashboard et lanceurs Windows. Les modèles officiels de P3, l’API de P4 et le site de P5 restent des dépendances de l’équipe, et ne sont pas déclarés validés par cette recette.

## Résultats effectivement obtenus

| Contrôle | Résultat et preuve locale |
|---|---|
| Suite finale depuis le Bureau | **208 tests réussis, zéro échec/erreur/ignoré**, exécutés par `EXECUTER_TESTS.cmd`; `reports/verification/recette-v06-desktop-final.xml` et `.log` |
| Couverture du moteur | **90.46 %**, mesure de cette exécution; `recette-v06-desktop-coverage.json`. Ce pourcentage ne mesure pas une validité clinique. |
| Contrôles de code | Ruff et formatage validés; MyPy : 44 modules, aucune erreur |
| Interface automatisée | 12 vues réelles + 12 synthétiques, trois populations de revue, filtres, graphe et vérification du découpage; `dashboard-v0.6.0.json` |
| Manipulation du navigateur | Navigation des 24 vues ordinaires, filtres PAD/recherche, téléchargement public; puis contrôle des corrections sur le dashboard du Bureau |
| Revue isolée | 52 formes géométriques générées, 51 paires; pagination, refus de formulaire vide, deux avis fictifs contradictoires, rechargement, reprise des 50 paires restantes, export conservé sur filtre vide |
| Export réellement téléchargé | Deux avis de test et un désaccord retrouvés dans le JSON; aucun vote médical réel. Le rapport téléchargé est maintenant `REPORT_V06.md`, identique à sa source. |
| Dégradation des entrées | Exports incomplets, types invalides, NaN, matrice irrégulière, courbes manquantes, provenance incorrecte : message d’erreur, sans exception de page |
| Photos/archives | Nouveau scan SHA de **13 592 photos**, **13 571 SHA uniques**, zéro altération/manquant; SHA et taille de `raw.zip` inchangés; `recette-v06-full-integrity.json` |
| Registres médicaux réels | Les trois SQLite restent à **zéro décision**; contrôle en lecture seule |
| Documentation | 28 liens historiques réparés; aucun lien Markdown relatif cassé vers un fichier lors du contrôle |
| Distribution | ZIP du code conforme au commit livré, deux patchs appliqués sur leurs bases propres puis comparés fichier par fichier au commit; hashes dans le manifeste |

## Défauts corrigés

- Téléchargement du rapport scientifique 0.5 remplacé par le rapport 0.6; chemins des résumés de données et de masques actualisés.
- Validation de la structure complète des exports utilisés par les vues, dont booléens stricts, effectifs, calibration, risque-couverture et courbes. Le contrôle porte sur l’affichage; il ne signe pas un résultat scientifique.
- Validation du découpage après le choix automatique, puis contrôle de son intégrité. Un ancien découpage synthétique annoncé gelé sans sceau est refusé avec un message explicite.
- Remise de la pagination dans les bornes après un filtre; nom du réviseur disponible avant le formulaire, pour reprendre le travail sans soumettre un nouveau vote.
- Identité des paires alignée avec le registre par les deux identifiants d’images; export rafraîchi après enregistrement et disponible même si le filtre est vide.
- Image manquante ou modifiée signalée sans perdre les contrôles de revue; affichage conditionné aux droits, avec vérification SHA et retrait des métadonnées EXIF.
- Run MLflow local corrompu signalé et ignoré sans masquer les runs valides.
- Quatre lanceurs CMD versionnés : code de sortie réel conservé après une erreur, et absence de pause en mode automatisé explicite.
- Référence du paquet P3 et liens des documents historiques corrigés.

## Conditions et limites de l’essai

L’essai couvre ce poste Windows et les cas décrits. Il ne garantit pas l’absence universelle de défauts, une compatibilité avec tout poste ou une certification d’accessibilité. Une reconnexion du navigateur a été observée et le retour au mode réel a été vérifié; le serveur local répond HTTP 200. Les avertissements de provenance PAD restent visibles.

Le lancement de PowerShell imbriqué dans le bac à sable a été refusé par Windows (`AuthorizationManager`). Les tests des lanceurs ont donc été exécutés dans Windows natif; la politique de sécurité n’a pas été modifiée. Une ancienne exécution avec couverture, démarrée avant les dernières corrections, a été arrêtée et remplacée par l’exécution finale du Bureau. Les journaux diagnostiques ne remplacent pas le XML final réussi. Une dépréciation OpenTelemetry d’une dépendance reste signalée.

Les mesures scientifiques de référence du second audit sont conservées dans leurs preuves d’origine. Le smoke test entraîné au commit `ad6c8e9` est réutilisé comme preuve historique, pas présenté comme un nouvel entraînement sur le commit de recette. `uv.lock` et le moteur scientifique n’ont pas changé pendant ces corrections d’interface. L’audit de dépendances antérieur reste daté : DVC demeure isolé et suspendu, sans prétendre une correction de ses cinq avis distincts.

## Travail restant

Deux vrais réviseurs P2 doivent examiner les similarités et conserver leurs désaccords. P2/P3 doivent valider endpoint, mapping, rejet et exclusions, puis trois personnes distinctes approuver le protocole avant un nouveau gel. P3 doit fournir les modèles et leurs prédictions liés aux poids/prétraitements; P2 devra évaluer ces modèles et faire recalculer les résultats par un second membre. PAD reste en quarantaine de provenance, DDI absent sans autorisation personnelle. La vraie recette à cinq volontaires, l’intégration P4/P5 et la résolution de DVC restent à faire. Aucun push, PR ou merge n’a été réalisé.

Lire [le suivi](docs/p2/PROGRESS.md), [le second audit](AUDIT_CORRECTIONS_V2.md), [le guide Windows](GUIDE_LANCEMENT_WINDOWS.md) et [la checklist](CHECKLIST_VALIDATION_FINALE.md).

## Clôture ciblée après l’audit du commit 8d6a338

**234 tests réussis, zéro échec/erreur/ignoré; couverture 90.50 %.** Ruff et formatage validés; MyPy valide toujours les 44 modules. Les 26 régressions supplémentaires concernent exclusivement les points demandés. XML, journal, couverture et résumé sont dans `reports/verification/final-fixes-*`; les faits agrégés partageables sont dans [VALIDATION_FINALE.json](docs/p2/VALIDATION_FINALE.json). La suite a été exécutée dans Windows natif.

Le protocole signé doit maintenant préciser les cibles de spécificité/sensibilité, risque maximal, objectif binaire ou multiclasse, méthode de calibration, méthode/niveau/répétitions/graine du bootstrap et critères/dimensions des sous-groupes. Calibration officielle, évaluation directe et pipeline, externe et comparaison refusent un écart. Le manifeste et son reçu scellé lient ces paramètres. Les anciens brouillons sans plan explicite ne suffisent plus. Aucun réglage réel n’a été choisi à la place de l’équipe.

La liste de paires doit correspondre exactement à l’union des sources amont déclarées, empreintes et effectifs contrôlés. L’inventaire est lié au candidat, au protocole et revérifié au gel. L’équipe doit approuver la couverture de tous les audits connus : ces contrôles ne prouvent pas qu’une source inconnue ou intentionnellement omise n’existe pas. Lire [la procédure actualisée](docs/p2/FREEZE_PROTOCOL.md).

La politique numérique refuse toute entrée hors [0,1] ou non finie, accepte uniquement un écart absolu de somme de 1e-6, puis renormalise explicitement la ligne avant tout calcul. L’exemple [0, 0.5000002, 0.5000002] donne un score positif de 1 et passe le pipeline complet synthétique; les probabilités réellement invalides restent refusées. La somme des classes positives borne seulement l’arrondi résiduel à 1 après validation. Les scores binaires directs restent stricts.

Les trois registres réels restent vides et le découpage médical n’a pas changé. Les preuves du scan intégral antérieur sont conservées comme preuves réutilisées, sans annoncer un nouveau scan. PAD/DDI, validation humaine et intégration P3 restent les étapes suivantes. Le développement exploratoire est arrêté.

La branche personnelle `benji/p2-data-evaluation` a été créée localement. Le push a été explicitement autorisé dans le chat; au contrôle initial le compte benjAttack667 dispose seulement du droit de lecture et GitHub refuse la création distante (403). Le [retour GitHub](RETOUR_GITHUB.md) décrit les branches et les commandes de récupération après publication. Aucune PR ni fusion dans main n’a été demandée.
