# Provenance et audit des 10 015 masques

Le fichier officiel [Dataverse HAM10000](https://doi.org/10.7910/DVN/DBW86T), version 4, contient `HAM10000_segmentations_lesion_tschandl.zip`, datafile **3838943**, non restreint. La [réponse API officielle](https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:10.7910/DVN/DBW86T) annonce CC BY-NC 4.0 pour cette distribution. L'attribution demandée cite [Tschandl et al., Nature Medicine 2020](https://doi.org/10.1038/s41591-020-0942-0).

Seuls 10 808 743 octets supplémentaires ont été téléchargés. MD5 officiel vérifié : `6e8d252e09cfdb0189199f15985a5b84`; SHA-256 local : `6d88d7df8cc806c938932939d50c17fb9ad206c143343e4702c81cf3453c1e7a`. Une comparaison SHA par membre confirme les **10 015 masques locaux**, sans différence. Un membre AppleDouble officiel est exclu. La preuve lie aussi l'empreinte du catalogue local des masques.

La description éditeur indique une curation par un seul dermatologue. Elle n'établit pas ici si les contours initiaux ont été tracés manuellement ou générés automatiquement. Il ne faut annoncer ni annotations à plusieurs lecteurs, ni étalon médical indépendant, ni validation clinique locale. L'usage de recherche non commerciale est documenté; attribution et conditions s'appliquent, sans autorisation commerciale présumée.

## Audit exécuté

Tous les masques sont PNG binaires lisibles, 600×450 et appariés par identifiant explicite à une photographie HAM. Zéro dimension image/masque différente, zéro masque vide, deux entièrement au premier plan, 119 avec plusieurs composantes connexes. Aucun retrait automatique. La fraction de premier plan médiane est 0,2321; quantiles 10/90 % : 0,0633 / 0,5865; minimum 0,00386, maximum 1.

`segmentation.py` produit surface en pixels, proportion, centroïde normalisé, boîte englobante, nombre et taille relative des composantes, contact du bord et indicateurs géométriques. Une forme atypique n'est pas une erreur médicale démontrée. `mask_morphology.parquet` conserve les résultats individuels localement; le résumé et les figures sont partageables sans vignette.

`data/unified/v0.4.0/mask_parent_groups.parquet` rattache chaque masque au représentant SHA de sa photographie, à son groupe et à sa partition candidate. Les alias exacts ne font pas circuler un masque dans plusieurs partitions. Aucun masque ni recadrage dérivé n'est une entrée du DataLoader photographique.

## Extension facultative à décider avec P3

Un protocole de segmentation séparé pourrait comparer U-Net et DeepLabV3+ (implémentation [segmentation_models.pytorch, MIT](https://github.com/qubvel-org/segmentation_models.pytorch)), puis [SAM 2](https://github.com/facebookresearch/sam2) ou [MedSAM](https://github.com/bowang-lab/MedSAM) (dépôts Apache-2.0; vérifier le checkpoint précis). Le nombre de paramètres U-Net/DeepLab dépend de l'encodeur; aucun budget GPU universel ne peut être fixé. SAM 2 prévoit des dépendances PyTorch/CUDA et des invites; MedSAM n'est pas spécialisé exclusivement en peau. Aucun poids téléchargé, aucune latence, VRAM ni performance cutanée mesurée ici.

P3 doit définir les invites et toute ROI sans consulter les masques du test. Une ROI réelle peut servir d'analyse exploratoire explicitement assistée, mais elle ne mesure pas un système autonome photo seule. Pour une comparaison de classification image complète/ROI, entraîner le segmentateur sur train uniquement et prédire les ROI de validation/test; figer ce pipeline sur validation. Ne jamais utiliser un masque test réel pour choisir un recadrage ou régler le modèle.

Le moteur calcule Dice, IoU, précision/rappel pixels et spécificité. Masques binaires stricts, dimensions identiques; vérité et prédiction vides donnent Dice/IoU=1 par convention explicitée, précision/rappel sans dénominateur restent null. Rapporter aussi les effectifs vides et la distribution par image; IC groupés par lésion à prévoir pour une étude réelle. Les tests vérifient des géométries connues. **Aucun Dice/IoU réel de modèle n'existe.**

Les masques peuvent aider à étudier artefacts et concentration des cartes de chaleur, mais le chevauchement avec un contour n'établit pas une explication causale ni une validité clinique. L'extension ne bloque pas la classification principale.
