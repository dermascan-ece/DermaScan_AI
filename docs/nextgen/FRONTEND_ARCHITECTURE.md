# Architecture après audit avancé

Huit routes Next.js statiques et leurs liens directs sont servis par FastAPI sur 127.0.0.1. Aucun serveur Node n’est nécessaire à l’utilisation du build. Streamlit et le moteur scientifique Python P2 sont conservés ; l’API clinique P4 reste distincte.

Le registre local data/research/references.json, validé par scientific_references.py, relie catalogue, candidat/approuvé, sceau, protocole, approbations et package P3 par SHA-256. Une référence approuvée invalide bloque l’accès ; elle ne revient jamais à l’ancien train. Un cache ne peut pas ignorer une corruption avec mtime restaurée. Les vérifications sont réutilisées seulement dans une même requête et refaites avant retour des réponses sensibles.

TanStack Query inclut mode, jeton et filtres dans ses clés, annule les requêtes obsolètes et remonte les composants après changement. X-P2-Reference et le paramètre reference des images/exports refusent l’ancienne génération en 409. L’observation côté interface est périodique (deux secondes), elle ne promet pas d’effacer instantanément une information déjà affichée.

Les photographies doivent appartenir au train autorisé, avoir droits examinés, licence non vide et SHA conforme, ou être explicitement autorisées pour la population de revue. Les sorties PNG sont sans EXIF. Les masques exigent le catalogue parent enregistré et le SHA de la photo courante. PCA sur caractéristiques finies du train seulement, calculée par sklearn ; aucune étiquette individuelle test exposée.

Les graphes filtrés sont induits : indices des arêtes et des ponts remappés. Toutes les relations et tous les nœuds filtrés sont accessibles par tables paginées. Le Worker JavaScript calcule une disposition illustrative, distincte de la PCA qualité. Three.js est importé volontairement : instances, buffers, rendu à la demande, DPR adaptatif, nettoyage des ressources, reprise de contexte et repli 2D. Le rendu du produit reste WebGL ; WebGPU et Rust/WASM sont expérimentaux hors parcours actif.

Les résultats enregistrés passent par official_results.py et le moteur Python. Les états du pipeline proviennent d’artefacts hashés et de reçus d’exécution PID/date de création ; fichier présent signifie disponible, pas réussi. Aucun endpoint HTTP ne gèle, approuve, entraîne ou active des références.

La CSP du build autorise la réhydratation par SHA-256, sans unsafe-inline pour les scripts. Les styles dynamiques conservent style-src unsafe-inline. Redémarrer l’API après changement de build. Les scènes et graphiques réagissent au thème et nettoient observers/ressources au démontage.
