# Jeux de données

| Jeu | Source | Licence | Accès | Images | Type d'image | Teinte de peau | Date d'accès |
|-----|--------|---------|-------|--------|--------------|----------------|--------------|
| HAM10000 | Harvard Dataverse (doi:10.7910/DVN/DBW86T) | CC BY-NC 4.0 | Conditions d'utilisation à accepter avant le téléchargement | 10 015 | Dermoscopie | Non renseigné | `2026-11-30`|
| PAD-UFES-20 | Mendeley Data (doi:10.17632/zr7vgbcyr2.1) | CC BY 4.0 | Téléchargement direct | 2 298 | Photos cliniques au smartphone | Type de Fitzpatrick renseigné | `2026-11-30`|
| DDI | Stanford AIMI (via Redivis) | Accord d'utilisation de recherche Stanford | Inscription individuelle obligatoire, lien non partageable | 656 | Photos cliniques | Fitzpatrick I-II, III-IV, V-VI | `à débloquer avant le point de décision de S4`|
| Archive ISIC | isic-archive.com | CC-0, CC-BY ou CC-BY-NC, par image | Libre, par API ou instantané AWS (61 Go) | 1279 | Photos cliniques ou dermoscopie | Type de Fitzpatrick renseigné | `2026-02-12`|

*Les sorties des notebooks viennent d'une exécution locale; elles se reproduisent avec les données téléchargées selon leurs licences.*

## HAM10000

### HAM10000, constats de l'audit (notebook 01)

`10 015 images de 7 470 lésions`, sans image_id en double. Les 7 classes sont très **déséquilibrées** : nv 66,9 %, mel 11,1 %, bkl 11,0 %, bcc 5,1 %, akiec 3,3 %, vasc 1,4 %, df 1,1 %. **L'accuracy seule n'est donc pas une métrique suffisante** : on rapporte la sensibilité par classe et l'AUC. 1 956 lésions ont plusieurs photos (environ 45 % des images) : le découpage entraînement/validation/test est fait par lesion_id pour éviter qu'une même lésion soit des deux côtés.

`Valeurs manquantes` : age 57 (0,57 %), sex unknown 57, localization unknown 234 (2,3 %). La décision de traitement (retirer ou imputer) est à valider avec P3. Le jeu ne contient aucune information sur la teinte de peau.

### Mode de confirmation du diagnostic (dx_type)

Biopsie (histo) `5 340 images` (53,3 %), suivi (follow_up) `3 704` (37,0 %), consensus d'experts `902` (9,0 %), microscopie confocale `69` (0,7 %). *mel, bcc et akiec* sont confirmés à 100 % par biopsie. nv l'est à 55,2 % par suivi, 37,3 % par biopsie, 7,5 % par consensus. df et vasc reposent à environ 52 % sur un consensus. 
 
**dx_type n'est pas utilisé comme variable du modèle** : il n'est connu qu'après le diagnostic et révèle directement la classe (fuite). Les nv biopsiés ont probablement été choisis car suspects : biais de sélection à signaler dans la fiche du modèle.

### HAM10000 : constats de l'audit (notebook 01)

**Volume.** 10 015 images issues de 7 470 lésions, aucun `image_id` en double.

**Déséquilibre des classes.** `nv` 66,9 % (6 705), `mel` 11,1 % (1 113), `bkl` 11,0 % (1 099), `bcc` 5,1 % (514), `akiec` 3,3 % (327), `vasc` 1,4 % (142), `df` 1,1 % (115). Prédire toujours `nv` donne déjà 66,9 % d'accuracy : on rapporte donc la sensibilité par classe et l'AUC, pas l'accuracy seule.

**Plusieurs photos par lésion.** 1 956 lésions ont 2 à 6 photos (environ 45 % des images). Le découpage entraînement/validation/test se fait **par `lesion_id`**, jamais par image, pour éviter qu'une même lésion soit des deux côtés.

**Valeurs manquantes.** `age` 57 (0,57 %) ; `sex` `unknown` 57 ; `localization` `unknown` 234 (2,3 %). 67 lignes ont l'âge vide ou le sexe inconnu. Traitement à valider avec P3.

**Mode de confirmation (`dx_type`).** Biopsie 53,3 %, suivi 37,0 %, consensus 9,0 %, confocale 0,7 %. `mel`, `bcc` et `akiec` sont confirmés à 100 % par biopsie. `nv` l'est à 55,2 % par suivi, 37,3 % par biopsie, 7,5 % par consensus ; `df` et `vasc` à environ 52 % par consensus. `dx_type` n'est **pas** une variable du modèle : il n'est connu qu'après le diagnostic et révèle la classe (fuite). Les `nv` biopsiés ont probablement été choisis car suspects : biais de sélection à signaler dans la fiche du modèle.

**Limite : pas de teinte de peau.** HAM10000 n'a pas de colonne de teinte et provient surtout de patients à peau claire. Les performances par teinte (exigence F6) ne peuvent pas être mesurées avec ce seul jeu. Elles reposent sur PAD-UFES-20 et DDI (à compléter après l'audit de leurs métadonnées).

## ISIC 2016

### ISIC 2016 : constats de l'audit (notebook 02)
`900 images d'entraînement` (727 bénignes, 173 malignes ; 19,2 %) et 379 de test (304 bénignes, 75 malignes ; 19,8 %). Étiquette binaire bénin/malin uniquement (le test est codé 0.0/1.0, 1.0 = malin). *Aucun doublon*, *aucune image commune entre entraînement et test*, *aucune valeur manquante*. Aucune métadonnée (âge, sexe, localisation, teinte de peau) ni identifiant de lésion : l'absence de doublons de lésions ne peut pas être vérifiée et la teinte n'est pas mesurable (observation visuelle : teintes majoritairement claires, non quantifiée). Images de dermoscopie, comme HAM10000, donc différentes des photos de smartphone attendues en production. Rôle prévu : évaluation binaire complémentaire (75 cas malins seulement). 

**Licence à vérifier image par image.**


## PAD-UFES-20

### PAD-UFES-20 : constats de l'audit (notebook 03)

`2 298 images`, `1 373 patients`, `1 891 lésions`, `26 colonnes`. Photos de smartphone, Brésil. La teinte de peau (échelle de Fitzpatrick, colonne fitspatrick) n'est renseignée que pour 1 494 images (65 %). 

**Répartition** : I-II 1 029, III-IV 454, V-VI 11. Les 804 images sans teinte sont toutes ACK, NEV ou SEK et n'ont aucune donnée clinique du questionnaire ; tous les BCC, SCC et MEL ont une teinte. Seulement 52 mélanomes (38 en I-II, 14 en III-IV, 0 en V-VI). 

**Les teintes foncées (11 images) sont trop rares pour évaluer le modèle** : l'évaluation par teinte foncée repose sur DDI. Découpage par patient_id. 

**Les classes de diagnostic diffèrent de HAM10000** : table de correspondance à valider avec P3.

## DDI

### DDI : constats de l'audit (notebook 04)

`656 images` de 570 patients, 78 maladies. 

`Teinte de peau (échelle de Fitzpatrick regroupée)` : I-II 208, III-IV 241, V-VI 207. 

`Cas malins` : 49, 74 et 48 respectivement (171 au total). 

`Jeu réservé à l'évaluation externe` : le modèle n'est jamais entraîné dessus. Beaucoup de diagnostics (verrues, kystes, mycosis fongoïde, etc.) n'existent pas dans HAM10000 : l'évaluation se fait en binaire (malignant) par teinte, avec nombre d'images et intervalle de confiance. 

**Les images ne sont ni partagées ni versionnées (data/ ignoré) et restent sur le poste de chaque membre qui a demandé l'accès.**


## Contraintes d'usage
- Usage non commercial uniquement pour HAM10000, DDI et PanDerm.
- DDI : chaque membre s'inscrit lui-même ; les images ne sont ni partagées (pas de Drive commun), ni publiées dans le dépôt.
- Aucun jeu n'est versionné dans le dépôt (`data/` est ignoré).
- ISIC : filtrer par licence image par image ; attention aux doublons avec HAM10000, déjà présent dans l'archive.

## Points confirmés
- PanDerm (licence CC-BY-NC-ND 4.0) : usage et ajustement dans le cadre du projet autorisés par Dr Ridene TAHA, oralement, le 3 décembre 2026.
- DDI (accord de recherche Stanford) : usage pour l'évaluation, avec redimensionnement des images, autorisé par Dr Ridene TAHA, oralement, le 3 décembre 2026. Redimensionnement fait en mémoire, sans enregistrer de copie modifiée.