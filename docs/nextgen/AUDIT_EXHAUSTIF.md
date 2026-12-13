# Audit avancé NEXTGEN — clôture du 13 décembre 2026

Mesures et recette exécutées le 12 décembre 2026 ; clôture documentaire et livraison le 13 décembre.

Reprise de 258f13683b1c05490be2b46d8eb7a0437e0195ea, branche benji/p2-nextgen-research. La livraison antérieure et son bundle Git sont sauvegardés ; l’ancien dossier FINAL est conservé. Aucun push, PR ou merge. Le moteur scientifique reste en 0.6.0, l’API/plateforme en 0.7.0.

Les parcours officiels utilisent maintenant un registre local lié aux SHA-256 du catalogue, des partitions, du protocole, des trois approbations et du Data Package P3. Aucune référence historique d’entraînement ne sert de repli. Les droits, identités patient/lésion, teintes et labels doivent correspondre entre catalogue et partitions. Les réponses sensibles vérifient la génération avant retour ; le client annule les données périmées et transmet son jeton.

Les résultats M0–M3 sont découverts à partir de vrais artefacts enregistrés. Poids, prétraitement, mapping, provenance, calibration et protocole sont contrôlés, puis les métriques sont reproduites par le moteur Python existant. Les transitions ont été exécutées sur des fixtures synthétiques isolées ; aucun résultat clinique n’a été inventé.

Le pipeline distingue disponibilité, exécution, interruption, approbation, gel et vérification. La présence d’un fichier n’est pas assimilée à une exécution. Le graphe remappe toutes ses relations après filtrage, propose hiérarchie, sous-graphes, LOD, multisélection, recherche, chemins, navigation des liens, export, caméra et alternatives textuelles/2D complètes. Un défaut de cadrage 2D observé dans Chrome a été corrigé et testé.

Les trois populations de revue conservent leurs protocoles et registres : historique, liens structurels et inter-datasets autorisés. Pagination, priorité, recherche, reprise, historique, désaccords, révision concurrente et jeton du protocole sont intégrés. Les noms restent déclaratifs. Aucun vote médical n’a été soumis pendant la recette.

La recette finale comporte 298 tests Python, 0 échec, 0 erreur, couverture 89.95 %, 163 tests Vitest et 56 tests Playwright attendus réussis (0 inattendu, 0 ignoré). Voir RAPPORT_TESTS_COMPLETS.md et les preuves, sans additionner les campagnes répétées.

Lighthouse, GPU, API, sécurité et stabilité ont leurs rapports distincts. Les résultats inférieurs aux objectifs et les essais initiaux infructueux sont explicités. L’intégrité du code livré est assurée par les manifestes, empreintes et application indépendante du patch.

État scientifique inchangé : 3 sources, 13 592 photographies historiquement lisibles, 13 571 empreintes uniques, 10 015 masques auxiliaires. HAM : 10 015/10 013 uniques ; ISIC2016 : 1 279/1 275 ; PAD : 2 298/2 283 en quarantaine. Le candidat HAM compte 7 673 train, 1 161 validation et 1 179 test. Il n’est pas gelé. Les vérifications rapides actuelles ne sont pas un nouveau décodage/rehash de toutes les photos.

À réaliser avec l’équipe : vraies revues et approbations du protocole, autorisations PAD/DDI, gel après résolution conservatrice, vrais poids/prédictions P3, reproduction des scores officiels et recette utilisateur. Un essai humain avec lecteur d’écran reste à faire. La période de stabilité observée ne prouve pas l’absence universelle de fuite mémoire.
