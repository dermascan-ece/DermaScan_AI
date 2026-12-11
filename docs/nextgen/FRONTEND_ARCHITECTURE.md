# Architecture P2 NextGen

```mermaid
flowchart LR
  U[Chrome / Firefox / WebKit] --> N[Next.js export statique + React strict]
  N --> Q[TanStack Query : cache, pagination, annulation fetch]
  Q --> A[FastAPI localhost : DTO et liste blanche]
  A --> P[Python P2 existant : métriques, graphes, morphologie, consensus]
  A --> D[Parquet et rapports locaux autorisés]
  A --> S[SQLite : snapshot et révision]
  N --> W[Worker JavaScript : disposition illustrative]
  W --> T[Three.js / R3F WebGL : instances + buffers]
  N --> E[ECharts : résultats calculés par Python]
  N --> F[React Flow : artefacts du pipeline]
  R[Rust / WASM expérimental] -. benchmark seulement, non chargé .-> W
  C[Streamlit de secours] --> P
```

Next.js est construit une fois, puis les fichiers `out/` sont servis par l’API ; aucun serveur Node n’est nécessaire à l’utilisation. Les sept espaces secondaires sont chargés à la demande. Three.js est importé seulement à l’ouverture volontaire d’une scène 3D, y compris sur l’accueil. Les composants partagés donnent des états d’erreur et de données absentes.

L’API est séparée de l’API clinique P4 et n’expose aucun endpoint de gel ou d’entraînement. OpenAPI : `/api/openapi.json` ; documentation locale : `/api/docs`. Pydantic valide les votes et les pages du catalogue ; le client TypeScript est typé dans `src/lib/api.ts`. Il n’est pas généré. Les autres réponses décrivent des artefacts versionnés ; aucun contrat clinique n’a changé.

Les requêtes paginent au serveur (100 lignes au maximum, 50 pour la revue). Les clés Query incluent mode et filtres ; AbortSignal interrompt les fetches périmés. La cache Python est bornée et vérifie les dates nanosecondes des sources ; un changement des partitions invalide le catalogue autorisé. Les exports utilisent un snapshot cohérent. Les journaux structurés ne contiennent ni chemin médical ni identifiant d’image. Une réponse de graphe publique explicite évite la traversée supplémentaire du sérialiseur générique ; GZip compresse les réponses volumineuses.

La PCA standardise les dimensions, luminosité, contraste et netteté d’entraînement uniquement. Ses axes et sa variance expliquée viennent de sklearn, sans embeddings inventés. Le graphe représente des relations documentées ou des hypothèses visuelles, jamais une confirmation clinique transitive. Les identifiants sont HMAC avec une clé conservée localement hors livraison.

Le Worker calcule une disposition illustrative. Le rendu utilise instances et buffers, DPR plafonné à 1,5, rendu à la demande et arrêt du travail du Worker au démontage. La 2D et l’inspection textuelle restent disponibles ; les dessins 2D sont bornés et l’interface annonce leurs limites. Perte de contexte : message et bascule 2D accessible. WebGPU est détecté mais le renderer principal reste WebGL, plus simple à maintenir ici. Aucun gain WebGPU n’est revendiqué.

Il n’y a pas de serveur de tâches longues ni de streaming fictif : la nouvelle API consulte les artefacts et leurs dates, sans lancer les traitements sensibles. Une date de modification n’est pas annoncée comme une date d’exécution ; une durée absente reste indisponible. Le pipeline a une alternative textuelle complète.

## Affichage initial et observabilité

Le texte et le schéma illustratif de l’accueil sont pré-rendus avant les requêtes. Les effectifs restent conditionnés par la réponse Python ; aucun compteur fictif n’est inséré dans le HTML initial. Motion ne masque pas ce premier contenu. Le reste des transitions reste disponible.

Les lanceurs configurent explicitement le logger JSON dermascan.research au niveau INFO. Les événements contiennent méthode, modèle de route, statut et durée ; pas de paramètres libres ou identifiants. Les accès Uvicorn détaillés restent désactivés. Le service est détaché des handles de la console, ce qui rend la main au lanceur Windows.

La référence /api/docs est le contrat OpenAPI JSON local, identique à /api/openapi.json. Les vues Swagger/ReDoc dépendant de ressources externes ne sont pas activées ; la CSP reste limitée à self.
