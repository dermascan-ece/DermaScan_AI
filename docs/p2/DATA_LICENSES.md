# Sources et licences

Vérification du 10 décembre 2026. MIT couvre le code du projet, pas les images ni les poids.

| Source | État vérifié | Conséquence |
|---|---|---|
| [HAM10000 Dataverse](https://doi.org/10.7910/DVN/DBW86T) | API v4.0 accessible; `termsOfUse` contient CC BY-NC 4.0; trois fichiers non restreints sélectionnés | Acquisition réelle réalisée pour recherche académique non commerciale; conserver attribution et sources |
| [PAD-UFES-20 v1](https://data.mendeley.com/datasets/zr7vgbcyr2/1) | CC BY 4.0; API de l’éditeur donne un ZIP et son SHA-256 | Téléchargement essayé mais serveur 403; aucune image PAD locale déclarée acquise |
| [DDI](https://ddi-dataset.github.io/) | Accord Stanford : recherche personnelle non commerciale, inscription individuelle, pas de redistribution ni lien partagé, restriction sur les dérivés | Pas d’acceptation d’accord ni téléchargement effectué; transformations bloquées dans le code |
| [ISIC](https://www.isic-archive.com/blank-1) | Licence et attribution par image | Métadonnées de la collection 66 acquises : 10 015 lignes CC-BY-NC; aucun droit global supposé pour le reste de l’archive |
| Drive `raw.zip` | Nom, taille et SHA-256 retournés par le connecteur; aucun contenu acquis | Provenance, licences, catégories et effectifs inconnus; quarantaine logique et inspection uniquement après acquisition |

L’API Dataverse fournit des MD5 pour les fichiers originaux de cette version. Ils sont vérifiés après transfert HTTPS; des SHA-256 locaux sont calculés et conservés séparément. Un SHA-256 calculé localement n’est pas présenté comme une empreinte publiée par l’éditeur. Pour les métadonnées tabulaires, `format=original` est nécessaire : le fichier API peut s’appeler `.tab` tout en contenant le CSV original.

Attribution HAM10000 : Tschandl, Rosendahl et Kittler, *The HAM10000 dataset*, Scientific Data (2018), [publication originale](https://www.nature.com/articles/sdata2018161). ISIC 2018 : citer également Codella et al., [page officielle des données](https://challenge.isic-archive.com/data/).

Un accès à Drive ne confère pas les licences de ses sous-ensembles. Une annotation de source supposée à partir d’un nom de dossier ne suffit pas. Aucune donnée médicale n’est envoyée vers un stockage distant par les scripts fournis. Le stockage DVC est local; un éventuel remote Drive doit faire l’objet d’une décision distincte de l’équipe, source par source, en excluant notamment les données non redistribuables.
