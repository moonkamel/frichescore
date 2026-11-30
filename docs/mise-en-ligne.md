# Mise en ligne : état des vérifications et ce qui reste à faire

*30 novembre 2026.*

## 1. Ce qui a été vérifié

| Domaine | Vérification | Résultat |
|---|---|---|
| Tests automatiques | 172 tests (moteur de score, API, comptes et rôles, isolation entre organismes, imports, IA, mise à jour quotidienne, sécurité) | ✅ tous verts |
| Parcours complet | Les 10 onglets, la fiche, les études, l'aide, le panneau de fraîcheur, le site public, les guides, en navigateur réel | ✅ aucune erreur JavaScript, aucune requête en échec |
| Accessibilité | axe-core, WCAG 2 A et AA, sur tous les écrans | ✅ 0 violation (contre 7 à 73 par écran avant) |
| Mobile | 390 px de large : site public et application | ✅ aucun débordement horizontal |
| Montée en charge | 5 257 friches | ✅ classement : 6 s à chaud (20 s avant), études prioritaires : 4 s (40 s avant), contre-analyse : 4 s (12 s avant), rapport PDF : 8 s (29 s avant), fiche : 15 ms |
| Sécurité HTTP | En-têtes (CSP, HSTS, X-Frame-Options, nosniff), contrôle d'origine sur les écritures, taille maximale des requêtes, erreurs masquées en production | ✅ |
| Dépendances | pip-audit | ✅ aucune vulnérabilité connue |
| Conteneur | Utilisateur non-root, sonde de santé `/api/sante` | ✅ |
| Données | Mise à jour obligatoire chaque jour à 2 h avec rattrapage, sauvegarde quotidienne avec rotation sur 14 jours | ✅ |
| IA | Note d'analyse : montants arrondis, niveaux de friction recalibrés, chiffres vérifiés contre le dossier, aucun nom de personne physique | ✅ |

## 2. Avant d'ouvrir à un premier client (indispensable)

1. **Hébergement en France** (OVHcloud, Scaleway ou Outscale) : machine de 4 vCPU et 8 Go de mémoire. Docker Compose,
   avec un reverse proxy HTTPS devant (Caddy, plus simple car le certificat est automatique ; sinon Traefik).
2. **Variables d'environnement** : `FRICHESCORE_AUTH=1`, `FRICHESCORE_COOKIE_SECURE=1`, `TZ=Europe/Paris`. La clé
   Anthropic va dans `.env` (jamais dans Git).
3. **Premier compte** : `docker compose exec frichescore python -m app.auth creer-admin`, puis un organisme par client.
4. **Sauvegardes hors machine** : les sauvegardes quotidiennes sont sur le même disque. Il faut en copier une chaque
   nuit vers un stockage objet (rclone vers OVH Object Storage ou Scaleway, chiffré).
5. **Supervision** : surveillance externe de `/api/sante` (UptimeRobot ou Better Stack, gratuit) avec alerte par SMS.
   Vérifier aussi chaque matin la pastille de fraîcheur pendant le premier mois.
6. **Mentions légales** : compléter les champs « [À compléter] » de `site/mentions-legales.html` (raison sociale,
   SIREN, adresse, directeur de la publication, hébergeur).
7. **RGPD** : registre des traitements (comptes utilisateurs, prospection, journal de connexion). Ajouter à
   l'offre un accord de traitement des données (DPA) pour les clients. Faire figurer Anthropic comme sous-traitant pour
   les fonctions IA, en signalant que les documents ne sont envoyés qu'avec consentement explicite.
8. **Conditions générales** : CGU et conditions de vente, avec limitation de responsabilité. Le score est une aide à
   la décision, les données publiques sont fournies en l'état et leurs sources sont citées.
9. **Premier passage de la mise à jour nocturne** sur les départements des premiers clients, la veille de la
   démonstration. Compter plusieurs heures pour un département entier la première nuit.

## 3. Dans les trois mois (recommandé)

- **PostgreSQL à la place de SQLite** dès 5 à 10 organismes actifs ou 2 serveurs : SQLite reste très bien pour un seul
  serveur.
- **Authentification renforcée** : double facteur pour les administrateurs, puis connexion unique (SSO) pour les
  grands comptes (EPF, métropoles).
- **Journal d'audit** consultable par l'administrateur de l'organisme (qui a modifié quel paramètre, quelle saisie
  terrain).
- **Test de restauration** d'une sauvegarde, une fois par mois, chronométré.
- **Test d'intrusion** léger avant le premier contrat public significatif (souvent demandé dans les marchés).

## 4. Fonctionnalités proposées pour la suite

Classées par impact commercial attendu sur les EPF et les aménageurs.

1. **Pré-diagnostic territorial en un clic.** Saisir un département ou un EPCI, et l'outil importe les friches
   Cartofriches, enrichit les données et produit le rapport PDF. C'est l'arme de prospection décrite dans
   [`prospection.md`](prospection.md). C'est aussi une offre d'appel facturable (diagnostic ponctuel).
2. **Vues enregistrées et partagées dans l'organisme** (« Logement 59 – comité de mars »), avec historique : le comité
   suivant compare automatiquement avec le précédent.
3. **Alertes par e-mail** : un résumé hebdomadaire des nouvelles friches, des scores qui ont bougé et des signaux
   BODACC sur le périmètre de l'utilisateur. Les données existent déjà dans le journal de mise à jour.
4. **Import des références cadastrales par CSV** et recherche du nom d'entreprise (la recherche par parcelle et par
   SIREN fonctionne déjà pour les friches Cartofriches).
5. **Export vers les SIG** (GeoJSON et GeoPackage) : les équipes des EPF travaillent sous QGIS et attendent ce format.
6. **Calibration sur les opérations du client** : il saisit les coûts réels de 10 opérations passées, et l'outil
   recale les coûts unitaires. Cela rend le chiffrage propre à chaque client.
7. **Visite guidée de première connexion** (trois étapes), puis palette de commandes (Ctrl + K) pour les experts.
