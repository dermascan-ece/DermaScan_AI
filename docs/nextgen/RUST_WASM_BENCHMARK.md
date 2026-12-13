# Rust/WASM : expérimentation bornée, non active

Union-find équivalent sur les mêmes arêtes synthétiques : JavaScript, WASM par arête et transfert WASM par bloc. Cinq échauffements puis 31 répétitions par méthode/taille ; allocations et copie du bloc incluses. Tous les nombres de composantes sont comparés. Initialisation JavaScript par boucle, sans Array.from plus coûteux : la comparaison finale conserve cette équité. Trois tests Rust couvrent limites, dimensions et endpoints ; aucune lecture unsafe de pointeur externe.

| Nœuds | Méthode | Médiane ms | p95 ms | Entrée octets | Mémoire WASM octets |
|---:|---|---:|---:|---:|---:|
| 1000 | javascript | 0.0107 | 0.0443 | 7960 | 1114112 |
| 1000 | wasm_per_edge | 0.0376 | 0.2161 | 7960 | 1179648 |
| 1000 | wasm_bulk | 0.0099 | 0.0147 | 7960 | 1179648 |
| 5000 | javascript | 0.0916 | 0.1442 | 39800 | 1179648 |
| 5000 | wasm_per_edge | 0.0715 | 0.3594 | 39800 | 1179648 |
| 5000 | wasm_bulk | 0.0431 | 0.0553 | 39800 | 1245184 |
| 10000 | javascript | 0.0797 | 0.1232 | 79600 | 1245184 |
| 10000 | wasm_per_edge | 0.1467 | 0.1891 | 79600 | 1310720 |
| 10000 | wasm_bulk | 0.0336 | 0.0449 | 79600 | 1441792 |
| 25000 | javascript | 0.21 | 0.3911 | 199000 | 1441792 |
| 25000 | wasm_per_edge | 0.4034 | 0.4482 | 199000 | 1441792 |
| 25000 | wasm_bulk | 0.0905 | 0.1272 | 199000 | 1966080 |
| 50000 | javascript | 0.4613 | 0.5661 | 398000 | 1966080 |
| 50000 | wasm_per_edge | 0.8351 | 2.0029 | 398000 | 2228224 |
| 50000 | wasm_bulk | 0.314 | 0.6317 | 398000 | 2228224 |

Module : 25646 octets. La mémoire linéaire est mesurée ; ces valeurs ne sont pas la mémoire totale du navigateur. Le benchmark Node n’inclut pas le démarrage du Worker ou du GPU. Le transfert par bloc réduit le coût d’appels, mais le calcul de connexité n’est pas le goulot d’étranglement du parcours actuel : ce micro-gain ne justifie pas une dépendance runtime supplémentaire. Le Worker JavaScript du produit reste actif, aucun module WASM chargé par l’interface.
