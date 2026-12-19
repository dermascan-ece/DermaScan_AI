# Guide P2-B : contre-revue, statistiques et contrat P3

1. Choisir son profil P2-B dans la revue locale. Examiner indépendamment les paires prioritaires et l'échantillon; l'interface conserve l'historique et les corrections. Ne pas recopier une décision sans examiner le cas.
2. Filtrer les désaccords. Documenter une correction motivée ou conserver le conflit; le gel refuse les désaccords non résolus. Incertain/quarantaine ne deviennent jamais des négatifs d'indépendance pour calibrer le triage.
3. Vérifier l'échantillon probabiliste, les deux votes et leurs dates/protocoles avant tout ajustement de critères. Sans référence suffisante, conserver les seuils non calibrés et indiquer que la qualité réelle est inconnue. Zéro validation humaine n'est produite par l'assistant.
4. Comparer A/C sur effectifs, groupes, catégories rares et sélection. B reste absent sans décisions réelles concordantes. Les 19 exclusions de C ne démontrent pas un meilleur test; A conserve davantage la population auditée. Ne regarder aucun score modèle pour choisir un split.
5. Avec P3, définir le mapping clinique, l'endpoint, version des données, réserves tuning/calibration et limites du préentraînement. Vérifier que le test remis à P3 n'a pas ses labels, et qu'aucun CSV original complet n'est transféré accidentellement.
6. Après gel réel, contrôler les sidecars P3, SHA des poids/prétraitement et IDs; exécuter `evaluate-p3.ps1`, puis faire relire les chiffres par un second membre. Pour les cohortes externes sans IDs, les résultats sont descriptifs au niveau image, sans IC groupés ni identité patient inventée.

Les attestations de gel sont remplies personnellement, jamais par un script mettant tous les critères à vrai. Le code et les tests sont prêts; l'approbation scientifique et la revue effective appartiennent à l'équipe.
