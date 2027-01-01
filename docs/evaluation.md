# Évaluation du modèle

Ce document explique **comment on mesure** le modèle, et pourquoi. Le code est dans `notebooks/06_evaluation.ipynb`. Les données sont décrites dans `docs/donnees.md`.

**État actuel : le code est prêt mais n'a été testé que sur de fausses prédictions (simulées).** Les chiffres obtenus n'ont aucune valeur médicale. Ils servent à vérifier que le code fonctionne. Les vrais résultats viendront quand P3 livrera le modèle.

Les choix marqués **provisoire** sont à valider avec P3 et l'encadrant (voir `docs/points_a_valider_P3.md`).

## 1. Pourquoi pas seulement le pourcentage de bonnes réponses ?

Dans HAM10000, 67 % des images sont des grains de beauté (`nv`). Un modèle qui répondrait toujours `nv` aurait déjà 67 % de bonnes réponses, sans jamais trouver un mélanome. On mesure donc **classe par classe**, et on s'intéresse surtout au mélanome, dont l'oubli est l'erreur la plus grave.

## 2. Les mesures

**Sensibilité par classe.** Parmi les vraies lésions d'une classe, la part que le modèle retrouve.

**Intervalle de confiance à 95 % (méthode de Wilson).** Une fourchette dans laquelle se trouve la vraie valeur. Elle est large quand il y a peu d'images. Dans le jeu de test de HAM10000, `df` et `vasc` ont environ 22 images chacun, `akiec` environ 51 : leurs fourchettes font environ 25 à 30 points de large. Une différence de quelques points entre deux classes ne prouve donc rien.

**AUC (une classe contre les autres).** Mesure si le modèle classe les lésions d'une classe plus haut que les autres. 1 = parfait, 0,5 = hasard.

**Seuil de confiance et « résultat incertain ».** Le modèle donne une probabilité par classe. La *confiance* est la plus haute. Si elle est sous le seuil, le modèle répond « résultat incertain » et invite à consulter. Un seuil haut réduit les erreurs sur les cas acceptés, mais refuse plus de cas. On mesure le **taux de rejet** et la justesse sur les cas acceptés.

**Bilan du mélanome.** Pour chaque vrai mélanome, trois issues :
- *détecté* : accepté et classé `mel` ;
- *incertain* : le modèle refuse de trancher (l'utilisateur est invité à consulter) ;
- *manqué* : accepté mais classé dans une autre classe. C'est l'erreur grave.

La **sensibilité d'alerte** est la part de mélanomes détectés ou incertains.

**Fausses alertes.** Part des lésions qui ne sont pas des mélanomes mais reçoivent quand même une alerte (classées `mel` ou incertaines). On la lit toujours avec la sensibilité : un modèle qui alerte tout le monde a une sensibilité de 100 % et ne sert à rien.

## 3. Évaluation par teinte de peau (DDI)

DDI sert uniquement à l'évaluation : le modèle ne s'y entraîne jamais.

- Évaluation **binaire** (malin ou non, colonne `malignant`), par teinte regroupée : I-II (208 images, 49 cas malins), III-IV (241, 74), V-VI (207, 48).
- Le modèle répond avec 7 classes : on additionne les probabilités des classes considérées malignes. **Provisoire : `mel` et `bcc`** ; `akiec` (précancéreuse) est laissée de côté, à décider.
- On rapporte pour chaque teinte : sensibilité d'alerte avec sa fourchette, fausses alertes, part de résultats incertains.

**Limite importante.** Il y a seulement 7 mélanomes par teinte dans DDI : une sensibilité du mélanome par teinte n'est pas fiable. On évalue donc en « malin ou non », et on l'écrit clairement dans le rapport.

**Lire les écarts entre teintes avec prudence.** Avec une cinquantaine de cas malins par teinte, le hasard seul peut créer des écarts de 15 à 20 points (constaté sur des prédictions simulées sans aucun biais). On ne conclut à une différence que si les fourchettes de confiance se chevauchent peu. **Provisoire : règle à confirmer avec P3.**

## 4. Autres jeux

- **PAD-UFES-20** : évaluation externe. Les intervalles de confiance se calculent par patient (`patient_id`) et non par image, car un patient a plusieurs photos. Seulement 11 images en V-VI : l'évaluation par teinte foncée repose sur DDI.
- **ISIC 2016** : évaluation binaire complémentaire (379 images de test, 75 malignes), avec le découpage officiel.

## 5. Ce qu'il reste à faire

- Brancher le vrai modèle de P3 et relancer le notebook.
- Décider avec P3 : seuil de « résultat incertain » et sur quelles données le régler ; classes comptées comme « malignes » ; définition d'une « alerte ».
- **Faire recalculer les métriques par un second membre** (exigence du cahier des charges).
- Évaluer PAD-UFES-20 et ISIC 2016 avec les mêmes fonctions.