# Points à décider avec P3 (et l'encadrant)

Document simple pour la prochaine réunion. Pour chaque point : la question, pourquoi elle compte, et une **proposition par défaut** si le groupe ne se prononce pas.
Statut : [ ] à décider · [x] décidé.

## A. Les classes et les risques

| # | Question | Pourquoi c'est important | Proposition par défaut | Statut |
|---|----------|--------------------------|------------------------|--------|
| 1 | Quel niveau de risque pour chaque classe (exigence F2) ? Exemple : `mel` = « consulter vite », `nv` = « surveiller ». | Le site ne donne pas un diagnostic, il oriente. Il faut savoir quoi dire pour chaque classe. | `mel`, `bcc` : consulter rapidement ; `akiec` : consulter ; `nv`, `bkl`, `df`, `vasc` : surveiller. À faire valider par une personne compétente. | [ ] |
| 2 | Pour l'évaluation « malin / pas malin », quelles classes comptent comme « malin » ? | DDI et ISIC 2016 sont binaires. Il faut traduire les 7 classes en deux groupes. | `mel`, `bcc` = malin. `akiec` (précancéreuse) : à trancher, on garde un résultat séparé pour ne pas fausser les chiffres. | [ ] |
| 3 | Que faire du `SCC` de PAD-UFES-20 ? Il est « hors classes » dans PAD, alors que le carcinome in situ de DDI est classé `akiec`. | Un même type de lésion est classé de deux façons. | Aligner les deux : mettre l'in situ dans `akiec` et l'invasif hors classes, ou tout laisser hors classes. | [ ] |
| 4 | Six maladies de DDI sont à classer : `inverted-follicular-keratosis`, `acral-melanotic-macule`, `glomangioma`, `hematoma`, `squamous-cell-carcinoma`, `...-keratoacanthoma`. | Elles pèsent sur les comptes par classe. | Les laisser `hors_classes` tant qu'une personne compétente n'a pas validé. | [ ] |

## B. Les données et le découpage

| # | Question | Pourquoi c'est important | Proposition par défaut | Statut |
|---|----------|--------------------------|------------------------|--------|
| 5 | Proportions et graine du découpage HAM10000 | Le jeu de test sera figé en semaine 4 : après, on n'y touche plus. | 70 % entraînement, 15 % validation, 15 % test, graine 42 (déjà dans la PR). | [ ] |
| 6 | Valeurs manquantes de HAM10000 (`age` 57, `sex` inconnu 57, `localization` inconnue 234) | Le modèle doit savoir quoi faire avec ces cas. | Garder les images et ne pas utiliser ces colonnes au début (seule l'image compte). | [ ] |
| 7 | Où régler le seuil de « résultat incertain » ? | Le régler sur le jeu de test fausse l'évaluation. | Sur la validation de HAM10000. Option : garder une petite partie de PAD-UFES-20 (par patient) si le seuil marche mal sur les photos de smartphone. | [ ] |
| 8 | Comment compenser le déséquilibre des classes (`nv` = 67 %) ? | Un modèle qui répond toujours `nv` aurait déjà 67 % de bonnes réponses. | Poids par classe dans l'entraînement, et mesurer la sensibilité par classe, pas seulement le pourcentage de bonnes réponses. | [ ] |
| 9 | ISIC 2016 et HAM10000 ont-ils des images en commun ? | Des images communes fausseraient l'évaluation. | Le vérifier (identifiants ISIC ou comparaison d'images) avant de figer le test. | [ ] |

## C. L'évaluation

| # | Question | Pourquoi c'est important | Proposition par défaut | Statut |
|---|----------|--------------------------|------------------------|--------|
| 10 | Évaluation par teinte de peau : DDI n'a que 7 mélanomes par teinte. Que fait-on ? | Avec si peu de cas, la sensibilité du mélanome par teinte n'est pas fiable. | Évaluer en « malin / pas malin » par teinte, donner les intervalles de confiance, et écrire clairement la limite dans le rapport. | [ ] |
| 11 | Qui recalcule les métriques ? | Le cahier des charges demande un second membre. | Benji ou Childéric relance les notebooks et le code d'évaluation, et confirme les chiffres. | [ ] |

## D. Papiers et validations

| # | Question | Proposition | Statut |
|---|----------|-------------|--------|
| 12 | Autorisations orales (PanDerm, DDI, redimensionnement) du 3 décembre | Demander une confirmation écrite à Dr Taha Ridène, avec M. Camara en copie. | [ ] |
| 13 | Descriptions médicales de `docs/classes_lesions.md` | Faire relire par l'encadrant ou une personne compétente avant de les citer dans le rapport. | [ ] |

## À retenir

- Le projet **oriente**, il ne pose pas de diagnostic. Chaque message doit le dire.
- Une erreur grave : dire « rassurant » à quelqu'un qui a un mélanome. C'est pourquoi la sensibilité du mélanome est la métrique prioritaire.