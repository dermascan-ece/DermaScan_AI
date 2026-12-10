> **Situation 0.4.0 :** voir [PROGRESS.md](PROGRESS.md) et [REPORT_V04.md](REPORT_V04.md). Les sections 0.3 ci-dessous décrivent l'historique : les masques sont désormais identifiés et autorisés pour la recherche CC BY-NC 4.0; PAD reste en quarantaine. Candidat actuel : 7 673 / 1 161 / 1 179, non gelé. Paquet P3 et documentation actuelle : [INTEGRATION_P3_V04.md](INTEGRATION_P3_V04.md).

# Modèles : note à P3, sans entraînement ni remplacement

Les modèles officiels restent M0 régression logistique, M1 CNN, M2 transformer et M3 PanDerm si accessible. P2 accepte leurs fichiers de probabilités selon CONTRACTS.md. Aucun poids ni résultat externe publié n’est présenté comme un résultat DermaScanAI.

| Candidat | Sources examinées | Conclusion pour P2/P3 |
|---|---|---|
| PanDerm Base | [Dépôt des auteurs](https://github.com/SiyuanYan1/PanDerm), [publication](https://pmc.ncbi.nlm.nih.gov/articles/PMC12353815/) | Base/Large et noms de checkpoints documentés; corpus dermatologique multi-institutions. Vérifier fichier de poids précis, licence au moment de l’accès et composition du préentraînement. Les mentions de HAM/DDI dans les benchmarks ne démontrent ni présence ni absence dans le préentraînement |
| DINOv3 | [Dépôt Meta](https://github.com/facebookresearch/dinov3), [licence dédiée](https://github.com/facebookresearch/dinov3/blob/main/LICENSE.md) | Backbones génériques, variantes de tailles diverses; conditions spécifiques, pas une licence Apache supposée. Proposition optionnelle à P3; aucun téléchargement, réglage, temps CPU ou export ONNX vérifié ici |
| DermFM-Zero | [Dépôt des auteurs](https://github.com/SiyuanYan1/DermFM-Zero), [carte des poids](https://huggingface.co/redlessone/DermFM-Zero) | Accès soumis à formulaire. Les textes consultés ne sont pas cohérents : README GitHub/étiquette HF évoquent CC BY-NC, un texte de demande HF mentionne NC-ND. Faire clarifier les termes exacts avant acceptation, adaptation ou redistribution. Ne pas utiliser automatiquement comme M4 |

P3 décide selon capacité CPU/GPU, mémoire disponible, licence, représentativité et hypothèse scientifique. Les tailles, latences et compatibilités ONNX ne sont pas inventées : elles doivent être mesurées sur le checkpoint et le prétraitement réellement retenus. Les modèles lourds ne sont pas nécessaires à l’audit P2 actuel.

La traçabilité du préentraînement doit préciser données exclues, inconnues ou recouvrantes. Les jeux internes, externes et de calibration ne doivent pas être amalgamés parce qu’un modèle fondation a de bons scores publiés.
