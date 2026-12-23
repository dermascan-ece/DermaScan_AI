# Les classes de lésions de DermaScan AI

Version 0.1, 23 décembre 2026. **À relire avec P3 et à faire valider par l'encadrant ou une personne compétente en dermatologie avant toute citation dans le rapport.**

Ce document sert de référence commune au groupe. Il explique les classes de lésions utilisées dans les données, avec des mots simples. Il n'a **aucune valeur médicale** : DermaScan AI est un prototype pédagogique et ne pose aucun diagnostic.

## 1. Les 7 classes de HAM10000

Les chiffres viennent de notre audit (notebook 01). HAM10000 compte 10 015 images dermoscopiques de 7 470 lésions.

| Code | Nom | En clair | Gravité | Images | Part |
| --- | --- | --- | --- | --- | --- |
| `nv` | Nævus mélanocytaire | Grain de beauté ordinaire | Bénin | 6 705 | 66,9 % |
| `mel` | Mélanome | Cancer de la peau le plus dangereux : développé à partir des cellules pigmentaires, il peut se propager s'il est détecté tard | Malin | 1 113 | 11,1 % |
| `bkl` | Lésions de type kératose bénigne | Taches ou « verrues » brunes bénignes, fréquentes avec l'âge (kératose séborrhéique, lentigo solaire) | Bénin | 1 099 | 11,0 % |
| `bcc` | Carcinome basocellulaire | Cancer de la peau le plus fréquent ; il grandit lentement et se propage rarement | Malin, peu agressif | 514 | 5,1 % |
| `akiec` | Kératoses actiniques et carcinome intra-épithélial (maladie de Bowen) | Lésions dues au soleil : les kératoses actiniques sont précancéreuses, la maladie de Bowen est un cancer très superficiel | Précancéreux ou débutant | 327 | 3,3 % |
| `vasc` | Lésions vasculaires | Lésions de petits vaisseaux sanguins (angiomes, granulome pyogénique) | Bénin | 142 | 1,4 % |
| `df` | Dermatofibrome | Petit nodule ferme et bénin, souvent sur les jambes | Bénin | 115 | 1,1 % |

### Pourquoi le mélanome est prioritaire

Un mélanome détecté tôt se soigne bien, détecté tard il peut se propager. Rater un mélanome (faux négatif) est donc l'erreur la plus grave du projet. C'est pour cela que la **sensibilité** (voir le glossaire) est la métrique principale, en particulier pour `mel`.

### Confusions fréquentes (à vérifier avec nos résultats)

Un nævus (`nv`) et un mélanome (`mel`) peuvent se ressembler, de même que certaines kératoses bénignes (`bkl`) et un mélanome. Ce sont des paires à surveiller dans la matrice de confusion du modèle.

### Comment le diagnostic a été confirmé (`dx_type`)

| Classe | Biopsie (`histo`) | Suivi (`follow_up`) | Consensus | Confocale |
| --- | --- | --- | --- | --- |
| `mel`, `bcc`, `akiec` | 100 % | 0 % | 0 % | 0 % |
| `nv` | 37,3 % | 55,2 % | 7,5 % | 0 % |
| `bkl` | 69,7 % | 0 % | 24,0 % | 6,3 % |
| `df` | 47,8 % | 0 % | 52,2 % | 0 % |
| `vasc` | 47,2 % | 0 % | 52,8 % | 0 % |

Les étiquettes biopsiées sont les plus sûres. `dx_type` n'est jamais une variable du modèle (fuite : il n'est connu qu'après le diagnostic).

## 2. Les autres jeux et leurs classes

| Jeu | Type d'images | Étiquettes | Remarque |
| --- | --- | --- | --- |
| HAM10000 | Dermoscopie | 7 classes ci-dessus | Pas de teinte de peau |
| PAD-UFES-20 | Photos de smartphone | `NEV`, `MEL`, `BCC`, `SEK`, `ACK`, `SCC` | Teinte (Fitzpatrick) pour 65 % des images ; 11 images en V-VI |
| DDI | Photos cliniques | 78 maladies, plus `malignant` (oui/non) | Évaluation externe uniquement ; 21 mélanomes seulement |
| ISIC 2016 | Dermoscopie | Bénin ou malin (binaire) | Sans métadonnées |

### Correspondance proposée (à valider avec P3)

| HAM10000 | PAD-UFES-20 | DDI (exemples) |
| --- | --- | --- |
| `nv` | `NEV` | `melanocytic-nevi`, `dysplastic-nevus`, `blue-nevus` |
| `mel` | `MEL` | `melanoma`, `melanoma-in-situ`, `melanoma-acral-lentiginous` |
| `bcc` | `BCC` | `basal-cell-carcinoma` et ses variantes |
| `bkl` | `SEK` | `seborrheic-keratosis`, `solar-lentigo`, `benign-keratosis` |
| `akiec` | `ACK` (`SCC` à décider) | `actinic-keratosis`, `squamous-cell-carcinoma-in-situ` |
| `df` | aucune | `dermatofibroma` |
| `vasc` | aucune | `angioma`, `pyogenic-granuloma`, `arteriovenous-hemangioma` |

Sur DDI, 375 images sur 656 ont un équivalent dans les 7 classes ; 281 sont « hors classes » (carcinome épidermoïde invasif, mycosis fongoïde, verrues, kystes...). Elles servent à l'évaluation binaire (`malignant`) et au taux de « résultat incertain ».

**Cas à trancher :** `SCC` (PAD-UFES-20) et `squamous-cell-carcinoma` (DDI) n'ont pas de classe équivalente exacte ; `inverted-follicular-keratosis`, `acral-melanotic-macule`, `glomangioma`, `hematoma` sont à classer avec une personne compétente.

## 3. Niveaux de risque de l'application

L'application (exigence F2) affiche un niveau « faible », « modéré » ou « à consulter ». Le lien entre les classes ci-dessus et ces niveaux **reste à définir par le groupe** et à faire valider par un professionnel. Il n'est pas fixé dans ce document.

## 4. Glossaire

- **Bénin / malin / précancéreux** : une lésion bénigne n'est pas un cancer ; une lésion maligne en est un ; une lésion précancéreuse peut évoluer vers un cancer.
- **Biopsie / histopathologie** : prélèvement d'un morceau de lésion analysé au microscope. C'est la confirmation la plus fiable.
- **Dermoscopie** : photo prise avec un dermatoscope (loupe éclairée), qui montre des détails invisibles à l'œil nu. Notre site, lui, reçoit des photos de smartphone.
- **Sensibilité** : parmi les vrais cas malins, la part que le modèle détecte. C'est la métrique principale.
- **Spécificité** : parmi les cas bénins, la part que le modèle reconnaît comme bénins.
- **AUC** : mesure globale de la capacité du modèle à séparer deux groupes (1 = parfait, 0,5 = hasard).
- **Faux négatif** : une lésion maligne que le modèle classe comme bénigne. C'est l'erreur à éviter.
- **Échelle de Fitzpatrick** : classification des types de peau de I (très claire) à VI (très foncée). Nous regroupons en I-II, III-IV et V-VI.
- **Taux de rejet** : part des images pour lesquelles le modèle répond « résultat incertain ».
