# Expérience Rust / WebAssembly

Le noyau union-find expérimental se trouve dans `experiments/graph-kernel`. Il n’est ni importé par l’API ni envoyé au navigateur. Le Worker JavaScript reste le parcours actif.

```json
{
  "observations": 1042,
  "edges": 7030,
  "components": 52,
  "python_networkx_p50_ms": 6.539850000990555,
  "wasm_bytes": 24399,
  "wasm_startup_ms": 1.8751999999999995,
  "wasm_memory_bytes": 1179648,
  "results": {
    "javascript": {
      "p50_ms": 0.15380000000000393,
      "p95_ms": 0.6430000000000007
    },
    "wasm_including_per_edge_transfer": {
      "p50_ms": 0.18189999999999884,
      "p95_ms": 0.5719000000000136
    }
  },
  "note": "Python NetworkX and JS union-find implement connectivity; JS vs WASM includes each edge crossing the boundary. Runtime differences and implementation differences are explicit.",
  "production_wasm_retained": false,
  "decision": "Use the JS Worker for layout; connectivity is not the measured interactive bottleneck. A microbenchmark win alone does not justify a second active kernel."
}
```

Les 7 030 liens sont convertis en indices entiers sans identifiants originaux. Les trois implémentations trouvent les mêmes 52 composantes sur 1 042 nœuds. Python NetworkX emploie une autre implémentation et un autre runtime : ce n’est pas un classement universel des langages. Le résultat WASM inclut l’appel JS→WASM pour chaque arête. Le module mesure 24 399 octets ; la mémoire indiquée est sa mémoire linéaire, pas la mémoire totale du navigateur.

Exécutés : `cargo test` (2 tests), `cargo fmt --check`, `cargo clippy -- -D warnings`, compilation release `wasm32-unknown-unknown`, instanciation V8 et comparaison différentielle sur 100 passages. Entrées hors bornes rejetées. Aucune dépendance tierce dans ce crate. La médiane JS est meilleure : la maintenance d’un second noyau actif n’est pas justifiée.

Reproduction depuis la racine du code avec données configurées :

```powershell
.venv\Scripts\python.exe scripts/prepare-wasm-benchmark.py
cargo test --manifest-path experiments/graph-kernel/Cargo.toml
cargo fmt --manifest-path experiments/graph-kernel/Cargo.toml --check
cargo clippy --manifest-path experiments/graph-kernel/Cargo.toml -- -D warnings
rustup target add wasm32-unknown-unknown
cargo build --manifest-path experiments/graph-kernel/Cargo.toml --target wasm32-unknown-unknown --release
node scripts/benchmark-wasm.mjs
```

Non exécutés : Criterion, proptest, fuzzing, cargo-audit et tests wasm-bindgen dans les quatre navigateurs. Aucun module Rust actif n’est livré comme validé pour le navigateur ; l’expérience V8 ne vaut pas une certification multi-moteur. Les sources sont conservées pour expliquer la décision, les binaires target sont exclus.

Pour reproduire depuis une livraison utilisant local_paths.json, définir d’abord la racine :

```powershell
$env:DERMASCAN_DATA_HOME = (Get-Content local_paths.json -Raw | ConvertFrom-Json).data_home
```
