# Installer et utiliser sous Windows

La livraison Bureau contient `code/`, rapports, captures, archives et sept lanceurs. Les données restent dans leur dossier initial. Le seul chemin propre à cet ordinateur est dans `code/local_paths.json`, hors ZIP et hors Git : `{"data_home":"CHEMIN_DU_PROJET_CONTENANT_DATA_ET_REPORTS"}`. `DERMASCAN_DATA_HOME` peut aussi définir cette racine.

Prérequis de cette plateforme : Windows, Node.js 22.13+ ou 24 LTS (24.11.0 testé), uv et Python 3.12 accessible à uv. jsdom 29.1.1 est épinglé pour rester compatible avec Node installé ; jsdom 31 demandait une version plus récente. Le verrou a été régénéré sans node_modules, puis vérifié avec npm ci. `INSTALLER.cmd` installe depuis les verrous, puis construit Next. Il utilise Internet pour les dépendances, jamais pour envoyer les données médicales. Ensuite l’application fonctionne sans serveur Node, sur localhost.

- `LANCER_DERMASCANAI.cmd` : ouvre la plateforme, port 8530 par défaut.
- `LANCER_DASHBOARD_CLASSIQUE.cmd` : ouvre Streamlit, port 8532.
- `EXECUTER_TESTS_COMPLETS.cmd -NoBrowser` : suite Python, contrôles, Streamlit, composants et quatre navigateurs. Playwright installe Chromium/Firefox/WebKit ; Chrome Windows doit être installé séparément. Le test Chrome n’est pas déclaré réussi s’il manque.
- `VERIFIER_DONNEES.cmd` : contrôle rapide des empreintes de catalogue/partition/package. Le scan SHA complet historique est conservé ; le scan rapide n’est pas un nouveau scan de toutes les photos.
- `EXECUTER_BENCHMARKS.cmd -NoBrowser` : charge locale 1/4/12 lecteurs.
- `AUDIT_SECURITE.cmd` : audits de dépendances et Bandit ; les alertes sont documentées, DVC n’est pas réactivé.

Options : `-Port 8534`, `-ClassicPort 8535`, `-NoBrowser`. Les processus du serveur tournent sans fenêtre et les logs sont dans `code/reports/verification`. Le lanceur vérifie qu’un port déjà occupé répond bien comme P2, sinon il échoue. La version simple peut réutiliser un serveur P2 déjà actif : fermer l’ancien avant de changer de copie de code. Pour arrêter, utiliser le PID du journal et vérifier dans le Gestionnaire des tâches qu’il appartient bien à uvicorn P2 ; ne pas fermer les autres applications. Pas de désinstallation automatique ni suppression des données.

La démo synthétique est isolée. Les écritures réelles ne s’activent que volontairement via DERMASCAN_ALLOW_REAL_REVIEWS=1 ; cela ne constitue ni une authentification ni une approbation scientifique. Ne pas exposer le port au réseau. Une politique PowerShell d’entreprise peut demander une validation administrateur : ne pas la contourner.

Reproduction développement : `uv sync --frozen --group dev --extra acquisition --extra analytics --extra dashboard --extra tracking --extra reports --extra research`, puis `npm ci` et `npm run build` depuis apps/research-dashboard. Le profil de dix minutes est `powershell -File scripts/profile-research.ps1 -Port 8530 -Seconds 600`. La recette finale comprend une installation réelle dans la nouvelle copie Bureau.

## Temporaires et OneDrive

Les temporaires pytest sont désormais isolés dans un dossier Windows TEMP unique à chaque exécution ; la couverture reste propre à la copie du code. UV_LINK_MODE=copy évite les erreurs de liens physiques dans les dossiers synchronisés. Une première mise à jour des métadonnées Python OneDrive a nécessité une réparation locale du seul dossier dist-info du projet ; les dépendances ont ensuite été réinstallées depuis le verrou. npm ci a réellement ajouté 329 paquets en environ huit minutes sur ce Bureau synchronisé. Aucun contournement de politique d’entreprise ni copie de dataset.
