# Intégration par le propriétaire du dépôt

Aucune écriture distante n'est effectuée. Garder la branche locale et son historique. Le patch depuis 0.4 cible exactement 391dd72; le cumulatif cible 934dd47. Choisir un seul patch sur une nouvelle branche propre à la base correspondante. Le ZIP contient déjà la version finale; ne pas lui réappliquer le patch.

```powershell
git switch -c integration/p2-0.5 BASE_COMMIT
git apply --check CHEMIN_DU_PATCH
git apply CHEMIN_DU_PATCH
```

Avant publication : vérifier le manifeste SHA, l'égalité des fichiers au commit livré, tests/Ruff/MyPy et absence de données médicales, labels test, poids, vignettes ou secrets dans git ls-files. Examiner licences et statuts non gelés; relire AUDIT_CORRECTIONS.md et la matrice. Seul le propriétaire disposant des droits et d'une autorisation explicite peut ensuite publier la branche et ouvrir une PR; aucune fusion directe main. Les données privées restent hors dépôt et ZIP du code.
