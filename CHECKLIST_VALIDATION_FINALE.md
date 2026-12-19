# Validation finale P2 0.6.0

Les cases humaines restent volontairement non cochées. Le bilan et le manifeste livrés donnent les résultats d’exécution exacts et les SHA, plutôt que des chiffres de tests recopiés avant leur fin.

## Logiciel et livraison

- [ ] Vérifier code/patch/ZIP avec les SHA du manifeste livré, puis conserver ce manifeste séparément.
- [ ] Lire les preuves baseline 161 tests et nouvelle suite, Ruff/MyPy, installation vierge, audit des dépendances, recette AppTest et constat navigateur. Distinguer « exécuté », « bloqué » et « historique réutilisé ».
- [ ] Vérifier les chemins locaux du Bureau; tester les lanceurs sur le poste de l’équipe, sans copier les datasets.
- [ ] Garder DVC séparé et suspendu pour cette livraison; ne pas ouvrir de cache partagé non fiable. Le problème diskcache n’est pas corrigé par une venv.

## Deux personnes P2 et P3

- [ ] Examiner les ponts prioritaires, les 7 030 candidats/52 groupes et les chevauchements externes; exporter les décisions réelles.
- [ ] Garder les groupes suspects co-localisés ou exclus; documenter les désaccords et l’impact des exclusions.
- [ ] Choisir A/C ou une nouvelle version justifiée, sans comparer des scores de modèles pour choisir le test.
- [ ] Valider mapping, endpoint, positifs, version de données, tuning/calibration, critères de rejet et protocole statistique.
- [ ] Trois personnes distinctes : P2-A, P2-B, P3; dates avec fuseau, critères vérifiés et SHA du protocole final.
- [ ] Geler dans un nouveau dossier, conserver le SHA du sceau, régénérer le paquet approuvé. Le test privé reste chez P2.

## Données externes

- [ ] PAD : obtenir métadonnées officielles ET preuves image par image; résoudre les contradictions du miroir. Jusqu’alors : quarantaine.
- [ ] DDI : chaque étudiant s’inscrit personnellement; aucune acceptation automatique, aucun partage du lien/dataset; clarifier les transformations autorisées.
- [ ] Cohorte externe : provenance/licence/mapping, chevauchements perceptuels et préentraînement documentés; deux attestations P2 liées au manifeste externe. Sans IDs fiables : métriques image descriptives et aucun IC patient/lésion.

## Résultats et soutenance

- [ ] P3 fournit poids de référence, prétraitement exact, classes ordonnées et probabilités avec sidecars pour calibration et test aveugle.
- [ ] P2 exécute la commande unique d’évaluation; un second membre recalcule les métriques et lit les avertissements d’IC dégénérés/petits effectifs.
- [ ] Rapporter séparément résultats complets et acceptés, risques multiclasse/binaire, couverture par catégorie/groupe, sensibilité/spécificité acceptées, IC et limites.
- [ ] P4/P5 intègrent uniquement les exports agrégés approuvés; conserver « pas un diagnostic » et les absences de données.
- [ ] Réaliser les vrais tests utilisateur (5 volontaires, P1/P5), accessibilité clavier/contrastes/lecteur d’écran, recette API et latence CPU avec modèle P3. AppTest ne les remplace pas.
- [ ] Répéter la soutenance, préparer vidéo/démo hors ligne autorisée. Aucune performance clinique ou validation humaine n’est encore acquise.
- [ ] Toute publication GitHub exige l’autorisation explicite du propriétaire : aucun push, PR ou merge dans cette phase.
