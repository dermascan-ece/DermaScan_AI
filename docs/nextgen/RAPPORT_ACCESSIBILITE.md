# Accessibilité et mesures Lighthouse

Trois mesures successives par espace synthétique, Chrome système, profil mobile et throttling Lighthouse par défaut. Les scores ne sont pas des performances sur téléphone réel. Les JSON complets et leurs métriques FCP, Speed Index, transfert total, JS, requêtes, LCP, CLS et TBT sont livrés ; interactive_ms vaut null si cette version Lighthouse ne fournit plus cette métrique.

| Espace | P médiane | A médiane | LCP ms | CLS | TBT ms | JS transféré octets | Requêtes |
|---|---:|---:|---:|---:|---:|---:|---:|
| / | 92 | 100 | 2398.28 | 0 | 153 | 402103 | 17 |
| /dataset/ | 72 | 100 | 3933.54 | 0.1 | 380 | 619310 | 22 |
| /universe/ | 62 | 98 | 3975.07 | 0.55 | 128 | 414174 | 22 |
| /review/ | 78 | 100 | 4182.78 | 0.1 | 194 | 407046 | 22 |
| /masks/ | 75 | 98 | 4137.26 | 0.13 | 215.83 | 405505 | 21 |
| /evaluation/ | 56.0 | 98 | 4517.14 | 0.07 | 975 | 605942 | 23 |
| /pipeline/ | 64 | 98 | 3853.33 | 0.33 | 239 | 496627 | 22 |
| /reports/ | 77 | 100 | 3988.5 | 0.14 | 138.0 | 404913 | 19 |

Le seuil visé de 90 n’est pas atteint par toutes les vues graphiques sur ce profil. Le chargement différé, les bibliothèques de graphiques et les variations d’hydratation restent des coûts mesurés. Les médianes sont présentées avec les trois mesures, sans éliminer les valeurs faibles. Les vues lourdes ne sont pas comparées à une page statique vide. L’alerte Lighthouse restante sur quatre vues est heading-order (saut d’un niveau de titre), classée bonne pratique par cet outil et absente du jeu de règles AA sélectionné dans axe ; elle reste signalée pour la recette lecteur d’écran.

Axe a été exécuté sur les huit espaces dans quatre moteurs et sur les seize captures clair/sombre Chrome. Les parcours vérifient clavier, palette Ctrl+K, focus visible, thème, cinq dimensions, zoom et réduction des animations. Le graphe possède des alternatives tabulaires complètes et une sélection clavier ; les couleurs dépendent du thème et ne portent pas seules la sémantique. Les graphes et le pipeline ont une alternative textuelle.

Une manipulation Windows native a vérifié la navigation, la paire suivante, le thème, la palette et le parcours jury. Un contrôle Chrome distinct confirme document.fullscreenElement après activation de la visite ; le repli explicite reste disponible si le navigateur de soutenance le refuse. Aucun lecteur d’écran n’a été validé par écoute humaine. Pas de certification WCAG revendiquée ; faire la recette NVDA/Narrateur et utilisateur avec l’équipe.
