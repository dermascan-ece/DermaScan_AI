# DDI : autorisation personnelle puis importation locale

DDI est absent de raw.zip et du catalogue actuel. La [page officielle des auteurs](https://ddi-dataset.github.io/) renvoie au portail AIMI Stanford et présente les conditions. Chaque utilisateur doit s'inscrire, lire l'accord et l'accepter lui-même s'il y consent. Aucun accord, demande ou message n'est envoyé ici.

1. Suivre le lien AIMI officiel, sans miroir non autorisé. Identifier nominativement les utilisateurs et l'usage académique prévu; examiner les obligations, restrictions de redistribution/dérivés et de réidentification. Faire clarifier les transformations si nécessaire avant augmentation ou segmentation.
2. Conserver autorisation, date et version de l'accord dans un emplacement privé. Ne jamais mettre dans Git un lien signé, jeton, pièce d'identité ou copie des données. Le droit d'un membre ne permet pas de partager automatiquement les fichiers avec tout le groupe.
3. Télécharger par le mécanisme officiel après autorisation. Calculer SHA-256, taille, inventaire et intégrité; utiliser `dermascan data inspect-drive` pour l'inventaire d'archive et `data extract` après contrôle de la licence. Une copie obtenue d'un tiers n'est pas automatiquement autorisée.
4. Examiner le schéma effectivement reçu; l'adaptateur `dermascan data prepare ddi --help` préserve les annotations source. Importer dans un répertoire privé dédié, auditer images, champs et valeurs manquantes; documenter les identifiants patient/lésion réellement fournis sans les inventer.
5. Ajouter une provenance et une décision d'usage versionnées. Vérifier les chevauchements exacts/perceptuels avec HAM, ISIC, PAD et les données de préentraînement connues. Maintenir les données externes distinctes du train, y compris les calibrations.
6. Après accord de protocole et prédictions P3, calculer les métriques par annotations de groupe disponibles avec effectifs et IC groupés. L'absence de groupes suffisants donne « Non mesurable », jamais une estimation de phototype sur photographie.

La procédure est prête; l'import réel, l'authentification, les preuves d'autorisation et le téléchargement restent bloqués par ces étapes humaines/externe. L'adaptateur est testé sur fixtures; aucune validation réelle DDI n'est revendiquée. Le choix prioritaire DDI vise l'évaluation clinique/diversité.
