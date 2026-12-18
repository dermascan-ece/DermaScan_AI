# Matrice de conformité NextGen 3.1

| Exigence | État | Preuve / limite |
|---|---|---|
| Reprise de la branche et du commit V3 | Réalisée et vérifiée | `git log`, branche `feat/benji-dermascan-nextgen-v3`, base `22bd872` |
| Audit des rapports et de l'historique | Réalisée et vérifiée | `NEXTGEN_V3_PROGRESS.md`, `NEXTGEN_V3_REPORT.md`, commits depuis `bbd1369` relus |
| Origine de l'écart 195/189 | Réalisée et vérifiée | Les fichiers historiques cités n'existent dans aucun commit accessible ; six tests de régression ajoutés |
| Conservation des protections réel/synthétique | Réalisée et vérifiée | `ReferenceGate`, `scientificDisplay`, tests d'interactions conservés |
| Conservation de SkinScene et de l'Atlas | Réalisée et vérifiée | `SkinScene.tsx` et `Home.tsx` conservés, enrichis sans supprimer l'Atlas |
| Conception spécifique des huit espaces | Partiellement réalisée | Introductions et compositions ciblées ajoutées ; recette visuelle humaine encore nécessaire |
| Pipeline interactif avec statuts réels | Réalisée et vérifiée | Sélection, détail de preuve, dépendance et condition de blocage dans `Pipeline.tsx` |
| Profilage desktop/mobile, heap et réseau | Bloquée | Processus navigateur local non persistant dans l'environnement ; aucun chiffre inventé |
| Rust/WASM/WebGPU/SIMD | Écartée avec justification technique | Aucun goulot reproductible ne justifie une nouvelle pile ; WebGL/2D et virtualisation existants conservés |
| Playwright, Chrome, Chromium, Firefox, WebKit | Bloquée | Requiert serveur joignable ; scripts et fixtures restent disponibles |
| Lighthouse/Axe/mutation testing | Partiellement réalisée | Axe et tests historiques présents ; nouvelles mesures 3.1 non exécutables sans navigateur persistant |
| Intégrité des 13 592 photographies | Réalisée historiquement, non recalculée | Preuves V3 conservées ; aucune nouvelle affirmation sans données montées |
| Livraison code/patch/bundle/empreintes | À régénérer après validation | Ne pas publier ni écraser les preuves précédentes avant recette humaine |
| Publication GitHub | Écartée avec justification | Interdite par la consigne 3.1 jusqu'à validation visuelle humaine |

Cette matrice distingue les affirmations vérifiées dans cette session des tâches qui nécessitent un environnement navigateur Windows réellement persistant.
