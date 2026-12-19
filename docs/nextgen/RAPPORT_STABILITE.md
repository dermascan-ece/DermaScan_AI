# Observation de stabilité prolongée

Chrome système dédié : 1205.22 secondes, 125 cycles, 1000 passages de page, 125 téléchargements synthétiques, 0 erreur JavaScript. Le processus Python distinct a été observé 1200.53 secondes : 708 requêtes de métadonnées train, 0 réponse différente de 200. Aucun vote médical.

Les scénarios répètent huit routes, thème, filtre, export, ouvertures/fermetures 3D, zoom, paires sans vote, masques et interruptions de requêtes suivies d’une reprise. CDP observe heap JS, DOM, documents et listeners, avec garbage collection naturelle. Python est suivi par PID et ligne de commande vérifiés : working set, mémoire privée et CPU.

| Mesure | Médiane premier décile (MiB) | Médiane dernier décile (MiB) |
|---|---:|---:|
| Heap JavaScript | 65.64 | 163.45 |
| Mémoire privée Python | 1000.74 | 1005.69 |
| Working set Python | 348.05 | 352.98 |

Les médianes de heap JS par tranches successives de cinq minutes sont [124.28, 153.7, 157.04, 162.4] MiB ; 50 baisses naturelles supérieures à 30 MiB sont observées. Les documents vont de 1 à 67. La hausse initiale et la dérive résiduelle après échauffement restent visibles dans captures/advanced-memory.png du ZIP de preuves. Cette courbe ne permet pas de trancher seule entre caches, documents conservés et rétention ; une observation plus longue et des snapshots ciblés restent à faire.

Les échantillons bruts sont conservés. Aucun GC forcé pour embellir la courbe. Les octets GPU ne sont pas accessibles. L’installation de dépendances Bureau, Semgrep et les tests ont recouvert cette observation de stress ; les campagnes de latence contrôlées sont distinctes. Le retour d’onglet reste non validé faute d’état hidden observé, malgré le raccourci natif ; la perte/recréation de contexte WebGL a été mesurée séparément. Ne pas déclarer une absence universelle de fuite mémoire à partir de ces vingt minutes.
