# Performance API et GPU après audit

API : mêmes routes, mêmes artefacts, même machine, même clé privée de pseudonymisation et même protocole route-load-1 ; instances dédiées de la base canonique 258f136 et du nouveau code, après la recette des sept lanceurs. Un échauffement par route, 36 requêtes par cellule, trois répétitions, concurrences 1/4/12 : 972 requêtes par campagne. Tableau : médiane des trois p95, pas percentile de toutes les requêtes mélangées. Les mesures historiques 293/354/786 ms utilisaient un mélange de routes différent et ne servent pas à chiffrer un gain.

| Route | Lecteurs | Avant p95 ms | Après p95 ms | Erreurs après |
|---|---:|---:|---:|---:|
| overview | 1 | 204.85 | 70.19 | 0 |
| overview | 4 | 465.01 | 147.54 | 0 |
| overview | 12 | 1339.71 | 438.85 | 0 |
| catalogue?size=30&page=2&search= | 1 | 27.65 | 50.12 | 0 |
| catalogue?size=30&page=2&search= | 4 | 34.15 | 155.34 | 0 |
| catalogue?size=30&page=2&search= | 12 | 285.08 | 461.42 | 0 |
| graph | 1 | 109.43 | 98.84 | 0 |
| graph | 4 | 276.25 | 249.77 | 0 |
| graph | 12 | 894.76 | 728.17 | 0 |

Le profil CPU séparé attribue les coûts à la lecture Parquet, construction des lignes, HMAC, registre SQLite, NetworkX et vérification des empreintes. HTTP inclut sérialisation JSON, compression et ordonnanceur ; ne pas assimiler le profil direct au temps réseau. Cache HMAC borné et protégé, cache de fichier hashé avant/après lecture, instantané de références par requête et réponses de graphe préconstruites réduisent le travail répété sans désactiver les vérifications. Le catalogue régresse par rapport à la base : les vérifications SHA supplémentaires ont un coût réel, amplifié sous concurrence. Aucune accélération uniforme n’est revendiquée. Arrow/Polars présents suffisent à ce volume ; DuckDB n’a pas été ajouté sans preuve de gain. L’objectif p95 <200 ms est atteint ici à un lecteur pour les trois routes ; il n’est pas atteint partout à 4/12 lecteurs.

GPU : Chrome système, Intel Iris Xe via ANGLE/D3D11, graphes générés 1k/5k/10k/25k/50k. 120 intervalles rAF pendant zoom/rotation réelle ; les actual_draws prouvent l’activité. Les temps de sélection sont de bout en bout, pas un timer matériel GPU.

| Nœuds source | Mode | Nœuds affichés | FPS médians | Frame ms | Sélection ms |
|---:|---|---:|---:|---:|---:|
| 1000 | 2d_full | 1000 | 59.88 | 16.7 | 20.02 |
| 1000 | webgl_lod_5000 | 1000 | 59.88 | 16.7 | 42.3 |
| 1000 | webgl_lod_10000 | 1000 | 59.88 | 16.7 | None |
| 5000 | 2d_full | 5000 | 59.88 | 16.7 | 34.27 |
| 5000 | webgl_lod_5000 | 5000 | 59.88 | 16.7 | None |
| 5000 | webgl_lod_10000 | 5000 | 59.88 | 16.7 | 63.49 |
| 10000 | 2d_full | 10000 | 59.88 | 16.7 | 60.08 |
| 10000 | webgl_lod_5000 | 5000 | 59.88 | 16.7 | 34.29 |
| 10000 | webgl_lod_10000 | 10000 | 59.88 | 16.7 | 44.02 |
| 25000 | 2d_full | 25000 | 30.03 | 33.3 | 68.13 |
| 25000 | webgl_lod_5000 | 5000 | 59.88 | 16.7 | None |
| 25000 | webgl_lod_10000 | 10000 | 59.88 | 16.7 | None |
| 50000 | 2d_full | 50000 | 8.58 | 116.6 | 110.37 |
| 50000 | webgl_lod_5000 | 5000 | 59.88 | 16.7 | 79.26 |
| 50000 | webgl_lod_10000 | 10000 | 59.88 | 16.7 | 84.33 |

Les rendus LOD privilégient la fluidité. Le mode complet 2D de 50 000 nœuds reste coûteux ; le défaut est progressif (1 800), avec accès complet volontaire et table de tous les éléments filtrés. Les 12 000 liens/10 000 nœuds maximum de la scène 3D sont annoncés. Le banc initial précède le dernier correctif de centrage 2D ; ce correctif modifie la transformation de vue, pas le budget ni le nombre d’éléments calculés.

WebGL2 et WebGPU ont aussi été comparés isolément sur les mêmes quads instanciés, taille 800×600, avec synchronisation GPU et sans scène Three concurrente : dix mesures, cinq tailles. Les deux approchent le plafond VSync de 60 FPS ; cela ne démontre aucun vainqueur. Les coûts de création/transfert, buffers et frame sont dans advanced-gpu-raw-isolated.json. Ne pas mélanger ces micro-noyaux avec le graphe du produit.

La perte de contexte WebGL, le repli et la recréation ont été exécutés. Le premier essai d’arrière-plan automatisé n’a pas observé hidden et ne vaut pas validation ; le résultat du test natif distinct est conservé. La mémoire JS et les nombres de ressources WebGL sont observés ; octets VRAM et utilisation GPU non accessibles restent null, jamais zéro inventé.
