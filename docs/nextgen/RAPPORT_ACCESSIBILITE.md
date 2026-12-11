# Accessibilité — objectif WCAG 2.2 AA

HTML natif, navigation nommée, lien d’évitement, focus visible, boutons nommés, formulaires associés à leurs labels et images avec alternatives. Palette Ctrl+K, Échap et cycle de tabulation ; thème clair/sombre et réduction des animations. Le menu mobile fermé est inert. Tableau défilant focusable, graphiques accompagnés de valeurs textuelles et alternative 2D aux scènes GPU. Le pipeline dispose d’une liste textuelle.

axe-core est exécuté sur les huit espaces synthétiques pour chacun des quatre moteurs avec wcag2a/wcag2aa/wcag21aa/wcag22aa. Les JSON par moteur décrivent les violations détectées ; vérifier la recette finale. L’analyse a révélé le tableau non focusable et les interactions imbriquées du pipeline, corrigés. Lighthouse mobile a également trouvé le bouton de recherche sans nom lorsque son texte était masqué : aria-label ajouté.

Dernier Lighthouse disponible : {'performance': 91, 'accessibility': 100}. Vérification clavier et responsive aux largeurs 390, 768, 1366, 1920 et 2560. Inspection native Chrome des huit espaces, palette et opacité des masques. Les pages réelles affichant des images médicales n’ont pas été capturées pour la recette partageable ; les captures sont synthétiques.

Les tests automatiques et une inspection technique ne sont pas un audit complet WCAG. Pas de certification AA, test NVDA/JAWS, validation d’un lecteur d’écran, déficience visuelle réelle ou test utilisateur avec volontaires revendiqué. La totalité des nœuds du grand graphe n’est pas dessinée en 2D ; recherche et inspection textuelle permettent d’en isoler. L’équipe doit encore valider les usages et les textes.
