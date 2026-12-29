# Jeux de données

| Jeu | Source | Licence | Accès | Images | Type d'image | Teinte de peau | Date d'accès |
|-----|--------|---------|-------|--------|--------------|----------------|--------------|
| HAM10000 | Harvard Dataverse (doi:10.7910/DVN/DBW86T) | CC BY-NC 4.0 | Conditions d'utilisation à accepter avant le téléchargement | 10 015 | Dermoscopie | Non renseigné | `2026-11-30` |
| PAD-UFES-20 | Mendeley Data (doi:10.17632/zr7vgbcyr2.1) | CC BY 4.0 | Téléchargement direct | 2 298 | Photos cliniques au smartphone | renseigné pour 65 % des images | `2026-11-30` |
| DDI | Stanford AIMI (via Redivis) | Accord d'utilisation de recherche Stanford | Inscription individuelle obligatoire, lien non partageable | 656 | Photos cliniques | Fitzpatrick I-II, III-IV, V-VI | `2026-12-16` |
| ISIC 2016 (extrait de l'archive) | isic-archive.com | licence à vérifier image par image | Libre, par API ou instantané AWS (61 Go) | 1 279 (900 + 379) | Dermoscopie | Non renseigné | `2026-12-02` |

*Les sorties des notebooks viennent d'une exécution locale ; elles se reproduisent avec les données téléchargées selon leurs licences.*

## HAM10000

### HAM10000 : constats de l'audit (notebook 01)

**Volume.** 10 015 images issues de 7 470 lésions, aucun `image_id` en double.

**Déséquilibre des classes.** `nv` 66,9 % (6 705), `mel` 11,1 % (1 113), `bkl` 11,0 % (1 099), `bcc` 5,1 % (514), `akiec` 3,3 % (327), `vasc` 1,4 % (142), `df` 1,1 % (115). Prédire toujours `nv` donne déjà 66,9 % d'accuracy : on rapporte donc la sensibilité par classe et l'AUC, pas l'accuracy seule.

**Plusieurs photos par lésion.** 1 956 lésions ont 2 à 6 photos (environ 45 % des images). Le découpage entraînement/validation/test se fait **par `lesion_id`**, jamais par image, pour éviter qu'une même lésion soit des deux côtés.

**Valeurs manquantes.** `age` 57 (0,57 %) ; `sex` `unknown` 57 ; `localization` `unknown` 234 (2,3 %). 67 lignes ont l'âge vide ou le sexe inconnu. Traitement à valider avec P3.

**Mode de confirmation (`dx_type`).** Biopsie 53,3 %, suivi 37,0 %, consensus 9,0 %, confocale 0,7 %. `mel`, `bcc` et `akiec` sont confirmés à 100 % par biopsie. `nv` l'est à 55,2 % par suivi, 37,3 % par biopsie, 7,5 % par consensus ; `df` et `vasc` à environ 52 % par consensus. `dx_type` n'est **pas** une variable du modèle : il n'est connu qu'après le diagnostic et révèle la classe (fuite). Les `nv` biopsiés ont probablement été choisis car suspects : biais de sélection à signaler dans la fiche du modèle.

**Limite : pas de teinte de peau.** HAM10000 n'a pas de colonne de teinte et provient surtout de patients à peau claire. Les performances par teinte (exigence F6) ne peuvent pas être mesurées avec ce seul jeu. PAD-UFES-20 ne contient que 11 images en V-VI (voir plus bas) : l'évaluation par teinte repose donc surtout sur DDI..

## ISIC 2016

### ISIC 2016 : constats de l'audit (notebook 02)

900 images d'entraînement (727 bénignes, 173 malignes ; 19,2 %) et 379 de test (304 bénignes, 75 malignes ; 19,8 %). Étiquette binaire bénin/malin uniquement (le test est codé 0.0/1.0, 1.0 = malin). *Aucun doublon*, *aucune image commune entre entraînement et test*, *aucune valeur manquante*. Aucune métadonnée (âge, sexe, localisation, teinte de peau) ni identifiant de lésion : l'absence de doublons de lésions ne peut pas être vérifiée et la teinte n'est pas mesurable (observation visuelle : teintes majoritairement claires, non quantifiée). Images de dermoscopie, comme HAM10000, donc différentes des photos de smartphone attendues en production. Rôle prévu : évaluation binaire complémentaire (75 cas malins seulement). 

**Licence à vérifier image par image.**

## PAD-UFES-20

### PAD-UFES-20 : constats de l'audit (notebook 03)

`2 298 images`, `1 373 patients`, `1 891 lésions`, `26 colonnes`. Photos de smartphone, Brésil. La teinte de peau (échelle de Fitzpatrick, colonne fitspatrick) n'est renseignée que pour 1 494 images (65 %).

**Répartition** : I-II 1 029, III-IV 454, V-VI 11. Les 804 images sans teinte sont toutes ACK, NEV ou SEK et n'ont aucune donnée clinique du questionnaire ; tous les BCC, SCC et MEL ont une teinte. Seulement 52 mélanomes (38 en I-II, 14 en III-IV, 0 en V-VI).

**Les teintes foncées (11 images) sont trop rares pour évaluer le modèle** : l'évaluation par teinte foncée repose sur DDI. PAD-UFES-20 sert à l'évaluation externe : le modèle ne s'y entraîne pas. Un patient a souvent plusieurs lésions et plusieurs photos : les intervalles de confiance se calculent par `patient_id`, pas par image. Un découpage par patient serait nécessaire seulement si une partie du jeu est réservée au réglage du seuil de rejet (décision à prendre avec P3).

Les 804 images sans teinte ne peuvent pas entrer dans l'évaluation par teinte. Comme elles sont toutes non malignes (ACK précancéreuse, NEV et SEK bénignes), cette évaluation sous-représente les lésions non malignes : à garder en tête pour la spécificité.

**Les classes de diagnostic diffèrent de HAM10000** : voir la section Correspondance des diagnostics ci-dessous (à valider avec P3).

## DDI

### DDI : constats de l'audit (notebook 04)

`656 images`, 78 maladies.

`Teinte de peau (échelle de Fitzpatrick regroupée)` : I-II 208, III-IV 241, V-VI 207.

`Cas malins` : 49, 74 et 48 respectivement (171 au total).

`Jeu réservé à l'évaluation externe` : le modèle n'est jamais entraîné dessus. Beaucoup de diagnostics (verrues, kystes, mycosis fongoïde, etc.) n'existent pas dans HAM10000 : l'évaluation se fait en binaire (malignant) par teinte, avec nombre d'images et intervalle de confiance.

**Les images ne sont ni partagées ni versionnées (data/ ignoré) et restent sur le poste de chaque membre qui a demandé l'accès.**

## Correspondance des diagnostics entre jeux

Les jeux n'utilisent pas les mêmes catégories. Les 7 classes de HAM10000 servent de référence ; les diagnostics sans équivalent clair sont classés `hors_classes`. Ces correspondances sont **provisoires** et doivent être validées par P3 et l'encadrant (voir `docs/classes_lesions.md`).

### PAD-UFES-20 (2 298 images)

| PAD-UFES-20 | Classe HAM10000 | Images |
| --- | --- | --- |
| `BCC` | `bcc` | 845 |
| `ACK` | `akiec` | 730 |
| `NEV` | `nv` | 244 |
| `SEK` | `bkl` | 235 |
| `MEL` | `mel` | 52 |
| `SCC` | `hors_classes` | 192 |

### DDI (656 images)

Mapping défini dans le notebook 04 : `nv` 143, `bkl` 80, `bcc` 49, `akiec` 32, `vasc` 28, `df` 22, `mel` 21, `hors_classes` 281. DDI est utilisé pour l'**évaluation binaire** (`malignant`) par teinte de peau ; seulement 21 mélanomes, soit environ 7 par groupe de teinte.

Répartition des classes par teinte de peau (DDI) :

| Classe | I-II | III-IV | V-VI |
| --- | --- | --- | --- |
| `nv` | 50 | 67 | 26 |
| `bkl` | 30 | 24 | 26 |
| `bcc` | 14 | 35 | 0 |
| `akiec` | 16 | 13 | 3 |
| `df` | 6 | 10 | 6 |
| `vasc` | 5 | 15 | 8 |
| `mel` | 7 | 7 | 7 |
| `hors_classes` | 80 | 70 | 131 |

Conséquence : l'évaluation par teinte se fait en binaire (`malignant`) et sur le taux de « résultat incertain ». Une évaluation par classe n'est pas fiable pour les classes rares, notamment `mel` (7 images par teinte), `bcc` et `akiec` en V-VI.

### Points ouverts

- `SCC` (PAD-UFES-20) regroupe des carcinomes invasifs et des cas de maladie de Bowen ; il est laissé hors des 7 classes. (À valider)
- Maladies DDI à classer avec une personne compétente : `inverted-follicular-keratosis`, `acral-melanotic-macule`, `glomangioma`, `hematoma`, `squamous-cell-carcinoma` et `...-keratoacanthoma`.
- ISIC 2016 est binaire (bénin ou malin) : il n'est pas rattaché aux 7 classes.
- Le carcinome épidermoïde in situ est en akiec dans DDI mais SCC de PAD-UFES-20 est hors classes : à harmoniser avec P3

## Contraintes d'usage
- Usage non commercial uniquement pour HAM10000, DDI et PanDerm.
- DDI : chaque membre s'inscrit lui-même ; les images ne sont ni partagées (pas de Drive commun), ni publiées dans le dépôt.
- Aucun jeu n'est versionné dans le dépôt (`data/` est ignoré).
- ISIC : filtrer par licence image par image ; attention aux doublons avec HAM10000, déjà présent dans l'archive.
- Recouvrement entre ISIC 2016 et HAM10000 : à vérifier (comparaison des identifiants ISIC ou d'empreintes d'images) avant de figer le jeu de test.

## Autorisations (à confirmer par écrit)
- PanDerm (CC-BY-NC-ND 4.0) : usage et ajustement dans le cadre du projet autorisés oralement par Dr Ridene Taha le 3 décembre 2026. **À confirmer par écrit**, en précisant le cas de l'ajustement, car la licence interdit les œuvres dérivées.
- DDI (accord de recherche Stanford) : usage pour l'évaluation, avec redimensionnement en mémoire (sans enregistrer de copie modifiée), autorisé oralement par Dr Ridene Taha le 3 décembre 2026. **À confirmer par écrit.**