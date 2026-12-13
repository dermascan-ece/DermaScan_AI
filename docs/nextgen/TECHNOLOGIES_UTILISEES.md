# Technologies retenues et décisions

Plateforme de recherche 0.7.0 ; moteur scientifique conservé en 0.6.0. Environnement mesuré : Windows, Python 3.12.14, Node 24.11.0, npm 11.6.1, Rust 1.99.1. `uv.lock`, `package-lock.json` et `Cargo.lock` fixent les résolutions. Les plages de développement sont verrouillées par `npm ci` ; le parcours principal n’utilise pas de préversion.

| Dépendance principale | Version déclarée |
|---|---|
| `@react-three/drei` | `10.7.9` |
| `@react-three/fiber` | `9.8.2` |
| `@tanstack/react-query` | `5.108.7` |
| `@tanstack/react-virtual` | `3.14.34` |
| `@xyflow/react` | `13.1.0` |
| `echarts` | `6.1.0` |
| `lucide-react` | `1.90.0` |
| `motion` | `15.0.2` |
| `next` | `16.5.1` |
| `react` | `19.3.1` |
| `react-dom` | `19.3.1` |
| `three` | `0.187.0` |

FastAPI 0.163.2 et Uvicorn 0.56.0 réutilisent l’environnement Python. Les versions scientifiques verrouillées n’ont pas été renouvelées pour la refonte. Les licences et engines des packages sont exportés depuis les manifests installés ; l’audit de dépendances porte sur les versions résolues, pas seulement les plages ci-dessus.

Sources officielles consultées : [installation Next.js](https://nextjs.org/docs/app/getting-started/installation), [versions React](https://react.dev/versions), [compatibilité R3F](https://r3f.docs.pmnd.rs/getting-started/introduction), [migration R3F 9](https://r3f.docs.pmnd.rs/tutorials/v9-migration-guide) et registre npm officiel pour les versions, peer dependencies, engines et licences. React 19 utilise R3F 9 ; Next exige Node >=20.9. Les manifests livrés sont la preuve exacte des versions reproduites.

Composants accessibles équivalents à shadcn : HTML natif nommé, focus visible, dialogue clavier et contrôles standard. TanStack Table n’ajouterait pas de valeur à la table paginée actuelle ; Virtual gère les lignes visibles. Zustand est écarté car l’état local et Query suffisent. GSAP doublerait Motion. UMAP n’est pas ajouté sans besoin analytique validé ; la PCA qualité est explicite et limitée. Rust/WASM a été comparé avec transfert par bloc ; le calcul étudié ne justifie pas son activation dans le runtime. Voir RUST_WASM_BENCHMARK.md. WebGPU ne remplace pas WebGL sans preuve de gain. Tauri n’est pas retenu : les lanceurs natifs répondent au besoin sans second packaging ni permissions desktop supplémentaires. DVC reste suspendu. Aucune télémétrie médicale, police distante ou CDN d’images.

## Installation reproduite

Les dépendances de développement sont elles aussi épinglées exactement. Le verrou a été résolu sans node_modules afin d’inclure les dépendances optionnelles des plateformes, puis vérifié par npm ci. Node 24.11.0 est la version effectivement testée ; utiliser une LTS maintenue et ses correctifs récents sur une autre machine. Le moteur Node n’est pas requis pour servir le build statique.

## Outils de validation ajoutés

Hypothesis 6.173.2 et psutil 7.2.2 sont verrouillés pour les propriétés et le suivi de processus. Les outils Semgrep, Gitleaks, ZAP, cargo-audit et Stryker sont isolés hors environnement produit ; Stryker utilise TypeScript 6.0.3 pour son parseur, tandis que le produit conserve TypeScript 7 verrouillé. Storybook n’est pas ajouté : les états critiques sont montés en RTL et les huit pages vérifiées en navigateurs réels. Aucun nouveau moteur de graphe ou serveur de tâches fictif.
