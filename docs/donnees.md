# Jeux de données

| Jeu | Source | Licence | Accès | Images | Type d'image | Teinte de peau | Date d'accès |
|-----|--------|---------|-------|--------|--------------|----------------|--------------|
| HAM10000 | Harvard Dataverse (doi:10.7910/DVN/DBW86T) | CC BY-NC 4.0 | Conditions d'utilisation à accepter avant le téléchargement | 10 015 | Dermoscopie | Type de Fitzpatrick renseigné | `2026-11-30` |
| PAD-UFES-20 | Mendeley Data (doi:10.17632/zr7vgbcyr2.1) | CC BY 4.0 | Téléchargement direct | 2 298 | Photos cliniques au smartphone | Type de Fitzpatrick renseigné | `2026-30-11` |
| DDI | Stanford AIMI (via Redivis) | Accord d'utilisation de recherche Stanford | Inscription individuelle obligatoire, lien non partageable | 656 | Photos cliniques | Fitzpatrick I-II, III-IV, V-VI | `à débloquer avant le point de décision de S4` |
| Archive ISIC | isic-archive.com | CC-0, CC-BY ou CC-BY-NC, par image | Libre, par API ou instantané AWS (61 Go) | 1279 | Photos cliniques ou dermoscopie | Type de Fitzpatrick renseigné | `2026-02-12` |

## Contraintes d'usage
- Usage non commercial uniquement pour HAM10000, DDI et PanDerm.
- DDI : chaque membre s'inscrit lui-même ; les images ne sont ni partagées (pas de Drive commun), ni publiées dans le dépôt.
- Aucun jeu n'est versionné dans le dépôt (`data/` est ignoré).
- ISIC : filtrer par licence image par image ; attention aux doublons avec HAM10000, déjà présent dans l'archive.

## Points à confirmer
- [PanDerm : l'ajustement fin est-il compatible avec la clause « sans dérivés » ? Réponse de l'encadrant : ...]
- [DDI : redimensionner les images pour l'évaluation est-il accepté ? Réponse : ...]