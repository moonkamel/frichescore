# Prospection par e-mail : stratégie et 50 premiers comptes

*Rédigé le 30 novembre 2026. La liste détaillée est dans [`prospects.csv`](prospects.csv) (ouvrable dans Excel).*

## 1. Le principe : apporter la preuve avant de demander un rendez-vous

Un directeur d'EPF reçoit chaque semaine des offres de logiciels. Il ne répond pas à « découvrez notre solution ». Il
répond à quelqu'un qui connaît déjà son territoire.

**L'accroche : un pré-diagnostic gratuit de son propre territoire, préparé avant le premier contact.** Pour chaque
compte, FricheScore importe les friches Cartofriches de son périmètre, les classe, puis produit le rapport de
pré-cadrage PDF. Le premier message ne présente pas le produit : il annonce un résultat (« sur vos 214 friches
recensées, 9 cumulent bilan positif, faible friction et données fiables ; la n° 1 est à Hayange »). Le rapport est
proposé en pièce jointe ou en rendez-vous de 20 minutes.

Pourquoi cela marche :
- le prospect voit son territoire, pas une démo générique ;
- le chiffre est vérifiable et sourcé (Cartofriches, Géorisques, DVF) : c'est la promesse du produit ;
- l'effort est réel et visible, il distingue d'un envoi de masse.

**Coût de préparation** : environ 15 minutes par compte avec l'outil (import du périmètre, puis rapport). 50 comptes,
c'est deux jours de travail.

## 2. Le cadre légal (à respecter strictement)

- **Prospection B2B par e-mail** : pas de consentement préalable exigé, à trois conditions. Le message doit concerner
  la fonction du destinataire. Celui-ci doit être informé de l'utilisation de son adresse. Il doit pouvoir s'opposer
  simplement et gratuitement : un lien ou une réponse « STOP » dans chaque message. Références : [CNIL — la prospection
  commerciale par courrier électronique](https://www.cnil.fr/la-prospection-commerciale-par-courrier-electronique) et
  [CNIL — communications électroniques aux prospects et clients](https://www.cnil.fr/fr/communication-electronique-quelles-regles).
- **Agents publics** : même régime. Écrire à une adresse professionnelle, sur un sujet qui relève de leur mission.
- **Sources des adresses** : uniquement publiques et professionnelles (organigramme publié sur le site, adresse
  générique de contact, profil professionnel public). Jamais d'adresse personnelle, jamais de fichier acheté sans
  garantie d'origine.
- **Registre RGPD** : consigner le traitement « prospection » (finalité, base légale « intérêt légitime », durée de
  conservation : 3 ans après le dernier contact), et noter immédiatement chaque opposition.
- **Identification de l'expéditeur** : nom, société, adresse postale dans la signature. Envoi depuis le domaine de
  l'entreprise, avec SPF, DKIM et DMARC configurés.
- **Achats publics** : un abonnement annuel en dessous du seuil de dispense de procédure en vigueur peut faire l'objet
  d'un achat direct sur devis (vérifier le seuil à la date de la proposition). Au-delà, l'acheteur consulte : proposer
  alors un pilote de 3 mois sous le seuil.

## 3. La séquence (3 messages, 12 jours, puis on s'arrête)

Règles d'écriture : 120 mots maximum, aucune image, un seul lien, une seule question. Vouvoiement. Pas de « solution
innovante », pas de superlatif : des chiffres de leur territoire.

### J0 — Le résultat

**Objet** : `{Territoire} : 9 friches sur 214 sortent du lot`

> Madame, Monsieur,
>
> J'ai passé les {N} friches recensées par Cartofriches sur {territoire} au crible de FricheScore, un outil de
> priorisation que nous développons pour les acteurs du foncier.
>
> {k} sites cumulent un bilan aménageur positif, une friction réglementaire faible et des données fiables. Le premier
> est {nom du site} à {commune} ({score}/100). Le plus risqué de la liste haute est {site}, pour une pollution BASOL
> non diagnostiquée.
>
> Chaque chiffre cite sa source (Géorisques, DVF, PLU) et sa date. Le rapport de 6 pages est prêt : voulez-vous que je
> vous l'envoie ?
>
> {Signature : nom, fonction, société, adresse, téléphone}
> *Vous recevez ce message en raison de vos fonctions. Pour ne plus être contacté, répondez « STOP ».*

### J+4 — L'angle propre à sa fonction (un seul, choisi dans la colonne « angle » du fichier)

**Objet** : `Re: {Territoire} : 9 friches sur 214 sortent du lot`

> Un point que j'aurais dû mentionner : {angle}. Par exemple, sur {site}, un diagnostic historique des sols (3 à 8 k€)
> a 55 % de chances de faire entrer le site dans votre top 10 ; c'est l'étude à lancer en premier sur votre
> territoire.
>
> Le rapport est toujours disponible si cela vous est utile.

### J+12 — La sortie élégante

**Objet** : `Je clos le dossier {territoire}`

> Je ne veux pas encombrer votre messagerie : c'est mon dernier message. Si la priorisation de vos friches devient un
> sujet (révision du PLUi, programme pluriannuel d'intervention, appel à projets Fonds Vert), le rapport sur
> {territoire} reste à votre disposition. Une réponse « plus tard » suffit pour que je revienne vers vous au moment
> que vous indiquerez.

### Après une réponse positive

1. Envoi du rapport PDF dans l'heure.
2. Rendez-vous de 20 minutes en visioconférence : leur territoire à l'écran, en direct dans l'outil. On demande au
   prospect de choisir une friche qu'il connaît bien, pour éprouver la justesse du score.
3. Proposition de pilote de 3 mois sur un département, avec un objectif écrit : préparer la short-list d'un comité
   d'engagement réel.

## 4. Le calendrier

| Semaine | Action | Comptes |
|---|---|---|
| S1 | Préparer les rapports, vérifier chaque destinataire sur l'organigramme publié | vague 1 (12) |
| S2 | Envoi vague 1 (mardi ou jeudi, 8 h 30) | vague 1 |
| S3 | Envoi vague 2 ; relances vague 1 | vague 2 (19) |
| S4 | Envoi vague 3 ; relances vague 2 | vague 3 (19) |
| S5-S6 | Rendez-vous, pilotes, retour d'expérience pour ajuster l'accroche | — |

**Ce qu'on mesure** : taux de réponse (objectif > 15 %, réaliste avec un pré-diagnostic personnalisé), rendez-vous
obtenus (objectif 8), pilotes signés (objectif 3).

Pourquoi des vagues : la vague 1 réunit les comptes les plus mûrs (forte densité de friches, mission explicite de
recyclage foncier). Si l'accroche ne prend pas, on la corrige avant d'épuiser les 38 autres comptes.

## 5. Les 50 comptes

Méthode de sélection : un acteur qui **achète** (budget d'études, mission foncière), qui **décide** sur des friches
(acquisition, aménagement, implantation), et dont le **territoire contient beaucoup de friches recensées**.
Les interlocuteurs sont désignés par leur **fonction**, jamais par un nom : il faut les identifier un par un sur
l'organigramme publié par chaque organisme au moment de l'envoi, ce qui garantit une information à jour et une
source publique.

| Segment | Nb | Pourquoi ils achètent | Interlocuteur cible |
|---|---|---|---|
| EPF d'État | 10 | Mission légale de recyclage foncier, programmes pluriannuels, comités d'engagement à justifier | Directeur·rice des études et de la stratégie foncière ; responsable du pôle friches |
| EPF locaux | 10 | Mêmes missions, équipes plus petites : l'outil remplace une partie du travail d'études | Directeur·rice ; chargé·e de mission études |
| EPA et aménageurs publics | 10 | Choix de sites, bilans d'aménagement, dépollution | Directeur·rice du développement ; responsable études préalables |
| Métropoles et intercommunalités | 8 | ZAN, PLUi, observatoire du foncier | Responsable de la stratégie foncière ; service urbanisme ou observatoire |
| Opérateurs privés (aménageurs de friches, logistique, photovoltaïque) | 12 | Recherche de sites, rapidité, risque de dépollution | Directeur·rice du développement foncier ; responsable prospection foncière |

Le tableau complet, avec l'angle de chaque compte et sa vague, est dans [`prospects.csv`](prospects.csv).

## 6. Ce qui ne doit jamais arriver

- Un chiffre faux dans le premier message. Chaque pré-diagnostic est relu avant envoi : le prospect connaît son
  territoire mieux que nous.
- Un envoi à une adresse devinée (prenom.nom@…) sans source publique.
- Une relance après un « STOP » ou un « non merci ».
- Une pièce jointe non sollicitée dans le premier message : on propose le rapport, on ne l'impose pas.
