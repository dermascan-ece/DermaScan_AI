# Intégration par le propriétaire du dépôt

Le partage sur `benji/p2-data-evaluation` est désormais explicitement autorisé par le propriétaire dans le chat; aucune PR ni fusion dans `main` n’est demandée. Lire [le retour sur les branches et la récupération du code](../../RETOUR_GITHUB.md). Les mentions « aucune écriture distante » des rapports antérieurs décrivent leur état historique. Le patch 0.6 depuis 0.5 cible exactement eb0cfbf; le cumulatif cible 934dd47. Choisir un seul patch sur une nouvelle branche propre à la base correspondante. Le ZIP contient déjà la version finale; ne pas lui réappliquer le patch. Le manifeste livré prouve les deux applications et l’égalité octet par octet au commit final.

```powershell
git switch -c integration/p2-0.6 BASE_COMMIT
git apply --check CHEMIN_DU_PATCH
git apply CHEMIN_DU_PATCH
```

Avant publication : vérifier le manifeste SHA, l'égalité des fichiers au commit livré, tests/Ruff/MyPy et absence de données médicales, labels test, poids, vignettes ou secrets dans git ls-files. Examiner licences et statuts non gelés; relire AUDIT_CORRECTIONS.md et la matrice. Seul le propriétaire disposant des droits et d'une autorisation explicite peut ensuite publier la branche et ouvrir une PR; aucune fusion directe main. Les données privées restent hors dépôt et ZIP du code.
