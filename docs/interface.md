# Interface du modèle et de l'API DermaScan

> **Statut : proposition à valider.** Ce document répond à l'issue [#4](https://github.com/dermascan-ece/DermaScan_AI/issues/4). Il doit être validé par P3 (Nabil Mouchili, Childeric Kemayou), P4 (Nabil Mouchili, Childeric Kemayou) et P5 (Ashley Sybel, Benji Nikiema) avant d'être considéré comme figé.

Les points marqués **À trancher** n'ont pas encore de valeur retenue.

> **Origine du brouillon.** Ce document a été rédigé avec l'aide d'un assistant de code (Claude). Les valeurs proposées doivent être relues et validées par l'équipe avant usage.
>
> **Lien avec la PR [#9](https://github.com/dermascan-ece/DermaScan_AI/pull/9)** (P2). Le contrat d'API doit être décidé avec P3 et P4, pas par P2 seule. La PR #9 doit s'aligner sur ce document, ou le document doit être amendé d'un commun accord avant fusion.

## 1. Fonction `predict` (P3 → P4)

P4 transmet à `predict` une image déjà décodée et validée (RGB). `predict` renvoie un objet `Prediction`.

| Champ | Type | Description |
|-------|------|-------------|
| `categorie` | str | Une des 7 classes HAM10000 : `akiec`, `bcc`, `bkl`, `df`, `mel`, `nv`, `vasc` |
| `score` | float, dans [0, 1] | Probabilité attribuée à `categorie` |
| `incertitude` | float, dans [0, 1] | Proposition : `1 - score`. **À trancher** : entropie normalisée ou autre mesure |
| `recommandation` | str | `consulter` ou `ne_pas_consulter`. **À trancher** : règle et seuil (par exemple : classes `mel`, `bcc`, `akiec`, ou incertitude au-dessus d'un seuil) |
| `statut` | str | `ok` ou `qualite_insuffisante` (image rejetée avant classification) |

Quand `statut` vaut `qualite_insuffisante`, les champs `categorie`, `score` et `incertitude` valent `null`.

## 2. Routes de l'API (P4 → P5)

### `POST /analyze`

- **Requête** : `multipart/form-data`, champ `file` (image JPEG ou PNG).
- **Limites** : **À trancher** (proposition : 10 Mo maximum, formats JPEG et PNG).
- **Réponse 200** :

```json
{
  "categorie": "mel",
  "score": 0.87,
  "incertitude": 0.13,
  "recommandation": "consulter",
  "avertissement": "DermaScan est un projet pédagogique. Ce n'est pas un dispositif médical : en cas de doute, consultez un dermatologue."
}
```

- **Erreurs** : toutes les erreurs ont le corps `{"erreur": "<code>", "message": "<texte>"}`.

| Code HTTP | `erreur` | Cas |
|-----------|----------|-----|
| 400 | `image_invalide` | Fichier absent, illisible ou format non pris en charge |
| 413 | `image_trop_volumineuse` | Fichier au-delà de la limite |
| 422 | `qualite_insuffisante` | Image rejetée par `predict` |
| 503 | `modele_indisponible` | Poids du modèle non chargés |

### `GET /health`

Déjà implémentée dans la PR [#12](https://github.com/dermascan-ece/DermaScan_AI/pull/12) : `{"status": "ok"}`.

### `GET /model-info`

Fiche du modèle. Proposition de champs, à valider par P3 :

```json
{
  "nom": "M0",
  "version": "0.1",
  "classes": ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"],
  "jeu_test": "HAM10000 (découpage figé par lesion_id, PR #15)"
}
```

- `classes` doit contenir exactement les 7 classes, **dans cet ordre** : l'ordre définit les colonnes des probabilités.

### `GET /metrics`

Métriques d'évaluation issues du notebook 06. Proposition de champs, à valider par P3 :

```json
{
  "jeu_test": "HAM10000 (test)",
  "n_test": 1497,
  "sensibilite_par_classe": {"akiec": 0.80, "bcc": 0.65, "mel": 0.74, "nv": 0.76, "...": "..."},
  "auc_par_classe": {"akiec": 0.999, "bcc": 0.983, "mel": 0.989, "nv": 0.994, "...": "..."}
}
```

- Toutes les valeurs sont comprises entre 0 et 1.
- Les chiffres ci-dessus sont ceux du jeu de test **simulé** du notebook 06 : ils n'ont aucune valeur scientifique.

**Réponses communes** : tant que la fiche ou les métriques ne sont pas chargées, ces deux routes renvoient `503` avec `{"erreur": "modele_indisponible", "message": "..."}`.

## 3. Points à trancher

1. **Règle de recommandation et seuil** (P3).
2. **Définition de l'incertitude** (P3).
3. **Limite de taille et formats acceptés** (P4 et P5).
4. **Langue des clés JSON** : le présent document utilise le français pour les champs du domaine, et `status` dans `GET /health` comme déjà codé dans la PR #12. L'équipe doit choisir une convention unique.

## 4. Validation

| Personne | Rôle | Validé |
|----------|------|--------|
| Nabil Mouchili | P3, P4 | ☐ |
| Childeric Kemayou | P3, P4 | ☐ |
| Ashley Sybel | P5 | ☐ |
| Benji Nikiema | P2, P5 | ☐ |
| Marie-Christy Monteiro | P1 | ☐ |
