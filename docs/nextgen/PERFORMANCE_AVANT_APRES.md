# Mesures locales et budgets

Même ordinateur Windows et localhost, HTTPX asynchrone, lectures uniquement. Les mesures se font dans un environnement partagé avec les autres vérifications ; elles ne sont pas un SLA. Pas de comparaison de latence Streamlit/React prétendument équivalente : les parcours sont différents.

## Première version de l’API NextGen

| Concurrence | Requêtes | p50 ms | p95 ms | p99 ms | req/s | Erreurs |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 71.4 | 181.6 | 188.9 | 10.75 | 0 |
| 4 | 40 | 254.5 | 685.9 | 747.0 | 12.64 | 0 |
| 12 | 120 | 799.9 | 1648.2 | 1971.4 | 13.25 | 0 |

## Version optimisée

| Concurrence | Requêtes | p50 ms | p95 ms | p99 ms | req/s | Erreurs |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 20 | 86.2 | 293.4 | 839.7 | 7.29 | 0 |
| 4 | 80 | 182.2 | 354.5 | 399.8 | 17.90 | 0 |
| 12 | 240 | 422.5 | 786.0 | 959.8 | 25.75 | 0 |

Charge mixte overview/catalogue/graphe. Attention : le graphe a été étendu de 1 042 à 11 294 nœuds entre les versions ; les nombres de requêtes diffèrent également. Ces tables ne permettent donc pas d’attribuer causalement un gain à une optimisation isolée. Elles démontrent l’exécution réelle et le taux d’erreur observé. La sérialisation directe du DTO, la cache bornée, GZip et le chargement différé sont les changements actifs. Le benchmark Rust indépendant est détaillé séparément.

Lighthouse mobile simulé : première mesure Performance 63 / Accessibility 94 ; mesure intermédiaire 77 / 94 ; dernière mesure disponible : {'performance': 91, 'accessibility': 100}. Même URL locale fonctionnelle, Chrome headless, throttling Lighthouse par défaut. Les rapports complets contiennent les paramètres exacts. L’objectif >=90 est une cible, pas une valeur présumée. Les traces concurrentes, le cache et le CPU peuvent modifier les scores.

Budgets : pages API <=100 lignes ; revue <=50 ; cache Python <=20 entrées ; scène 3D DPR<=1,5 ; liens dessinés en 3D <=12 000 ; alternative 2D <=1 800 nœuds / 3 000 liens ; aucun fichier photo préchargé en masse. Les graphes consultés peuvent contenir davantage de données que la portion dessinée. Budgets d’exploitation visés : zéro erreur lors de la charge locale ; p95 <2 s pour 12 lecteurs de métadonnées lorsque la machine n’est pas saturée ; vérifier le rapport plutôt que promettre cette valeur.

Une observation CPU/mémoire de dix minutes, lorsqu’achevée, est jointe sous `nextgen-stability.json`. Le GPU n’est pas mesuré. Ce test n’établit pas l’absence de fuite mémoire ou la stabilité pendant plusieurs heures. Les bundles statiques et leurs tailles sont listés dans le manifeste de build ; le rendu GPU repose sur un test de disponibilité, pas sur une mesure FPS universelle.

## Dernière optimisation et observation mémoire

L’accueil n’attend plus l’API pour afficher son contenu statique. La dernière mesure mobile simulée, après pré-rendu et sans autre suite lourde simultanée, atteint **91 en Performance et 100 en Accessibility**. Le rapport Lighthouse précise le matériel et le throttling. Les premières mesures comportaient des activités concurrentes ; elles ne permettent pas d’isoler quantitativement chaque optimisation. Ce score ne vaut que pour l’accueil mesuré.

Profil serveur : 600.9 secondes, 570 lectures du catalogue par le sampler, 0 erreur. CPU cumulé : 31.05 s, soit 5.17 % d’un cœur en moyenne. Mémoire privée de 832.4 à 913.0 Mo ; variation sur la seconde moitié : 68.0 Kio. Le serveur recevait aussi les essais navigateur et de charge. La montée initiale est suivie d’un plateau observé ; cela ne prouve pas l’absence de fuite à long terme. GPU non mesuré.
