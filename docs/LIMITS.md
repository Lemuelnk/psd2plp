# Limites connues

## Ce qui marche

- Positions / tailles / rotations des calques
- Couleurs de texte (y compris par run)
- Contenu texte (retour chariot converti en \n)
- Shapes rasterisés en PNG
- Color overlay
- Skip adjustment layers
- Rasterisation des groupes à blend modes complexes
- Thumb réel (composite global)
- Polices du PSD embarquées quand leur fichier est trouvé localement (nom PostScript → fichier)
- Placement des textes mesuré dans PixelLab (taille, ancrage gauche, centre ou droite, rotation, interlettrage, interligne), à environ 2 px
- Capitales (attribut Photoshop) appliquées
- Calques image recadrés par leur masque raster

## Ce qui ne marche pas / partiellement

### Polices
Les polices du PSD sont embarquées dans res/ quand leur fichier est trouvé :
le nom PostScript du PSD (Rubik-Bold, PlusJakartaSans-Bold…) est résolu vers un
fichier TTF/OTF local (pixelLab/fonts, fonts_old_backup, data/fonts/downloaded,
data/fonts/custom, subset lnk-brand ; variable PSD2PLP_FONT_DIRS).

Une police introuvable donne le rendu par défaut de PixelLab, sans avertissement
dans le PLP : `scripts/psd_fonts.py` liste les polices manquantes et
`scripts/fetch_psd_fonts.py` les télécharge (Google Fonts, ou instance d'une
police variable avec fonttools). Une police qui n'existe qu'en fichier variable
n'est pas résolue par son nom.

### Drop shadow / stroke
psd/effects.py sait les lire, mais le writer.py ne les écrit pas encore
dans les clés shapeShadowEnabled / shapeStrokeEnabled / etc.

### Vraies formes vectorielles (partiel)
Côté PSD : toutes les ShapeLayer sont rasterisées en PNG.
Côté SVG : les primitives <rect>, <circle>, <ellipse>, <polygon 3pts>
sont mappées vers des formes NATIVES PixelLab (shapeImageShapeType=5,
qUDmYrz décodé). Les paths complexes restent en raster.

Décodage qUDmYrz : voir DECISIONS.md 2026-11-09.

### Groupes PixelLab
La hiérarchie des groupes PSD est aplatie. PixelLab ne semble pas avoir
de groupes dans objectsBundle — à vérifier.

### SmartObjects placeholder
Les SmartObjects « Place Photo Here » sont exportés comme image (le visuel de
remplacement du PSD), recadrée par leur masque raster. L'utilisateur la remplace
dans PixelLab. Dans l'application, seul le masque raster des calques image est
appliqué ; les masques de groupe et les masques vectoriels ne le sont pas.

### Effets 3D, emboss, gradients multiples
Pas d'équivalent PixelLab ou pas implémentés. Ignorés.

### Blend modes
Un groupe avec blend modes non-NORMAL est composé à plat. Les calques
individuels avec blend_mode différent sont appliqués par-dessus sans
modulation (équivalent à NORMAL).

### SVG ↔ PLP
SVG → PLP est disponible (CLI `psd2plp convert` et application) : primitives
natives, textes et paths complexes rastérisés. L'aperçu PLP → SVG de
l'application n'est pas identique au rendu PixelLab (modèle de texte différent) :
la référence est toujours PixelLab.

### Placement des textes : limites
- Seul le premier style (police, taille, couleur) d'un texte est placé avec la
  vraie police ; les textes à styles multiples sont approchés.
- Les paragraphes en boîte fixe gardent l'ancienne géométrie (approchée).
- Le moteur Python mesure les largeurs sans crénage : environ 2 à 4 % de trop
  (l'application, qui mesure dans le navigateur, est plus précise).
- Gras artificiel, crénage automatique et échelles horizontale et verticale de
  Photoshop ne sont pas appliqués (écarts de 2 à 4 % sur la largeur).
- Rotation « cuite dans les pixels » (textes inclinés dont la matrice est
  neutre, par exemple Post-04) : détectée dans l'application, pas encore dans le
  moteur Python.
- `textBold` et `textItalic` existent dans PixelLab par intervalle, comme la
  couleur ; ils ne sont pas écrits.

### Génération par prompt / spec (`generate_plp`)
- `raw_properties` et `raw_root_properties` sont ignorés (avertissement dans la réponse).
- Famille non téléchargée : erreur explicite. Fichier Montserrat/OpenSans absent du subset lnk-brand : le texte sort sans police embarquée (police par défaut de PixelLab) avec un avertissement.
- Un texte n'utilise qu'une police (pas de mélange par intervalles).
- Pas de calcul de retour à la ligne côté générateur : utiliser `\n`.
- Rendu dans PixelLab vérifié (polices embarquées, alignement, rotation) ; persistance après enregistrement et réouverture encore à tester.

## Bugs / points ouverts

- Thumb via composite() peut échouer sur des PSD avec ressources
  inconnues (warning "Unknown image resource 1092"). Fallback gris.
- Les PSD avec beaucoup de calques très imbriqués peuvent produire des
  timings de conversion longs (> 30s).
