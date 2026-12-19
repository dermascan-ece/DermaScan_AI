# Défendre le travail P2 devant le jury

## Notre rôle et ce que nous pouvons affirmer

P2 prépare les données et mesure les modèles. P3 développe les modèles, P4 les expose dans une API, P5 construit l’interface et P1 coordonne. Notre réalisation est un logiciel reproductible d’audit, de contrôle des fuites et d’évaluation. Nous avons exécuté l’audit des données disponibles et une chaîne complète sur des images synthétiques. Nous n’avons pas encore de performance clinique DermaScanAI : il manque les revues, le protocole signé et les prédictions officielles P3.

Phrase d’ouverture possible : « Nous avons rendu les données et les évaluations traçables. Un résultat n’est accepté que si l’on sait quelles données, quels poids, quel prétraitement et quel protocole l’ont produit. » Les tests logiciels prouvent des comportements du programme, pas la fiabilité d’un diagnostic médical.

## Architecture et pipeline

```mermaid
flowchart LR
  A[Archive locale intacte] --> B[Inventaire et empreintes]
  B --> C[Catalogue unifié et audit]
  C --> D[Doublons et graphe de similarités]
  D --> E[Revue de deux personnes P2]
  E --> F[Candidat conservateur]
  F --> G[Protocole P2-A / P2-B / P3]
  G --> H[Gel versionné et sceau]
  H --> I[Paquet P3 sans labels test]
  I --> J[Prédictions P3 et provenance]
  J --> K[Calibration sur réserve validation]
  K --> L[Test et rapports agrégés]
```

Les étapes humaines ne sont pas simulées. Le pipeline s’arrête lorsqu’un droit d’usage, un fichier ou une approbation manque. Les originaux ne sont pas nettoyés en place : les exclusions et nouvelles versions sont tracées.

Python constitue le moteur; uv et son verrou reproduisent l’environnement. Polars/Parquet harmonisent les tables; Pandera/Pydantic contrôlent les contrats. Pillow/OpenCV/ImageHash analysent les images; NetworkX décrit les liens. NumPy/SciPy/scikit-learn calculent les statistiques; Plotly/Matplotlib produisent les figures. Streamlit présente 12 vues. Pytest, Ruff et MyPy vérifient le code. MLflow conserve les expériences locales. DVC reste un outil facultatif séparé et suspendu dans cette livraison à cause de diskcache, sans impact sur le calcul des métriques. PyTorch est une option P3, pas une dépendance du moteur P2. Docker et les modèles réels ne sont pas déclarés validés.

## Données réellement présentes

| Source | Photos | Fichiers distincts SHA | Situation |
|---|---:|---:|---|
| HAM10000 | 10 015 | 10 013 | Droits de recherche revus, IDs de lésion, pas de patients ni de teintes documentées |
| ISIC 2016 Part 3 | 1 279 | 1 275 | Droits revus, IDs patient/lésion absents; cohorte candidate, indépendance non établie |
| PAD local | 2 298 | 2 283 | Miroir non authentifié; quarantaine maintenue |
| Ensemble | 13 592 | 13 571 | Unicité de fichiers, jamais un nombre de patients |

Toutes ces photos sont techniquement lisibles. Il y a 11 288 fichiers distincts HAM/ISIC aux droits revus; cela ne signifie ni indépendance, ni qualité clinique universelle. Les 10 015 masques HAM sont des annotations auxiliaires séparées, pas 10 015 photos supplémentaires. Les fichiers AppleDouble sont exclus. DDI n’est pas acquis. Une teinte de peau manquante reste inconnue : nous ne la devinons pas depuis les pixels.

## Doublons et fuites de données

Un SHA identique signifie que deux fichiers ont exactement les mêmes octets. Un hash perceptuel proche signifie seulement que les images se ressemblent; recadrage, rotation ou structures communes peuvent produire un signal. Les deux notions sont différentes. Les 21 groupes d’alias exacts ne résolvent pas les 7 030 candidats dHash.

Une fuite apparaît lorsque le modèle retrouve dans le test une information déjà vue à l’entraînement : même photo, même lésion, même patient ou dérivé. Le découpage regroupe donc les identités documentées et traite conservativement les liens suspects. Le graphe représente une photo par sommet et un lien par relation; une composante est un ensemble connecté. Une chaîne de ressemblances peut créer une grande composante sans que toutes les photos soient la même lésion. Celle de 2 297 photos contient 1 118 IDs de lésions; nous ne les fusionnons pas cliniquement. Les ponts aident à prioriser la revue, pas à supprimer automatiquement des liens.

Le candidat A contient 7 673 train, 1 161 validation et 1 179 test, soit 10 013 SHA HAM uniques. Une répartition légèrement différente de 70/15/15 peut être nécessaire pour ne pas couper les groupes. La validation est elle-même divisée en tuning (choix du modèle) et calibration (température, seuils et rejet). Le test reste fermé jusqu’à approbation; aucun seuil ne doit être choisi d’après ses résultats. Si l’on adapte ensuite le modèle au test, il faut reconnaître cette réutilisation et prévoir une nouvelle évaluation indépendante.

## Métriques, exemples et classes rares

La sensibilité est la fraction des positifs reconnus. La spécificité est la fraction des négatifs correctement écartés. La précision dépend aussi de la fréquence de la maladie. L’accuracy peut masquer les erreurs d’une classe rare. L’AUC décrit le classement des scores à travers les seuils; elle ne choisit pas le seuil opérationnel et ne démontre pas une utilité clinique.

Dans le protocole binaire, il faut d’abord décider quelles catégories sont positives; ce choix médical revient à l’équipe. Les probabilités de ces catégories sont additionnées. Le seuil est ensuite choisi sur validation, par exemple pour une spécificité cible. Cette cible n’est pas garantie sur le test. Les métriques multiclasses utilisent argmax et sont rapportées séparément. Une classe absente rend certaines métriques indéfinies : nous affichons null, pas un score parfait ou zéro arbitraire. Dans le candidat test, df ne compte que 8 images et vasc 11 : leur interprétation demande de la prudence.

## Calibration et incertitude

Un modèle calibré donne des probabilités qui correspondent mieux aux fréquences observées. La température ajuste les probabilités à partir de la réserve de validation; cela ne transforme pas automatiquement une mauvaise classification en bonne classification. ECE est ici une mesure par confiance de la classe prédite, dépendante du nombre de bins; Brier et log-loss complètent l’analyse.

Le rejet consiste à s’abstenir pour certaines prédictions. Sa couverture est la proportion d’images acceptées, son risque le taux d’erreur parmi elles. Il faut nommer ce risque : multiclasse ou binaire. L’audit a reproduit une accuracy multiclasse de 100 % avec une accuracy binaire de 50 % et une spécificité de 0 %, tout en acceptant 100 % des cas. Le logiciel rapporte désormais les deux objectifs, la couverture par catégorie/groupe et les performances acceptées. Un rejet sélectionné empiriquement sur validation n’est pas une garantie prospective.

Un intervalle de confiance représente l’incertitude d’estimation sous des hypothèses. Le bootstrap groupé retire et remet des groupes entiers, pour garder ensemble les images d’un même patient/une même lésion. Si toutes les observations disponibles réussissent, tous les tirages peuvent réussir : l’intervalle [100 %,100 %] ne prouve alors pas une certitude. Il est signalé dégénéré et ses bornes fiables sont laissées nulles. Pour huit essais de Bernoulli réellement indépendants, l’intervalle exact 95 % est environ [63,1 %,100 %]. Nous ne l’appliquons pas à huit photos corrélées d’une lésion. Sans IDs externes fiables, les scores restent descriptifs au niveau image, sans IC patient inventé.

## Équité et robustesse

Une comparaison par teinte exige une annotation documentée et des effectifs suffisants. Une teinte clinique, un Fitzpatrick autodéclaré et un Monk estimé ne sont pas interchangeables. Les écarts peuvent refléter diagnostic, appareil, lieu, recrutement ou prévalence. Ils ne prouvent pas à eux seuls une discrimination causale. Il faut publier les inconnus, les effectifs et les limites, y compris les groupes qui ne peuvent pas être évalués.

La robustesse mesure les changements face à des perturbations autorisées (luminosité, flou, compression, etc.). Elle demande de nouvelles prédictions du même modèle; générer des images perturbées ne produit pas encore une mesure de robustesse. Les droits DDI interdisent notamment les dérivés sans clarification : aucun test de transformation DDI n’est prétendu effectué.

## Questions probables

« Pourquoi pas un gros score final ? » Parce que nous refusons d’inventer les prédictions de P3 et d’appeler un candidat non revu un test validé.

« Pourquoi garder PAD en quarantaine ? » La taille correspond à la distribution annoncée, mais cela ne démontre pas que les métadonnées et chaque image correspondent aux originaux officiels. Les contradictions de lésion/patient du miroir restent à résoudre.

« Pourquoi ne pas utiliser toutes les données pour entraîner ? » Une évaluation externe doit rester séparée; les licences, la provenance et le chevauchement avec le préentraînement comptent autant que la quantité.

« Qu’avez-vous personnellement développé ? » Le catalogue et les contrôles, la déduplication et la revue, le protocole de gel, le paquet P3 aveugle, les contrats/provenances, le moteur statistique et le dashboard. Les scores publiés par des auteurs externes et la démonstration synthétique ne sont pas les performances médicales de notre projet.

Pour les preuves et actions finales : [second audit](AUDIT_CORRECTIONS_V2.md), [checklist](CHECKLIST_VALIDATION_FINALE.md), [rapport 0.6](docs/p2/REPORT_V06.md).
