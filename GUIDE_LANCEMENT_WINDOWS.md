# Lancement Windows — P2 0.6.0

Le dossier de livraison est `DermaScanAI_P2_FINAL` sur le **Bureau Windows réel** (détecté par `Environment.GetFolderPath('Desktop')`, y compris OneDrive). Le code source est dans `code/`. Le dépôt de travail et `raw.zip` restent à leur place. Les archives partageables ne contiennent ni données médicales, ni test privé, ni environnement Python.

## Démarrage

1. Ouvrir `INSTALLER.cmd` si l’environnement n’est pas installé. Il appelle `code/scripts/setup.ps1`, qui exige [uv installé depuis sa source officielle](https://docs.astral.sh/uv/getting-started/installation/) et installe les versions du verrou `uv.lock`, avec outils de développement et options nécessaires. Aucun modèle officiel ni dataset n’est téléchargé par ce script.
2. Lancer `LANCER_DASHBOARD.cmd`. Le serveur écoute uniquement `127.0.0.1`. Ouvrir l’URL affichée dans le terminal. Garder cette fenêtre ouverte; Ctrl+C arrête le serveur.
3. Lancer `VERIFIER_DONNEES.cmd`. Le contrôle rapide porte sur les métadonnées/manifestes; pour recalculer tous les SHA, utiliser `code/scripts/verify-data.ps1 -Full` dans PowerShell. Le rapport indique explicitement si les images ont été relues.
4. `EXECUTER_TESTS.cmd` lance les tests logiciels et, si disponibles, les invariants des données locales. Leur réussite ne constitue pas une validation médicale.

Les lanceurs n’abaissent pas la politique de sécurité Windows. Si le système bloque un script, lire le message et suivre les règles du poste/établissement; aucun contournement de sécurité n’est automatisé. En PowerShell autorisé : `& .\code\scripts\setup.ps1`, puis `& .\code\scripts\launch-dashboard.ps1`.

## Chemins locaux

`code/local_paths.json` contient uniquement `data_home`, le chemin absolu du dépôt de travail existant contenant `data/`, `reports/` et les fichiers de revue privés. Ce fichier est ignoré par Git et absent des archives du code. Les lanceurs exécutent le code livré en prenant cette racine comme répertoire des données : ils ne recopient pas les images. Pour changer de disque, corriger ce chemin et vérifier les empreintes; les chemins d’images contenus dans les Parquet restent relatifs à la racine d’origine.

Ne déplacer ni supprimer le dépôt original tant que cette configuration le référence. Les rapports partageables sont copiés séparément dans `rapports_partageables/`; les files privées et labels du test restent dans la racine locale. Les personnes sans données peuvent ouvrir les guides, installer et lancer les tests unitaires ou générer une démonstration `python -m dermascan.cli smoke-train reports/synthetic-local`; elles ne disposent pas du catalogue médical.

## Utilisation du dashboard

Choisir « Résultats réels » pour l’audit des données, les partitions candidates et les restrictions. Les modèles M0–M3 restent non évalués. Pour la démonstration entraînée, choisir explicitement « Démonstration synthétique », puis charger `reports/synthetic-smoke-v0.6.0/evaluation/metrics.json`. Ses métriques ne sont jamais des performances cliniques. Une erreur de chemin ou un export incomplet produit un message; les chemins se rapportent à `data_home`.

Pour travailler avec P3 : [instructions P3](docs/p2/INTEGRATION_P3_V06.md). Pour la revue : [guide humain](GUIDE_REVUE_HUMAINE.md). Pour le jury : [guide P2](GUIDE_SOUTENANCE_P2.md). Ne jamais envoyer les fichiers privés ou DDI à un service externe par simple commodité.
