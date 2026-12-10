# Protocole d’analyse des groupes

L’objectif est une analyse descriptive et incertaine des performances, pas une preuve de discrimination ou de sécurité clinique.

1. Utiliser uniquement les annotations fournies et autorisées; conserver `skin_tone_source`. Un Fitzpatrick annoté, une estimation faite par les auteurs d’un dataset et une mesure colorimétrique sont des variables distinctes. Aucun phototype ni origine ethnique n’est inféré des pixels par P2.
2. HAM10000 v4 n’a pas de phototype dans ses métadonnées acquises. Les 10 015 valeurs sont null. Une analyse d’équité réelle selon la teinte est donc **indisponible** à ce stade.
3. DDI nécessite une inscription individuelle. PAD fournit un champ nommé `fitspatrick` dans sa distribution documentée; 2 298 photos sont maintenant locales et 2 298 métadonnées miroir sont en quarantaine; 804 fitspatrick sont absents. Ne pas annoncer leurs effectifs exploitables à partir des chiffres des publications.
4. Fixer les paramètres sur validation interne, puis comparer dataset, type d’image et phototype annoté. Publier sensibilité, spécificité, AUC, F1, FNR/FPR, calibration, rejet, effectifs et groupes indépendants. Par défaut, moins de 20 images ou 5 groupes est signalé comme insuffisant pour une comparaison descriptive courante.
5. Les écarts absolus max-min ont maintenant des IC bootstrap utilisant les mêmes clusters sur tous les groupes. Les groupes participants sont fixés avant les tirages et listés. Si une métrique devient indéfinie, le tirage n’est pas remplacé par zéro. Les inconnus ne sont pas traités comme un phototype.
6. Examiner les catégories, la prévalence, les appareils, l’âge, les sites et les modes de recrutement comme facteurs de confusion. L’absence d’un écart mesurable ne prouve pas l’équité; un écart observé ne suffit pas à en déterminer la cause.

Fairlearn n’est pas ajouté pour réécrire des métriques déjà explicites. Une comparaison numérique indépendante via Fairlearn peut être étudiée si P3 fournit des résultats réels et une question supplémentaire précise. La prédiction conforme MAPIE n’est pas implémentée; elle nécessiterait notamment un protocole de calibration et des hypothèses d’échangeabilité adaptées.


Sur le miroir observé, les phototypes V/VI ont respectivement 10 et 1 image, donc ne suffisent pas à une estimation fiable des performances. L’absence de prédictions officielles et la quarantaine empêchent toute performance réelle par phototype. Les distributions d’annotations peuvent être décrites sans inventer des sensibilités/AUC.

## Application 0.4.0 et choix Fairlearn

Les annotations manquantes sont une limite d'identification, jamais imputées par un réseau ou une supposition ethnique. Distinguer Fitzpatrick déclaré/annoté, Monk et teinte mesurée; ne pas mélanger ces échelles. Les cohortes HAM/ISIC n'ont pas les phototypes nécessaires; PAD conserve les manquants et sa quarantaine. DDI est absent : les résultats par teinte sont donc Non mesurables à ce stade.

Après protocole et prédictions : rapporter effectifs totaux/positifs/négatifs par groupe et par type d'image, sensibilité, spécificité, FNR/FPR, AUROC, calibration, rejet et IC groupés. Les groupes sans deux classes n'ont pas d'AUC; les petits effectifs et réplicats bootstrap invalides donnent null et un avertissement, jamais un score parfait. Comparer les écarts sur les mêmes tirages de patients/lésions; les patients inconnus limitent les IC à la granularité disponible. Décrire le mécanisme de sélection et les données manquantes; ajuster l'interprétation aux changements de distribution clinique/dermoscopique, sans conclure une causalité à partir de différences brutes.

[Fairlearn MetricFrame](https://fairlearn.org/main/user_guide/assessment/perform_fairness_assessment.html) fournit une structuration pertinente des métriques par groupes. Le moteur existant offre déjà ces agrégats et des IC groupés appariés; ajouter Fairlearn sans modification du protocole doublerait les dépendances sans gain ici. Il n'est pas installé dans le core et aucune exécution Fairlearn réelle n'est revendiquée. Aucun seuil par groupe n'est ajusté sur test; préspécifier la question, les groupes et la gestion des comparaisons multiples avec l'équipe.
