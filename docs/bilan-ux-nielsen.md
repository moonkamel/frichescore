# Bilan UX de FricheScore — heuristiques de Nielsen et parcours d'un utilisateur expert

*Audit du 30 novembre 2026, réalisé sur l'application en conditions réelles (navigateur Chromium, 1440 × 900 et
390 × 844, données de démonstration, 257 friches), avec audit automatique d'accessibilité (axe-core, WCAG 2 A et AA).*

## 1. Le profil retenu

**Claire, chargée d'études foncières dans un établissement public foncier.** Elle connaît par cœur Cartofriches,
Géorisques, DVF, les PLU(i) et les règles du ZAN. Elle utilise des SIG et des tableurs tous les jours. Ce qu'elle attend
d'un outil : aller vite, ne jamais douter d'un chiffre, pouvoir défendre chaque choix devant un comité d'engagement.
Ce qu'elle ne pardonne pas : un chiffre sans source, une manipulation qui fait perdre son travail, un clic de trop sur
une tâche répétée.

## 2. Son parcours : trouve-t-elle tout, et facilement ?

| # | Ce qu'elle veut faire | Où elle le trouve | Effort | Verdict |
|---|---|---|---|---|
| 1 | Restreindre à son département | Panneau gauche, « 1 · Périmètre » | 2 clics | ✅ Évident |
| 2 | Les 10 meilleures friches pour du logement | Pastille « Logement » au-dessus du classement | 1 clic | ✅ Immédiat |
| 3 | Comprendre pourquoi un site a 79/100 | Clic sur la ligne : les 3 facteurs principaux, puis les 5 dimensions détaillées, chaque contribution chiffrée | 1 clic | ✅ Point fort |
| 4 | Savoir d'où vient un chiffre | Fiche → « Fiche de vie » : source, date et confiance de chaque indicateur | 1 clic + défilement | ✅ Point fort |
| 5 | Pondérer selon sa politique | Profils prêts à l'emploi ou curseurs, recalcul instantané | 1 clic | ✅ |
| 6 | Vérifier que la short-list tient | Onglet « Contre-analyse » : hypothèses pessimistes, Monte-Carlo | 2 clics | ⚠️ Le nom de l'onglet ne dit pas « robustesse » ; infobulle et glossaire ajoutés |
| 7 | Savoir quelle étude lancer en premier | Contre-analyse → sommaire en tête d'onglet, lien mis en avant | 2 clics | ✅ **Corrigé** (elle était sous le pli, sans repère) |
| 8 | Comparer deux friches | Cocher deux lignes (barre d'actions) ou fiche → « Comparer avec… » | 2 clics | ✅ |
| 9 | Saisir le résultat d'un diagnostic de sol | Fiche → « Données terrain » : le score se recalcule | 2 clics | ✅ |
| 10 | Sortir le rapport pour le comité | Bouton « Rapport PDF », toujours visible en haut | 1 clic | ✅ |
| 11 | Reprendre demain là où elle s'est arrêtée | Périmètre, usage, pondération et filtres mémorisés | 0 clic | ✅ **Corrigé** (tout était perdu au rechargement) |
| 12 | Envoyer sa vue à un collègue | Bouton « Partager » : lien qui rejoue le même périmètre, la même pondération et les mêmes filtres | 1 clic | ✅ **Ajouté** |
| 13 | Savoir si les données sont à jour | Pastille de fraîcheur en haut : statut, étapes, date de chaque source | 1 clic | ✅ **Ajouté** (aucune information avant) |
| 14 | Retrouver une friche par son nom | « / » puis saisie, dans le classement | 1 touche | ✅ |
| 15 | Retrouver une friche par sa référence cadastrale ou par le SIREN du propriétaire | Même champ de recherche (« / »), espaces ignorés | 1 touche | ✅ **Ajouté** (références cadastrales Cartofriches désormais conservées) |
| 16 | Être prévenue quand un propriétaire part en liquidation | Onglet « Signaux » + pastille de non-lus | 0 clic | ✅ |
| 17 | Importer son propre inventaire | Données → Importer un fichier CSV, avec « Vérifier sans importer » | 3 clics | ✅ Enrichissement désormais automatique |

**Conclusion du parcours.** 16 tâches sur 17 sont fluides dès la première utilisation. La réserve restante (tâche 6)
porte sur le nom d'un onglet, pas sur la fonction.

## 3. Les dix heuristiques

Note sur 5, avant puis après les corrections faites pendant l'audit.

### H1. Visibilité de l'état du système — 3 → 4,5
- ✅ Chaque calcul long affiche un état (« Calcul des scores du périmètre… », « Simulation des études… »). Les tâches de
  fond ont un badge dans l'en-tête.
- ✅ Le fil d'Ariane du classement rappelle le périmètre et l'usage actifs ; les filtres actifs sont des pastilles
  qu'on retire en un clic.
- ✅ **Ajouté :** pastille de fraîcheur des données toujours visible (à jour, à jour avec réserves, en cours, en échec,
  en retard). Le détail donne chaque étape de la mise à jour de 2 h, la date de chaque source et la dernière sauvegarde.
- ⚠️ Reste : le score n'indique pas qu'il a changé depuis la dernière visite (badge « +4 depuis hier »).

### H2. Correspondance avec le monde réel — 4 → 4,5
- ✅ Le vocabulaire est celui du métier : charge foncière, bilan aménageur, ZAN, ENAF, PPRi, BASIAS, SIS.
- ✅ **Corrigé :** les montants et surfaces s'affichaient avec un point décimal (« -0.1 et +1.7 M€ », « 0.3 ha »). Ils
  utilisent maintenant la virgule française partout.
- ⚠️ Trois noms d'onglets sont des inventions maison : « Contre-analyse », « Jumeau », « Horloge ZAN ». Chaque onglet a
  désormais une infobulle explicative et une entrée au glossaire. À tester avec de vrais utilisateurs avant de renommer.

### H3. Contrôle et liberté de l'utilisateur — 3 → 4
- ✅ Les actions destructrices (réinitialiser les paramètres, retirer un import, supprimer une fenêtre de financement)
  demandent confirmation.
- ✅ Les hypothèses de contre-expertise ne sont jamais enregistrées : on peut tout essayer sans risque.
- ✅ **Corrigé :** la vue de travail est mémorisée, et changer d'onglet ramène en haut de page (on arrivait au milieu de
  l'onglet suivant, la vue 3D coupée).
- ⚠️ Reste : pas d'annulation après suppression d'une saisie terrain (la confirmation suffit pour le lancement).

### H4. Cohérence et standards — 3 → 4
- ✅ **Corrigé :** le panneau Périmètre / Usage / Pondération restait affiché sur les onglets où il n'a aucun effet
  (Données, Paramètres, Signaux, Comptes). Cela laissait croire qu'il filtrait ces écrans. Il est maintenant masqué
  sur ces onglets.
- ✅ **Corrigé :** les dix onglets étaient sur un seul plan. Ils sont groupés en trois familles séparées visuellement :
  Analyser, Suivre, Configurer.
- ✅ Même code couleur partout (vert, ambre, rouge) pour les scores, la confiance et les statuts.

### H5. Prévention des erreurs — 4 → 4
- ✅ Import CSV : « Vérifier sans importer », rapport ligne par ligne, modèle et dictionnaire téléchargeables.
- ✅ Refus de scorer une friche sans localisation, surface ni information de pollution (« non évaluable »), plutôt
  qu'un score trompeur.
- ✅ Les paramètres modifiés sont signalés (« modifié ») et listés en annexe du rapport.
- ⚠️ Reste : les curseurs de pondération acceptent tout mettre à zéro (le moteur retombe sur des poids égaux sans le
  dire). Un message suffirait.

### H6. Reconnaître plutôt que se souvenir — 3 → 4,5
- ✅ Chaque facteur affiche son effet en points (« +5,0 Bilan aménageur positif… ») : rien à retenir.
- ✅ **Ajouté :** aide accessible par « ? » ou le bouton « ? », avec glossaire, raccourcis clavier et rappel de la
  méthode.
- ✅ **Corrigé :** le facteur déterminant s'étalait sur six lignes dans le classement. Il est limité à deux lignes, avec
  le texte complet au survol.

### H7. Flexibilité et efficacité — 3 → 4
- ✅ Raccourcis clavier experts dans le classement : « / » pour chercher, j/k ou flèches pour naviguer, Entrée pour
  ouvrir, Espace pour cocher.
- ✅ Mode dense (« Aéré / Compact »), filtres combinables, profils de pondération prêts à l'emploi.
- ✅ **Ajouté :** lien de partage de vue, vue mémorisée.
- ⚠️ Reste : pas de vues enregistrées nommées (« Logement 59 – comité de mars »), pas de palette de commandes
  (Ctrl + K) pour ouvrir n'importe quelle friche depuis n'importe quel onglet.

### H8. Esthétique et design minimaliste — 4 → 4,5
- ✅ Interface sobre, hiérarchie claire : score en anneau, profil en cinq barres, coût en fourchette.
- ✅ **Corrigé :** les boutons de mise à jour manuelle sont supprimés de l'onglet Données. Ils compliquaient l'écran
  et laissaient croire que l'utilisateur devait faire quelque chose.
- ⚠️ L'onglet Contre-analyse empile quatre outils ; il gagnerait à être découpé en sous-onglets.

### H9. Aider à reconnaître, diagnostiquer et corriger les erreurs — 4 → 4,5
- ✅ Les erreurs de connecteurs donnent le message exact, avec un diagnostic réseau. Les erreurs d'import donnent la
  ligne, la colonne et la valeur. En production, les erreurs serveur affichent une référence sans exposer de détail
  technique.
- ✅ **Ajouté :** une étape de mise à jour en échec (par exemple Géorisques indisponible) est signalée « partiel », avec
  son message, et réessayée automatiquement la nuit suivante.

### H10. Aide et documentation — 2 → 4
- ✅ **Ajouté :** aide intégrée (glossaire, raccourcis, méthode) ; infobulle sur chaque onglet.
- ✅ Onglet Données → « Méthode » et catalogue des indicateurs avec leur source.
- ✅ Guides métier publics sur le site (ZAN, dépollution, inventaire, financement).
- ⚠️ Reste : pas de visite guidée à la première connexion. Les premières minutes d'un nouveau client se passeront au
  téléphone : c'est acceptable au lancement, et cela fournit les retours terrain.

### Synthèse

| Heuristique | Avant | Après |
|---|---|---|
| H1 Visibilité de l'état | 3 | 4,5 |
| H2 Monde réel | 4 | 4,5 |
| H3 Contrôle et liberté | 3 | 4 |
| H4 Cohérence | 3 | 4 |
| H5 Prévention des erreurs | 4 | 4 |
| H6 Reconnaître plutôt que se souvenir | 3 | 4,5 |
| H7 Flexibilité | 3 | 4 |
| H8 Minimalisme | 4 | 4,5 |
| H9 Erreurs | 4 | 4,5 |
| H10 Aide | 2 | 4 |
| **Moyenne** | **3,3** | **4,3** |

## 4. Accessibilité (audit automatique axe-core, WCAG 2 A et AA)

| | Avant | Après |
|---|---|---|
| Champs de formulaire sans libellé | 5 à 21 par écran | 0 |
| Listes déroulantes sans nom | 4 à 11 par écran | 0 |
| Contrastes insuffisants | 7 à 73 par écran | 0 |
| Liste mal formée (site public) | 1 | 0 |

Vérifié sur les 10 onglets, la fiche, l'aide, le panneau de fraîcheur, le site public, les guides et les mentions
légales. Aucune erreur JavaScript ni requête en échec. Aucun débordement horizontal sur mobile.

## 5. Ce qui reste à faire, par ordre de valeur

Fait pendant l'audit : recherche par parcelle et par SIREN ; sommaire en tête de la contre-analyse, qui met en avant
« Quelle étude lancer en premier ? ».

1. **Import CSV des références cadastrales** : la recherche par parcelle fonctionne pour les friches Cartofriches ; il
   faut ajouter une colonne `references_cadastrales` au modèle CSV pour les inventaires propres. *Effort : faible.*
2. **Recherche du nom d'une entreprise** (et pas seulement de son SIREN), à partir des annonces BODACC déjà reçues.
   *Effort : faible.*
3. **Vues enregistrées nommées**, partagées au sein de l'organisme (« Logement 59 – comité de mars »). *Effort :
   moyen.*
4. **Mise en évidence des changements depuis la dernière visite** : badge sur les scores qui ont bougé, nouvelles
   friches signalées. Les données existent déjà dans le journal de mise à jour. *Effort : moyen.*
5. **Palette de commandes (Ctrl + K)** : ouvrir une friche, un onglet ou une action au clavier. *Effort : moyen.*
6. **Visite guidée de première connexion** (3 étapes : périmètre, classement, fiche). *Effort : faible.*
7. Sous-onglets dans Contre-analyse ; message quand toutes les pondérations sont à zéro ; annulation après suppression
   d'une saisie terrain.

## 6. Verdict

Un expert trouve ce dont il a besoin, et vite. Les tâches clés du métier (filtrer, classer, justifier, comparer,
documenter, sortir le rapport) se font en un ou deux clics. Chaque chiffre est sourcé et explicable, et c'est ce
qu'un professionnel du foncier regarde en premier. Les principaux défauts de l'audit (travail perdu au rechargement,
aucune information sur la fraîcheur des données, panneau trompeur, aide absente, accessibilité) sont corrigés. Ce qui
reste relève du confort.
