# Prise en main P2 — Windows et nouvel ordinateur

Depuis la racine du dépôt, avec Python/uv installables selon les politiques de l'ordinateur :

```powershell
.\scripts\setup.ps1
.\scripts\launch-dashboard.ps1
```

L'interface reste sur 127.0.0.1. Fermer le serveur par Ctrl+C. Si PowerShell bloque les scripts, suivre la politique de l'établissement ou exécuter les commandes uv équivalentes ci-dessous; ne pas désactiver globalement les contrôles du poste.

```powershell
uv sync --frozen --group dev --extra acquisition --extra analytics --extra dashboard --extra tracking --extra reports
uv run streamlit run dashboard/app.py --server.address 127.0.0.1
```

## Les commandes quotidiennes

```powershell
.\scripts\verify-data.ps1
.\scripts\verify-data.ps1 -Full
.\scripts\run-tests.ps1
.\scripts\generate-reports.ps1
.\scripts\p2.ps1 -Action Smoke -Output reports/synthetic-smoke-local-run1
```

La vérification rapide contrôle catalogues, manifestes, groupes et paquet. `-Full` recalcule les SHA des photos et de raw.zip si ce fichier existe dans Downloads; les originaux ne sont pas modifiés. Le résultat rapide ne remplace pas la preuve du scan complet. La démonstration entraîne seulement sur des images synthétiques, n'est pas M0 et n'ouvre pas le test médical. Employer un nouveau répertoire pour chaque démonstration.

La génération des rapports réutilise les audits photo inchangés et les sources 0.3/0.4, analyse les graphes, produit la comparaison et vérifie le paquet candidat. Elle n'approuve aucune décision et ne gèle rien. Si des décisions changent, l'étude ou le bundle existants ne sont pas écrasés silencieusement : créer une nouvelle version via les commandes de bibliothèque/CLI documentées dans FREEZE_PROTOCOL.md. Les traces anciennes restent conservées.

## Migration sur un nouveau poste

1. Vérifier le manifeste SHA de la livraison puis décompresser le ZIP du code dans un dossier de travail. Ne pas appliquer un patch à un ZIP contenant déjà la même version. Installer par les commandes ci-dessus.
2. Le code fonctionne sans données pour les tests synthétiques; les tests réels indiquent alors leurs prérequis absents. Aucune donnée médicale n'est téléchargée automatiquement par les tests.
3. Pour P2, restaurer uniquement depuis une copie privée autorisée les données et métadonnées versionnées nécessaires (`data/raw`, `data/unified`, `data/splits`, `data/packages`, journaux de revue et rapports sources 0.3/0.4). Respecter les restrictions de chaque corpus. Pour P3, fournir uniquement les images autorisées et le paquet aveugle approprié; conserver le catalogue et les labels test chez P2.
4. Les chemins photographiques du catalogue et du paquet sont relatifs. Si un journal d'import ou catalogue auxiliaire contient un chemin absolu de l'ancien poste, régénérer cette métadonnée dans une nouvelle version via l'import existant; ne pas remplacer des SHA pour masquer un problème de chemin. Les masques restent une extension distincte. Ne pas déplacer/éditer un dossier gelé à l'intérieur de ses fichiers; une copie complète vérifiée peut être restaurée ailleurs.
5. Recalculer les SHA par `verify-data.ps1 -Full`, ouvrir les douze vues, confirmer la provenance/quarantaine et les versions avant travail. Le parcours de gel et d'évaluation figure dans FREEZE_PROTOCOL.md et INTEGRATION_P3_V05.md. Le script `evaluate-p3.ps1` refuse les paquets non approuvés.

Une absence de dataset ou de poids P3 donne « Non évalué » ou une erreur explicite de prérequis, jamais une métrique fictive. Docker et CI distante ne sont pas requis pour ouvrir le dashboard local; ils restent des contrôles d'intégration distincts non revendiqués ici.
