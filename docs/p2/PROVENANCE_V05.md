# Provenance, licences et limites — vérification 0.5.0

Trois corpus photographiques réellement disponibles : HAM10000 (10 015 photos/10 013 SHA), ISIC 2016 Part 3 (1 279/1 275), PAD local (2 298/2 283). Globalement 13 592 photos/13 571 SHA, sans groupe exact inter-dataset. Un nouveau scan des photographies et de raw.zip confirme les empreintes antérieures, sans modification de l'archive. Les audits photo 0.3 sont réutilisés après ce contrôle d'intégrité; lisibilité technique ne vaut pas validation clinique.

## HAM et masques

La [distribution officielle Dataverse](https://doi.org/10.7910/DVN/DBW86T), version 4, reste accessible via son API (HTTP 200). Les conditions et références des fichiers sont conservées localement. Les 10 015 masques ont été comparés en 0.4 au ZIP officiel, MD5 éditeur puis SHA par membre vérifiés, sous CC BY-NC 4.0. Les fichiers sources n'ont pas changé; il n'a pas été nécessaire de les télécharger une seconde fois. L'éditeur décrit une curation par un seul dermatologue; le workflow initial manuel/automatique n'est pas entièrement établi. Ne pas les présenter comme un étalon indépendant à plusieurs annotateurs.

L'audit complet contient surfaces en pixels, fractions, centroïdes, boîtes englobantes, composantes et correspondances. Zéro vide/décalage de dimensions, deux masques entièrement au premier plan, 119 multicomposantes. Dice/IoU et cas vides sont testés sur géométries connues; aucune segmentation de modèle réelle ne peut être évaluée sans prédictions. ROI, segmentation et cartes de chaleur restent une extension facultative, sans masque réel fourni comme entrée au test photo seule. Voir MASKS_V04.md.

## PAD : preuve encore insuffisante

Le [site éditeur Mendeley](https://data.mendeley.com/datasets/zr7vgbcyr2/1) décrit la version 1 sous CC BY 4.0, les images smartphone et la distinction des catégories. La nouvelle tentative du CSV officiel retourne HTTP 403 (contrôle Cloudflare); l'ancienne URL publique de liste de fichiers retourne 404. Aucun contournement ni téléchargement massif. Le CSV miroir diffère toujours du digest éditeur connu; les noms correspondant aux 2 298 images ne prouvent pas l'identité des pixels/annotations.

Le miroir comporte 1 373 patients, 1 641 valeurs brutes lesion_id et **1 891 couples patient/lésion**. **250 numéros de lésion** apparaissent sous plusieurs patient_id; **226** de ces numéros portent plusieurs catégories. Ce résultat ne permet pas de conclure à une numérotation locale officiellement voulue : il peut refléter des incohérences ou transformations du miroir. La publication annonce 1 641 lésions; la discordance doit être résolue sur les octets officiels. Les groupes patient/lésion provisoires du miroir ne sont pas des identités éditeur validées.

Il manque le CSV officiel versionné et vérifié, l'explication de ses différences et une comparaison des images avec des octets/digests éditeur. Un tag GPSInfo déjà détecté reste en quarantaine; aucune coordonnée n'est lue/exportée. **Quarantaine maintenue**, pas d'évaluation externe PAD officielle, ni d'inférence de phototype.

## DDI et diversité

[DDI officiel](https://ddi-dataset.github.io/) annonce 656 images/570 patients et des annotations de teinte documentées; zéro fichier DDI est acquis ici. Chaque utilisateur doit s'inscrire individuellement via AIMI, lire/accepter lui-même les termes, sans partage de lien ou données. L'accord interdit notamment les dérivés; clarifier les transformations nécessaires avant utilisation. Le code ne l'accepte pas à la place de l'utilisateur.

L'adaptateur accepte CSV/Parquet, conserve les annotations numériques sous forme textuelle sans les inventer et reste en quarantaine par défaut. Une attestation individuelle, datée, liée au SHA des métadonnées et à la référence de l'accord est exigée pour le statut revu; elle n'est pas une validation émise par Stanford. Les seuls essais utilisent des fixtures explicitement synthétiques. Le modèle d'attestation utilisateur doit garder `agreement_accepted_by_user=false` tant que l'accord n'a pas réellement été accepté. Voir DDI_IMPORT.md et `data prepare --help`.

[SCIN](https://github.com/google-research-datasets/scin) fournit des photos cliniques issues de contributions consenties, annotations déclarées/estimées de Fitzpatrick et Monk distinctes, labels dermatologues et problèmes de doublons/manquants documentés. La [SCIN Data Use License](https://github.com/google-research-datasets/scin/blob/main/LICENSE) a été relue, sans accepter un accord personnel ni télécharger de photos. Intérêt : diversité et conditions courantes, sans supposer une vérité histologique de malignité.

[Fitzpatrick17k](https://github.com/mattgroh/fitzpatrick17k) annonce CC BY-NC-SA 3.0 et des images provenant d'atlas; des liens sont cassés et l'accès alternatif nécessite une démarche auprès des auteurs. Les droits des images sources et duplications doivent être revus avant usage. SCIN/Fitz17k sont étudiés, pas ajoutés automatiquement au test externe. Aucun phototype ni origine ethnique n'est inféré des pixels.

ISIC 2016 réunit ici 900 images d'ancien train et 379 d'ancien test, quatre paires exactes dont trois traversantes. CSV officiels vérifiés antérieurement; aucun patient/lésion disponible. Les 3 883 ressemblances inter-datasets restent non résolues, dont 3 730 HAM–ISIC. Ni zéro SHA croisé ni une licence ouverte ne démontrent une indépendance patient ou une absence de contamination du préentraînement. Voir PAD_ISIC_V04.md et GRAPH_V05.md.

L’audit image-masque a également été réexécuté en 0.5 (SHA, décodage et géométrie), sans discordance : voir reports/v0.5.0/masks/mask_audit_summary.json et masks-v0.5.0.log. Les méthodes antérieures et les nouvelles preuves ne sont pas confondues avec une validation clinique.
