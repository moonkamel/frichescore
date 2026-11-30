"""Génère les pages guides statiques (site/guides/*.html) à partir du contenu ci-dessous.

Usage : python scripts/construire_guides.py
Chaque guide porte sa date de mise à jour : à revoir quand la réglementation ou les appels à projets changent.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "site" / "guides"
MAJ = "2026-11-29"
MAJ_TXT = "29 novembre 2026"

GUIDES = [
    {
        "slug": "basias-basol-casias-sis",
        "titre": "BASIAS, CASIAS, BASOL, SIS : lire les bases de pollution d'une friche",
        "h1": "BASIAS, CASIAS, BASOL, SIS : comment lire les bases de pollution d'une friche",
        "description": "Différences entre BASIAS (devenue CASIAS), BASOL, les secteurs d'information sur les sols (SIS) et les ICPE, ce qu'elles prouvent ou non sur la pollution d'une friche, et comment les consulter sur Géorisques.",
        "chapo": "Avant de chiffrer une dépollution, il faut savoir ce que disent les bases publiques — et ce qu'elles ne disent pas. Une friche inscrite dans CASIAS n'est pas forcément polluée ; une friche absente de toutes les bases ne l'est pas forcément moins.",
        "corps": """
<h2>Quatre inventaires, quatre niveaux d'information</h2>
<p>Les données publiques sur la pollution des sols sont réparties dans plusieurs inventaires de l'État, tous consultables sur le portail <a href="https://www.georisques.gouv.fr/" rel="noopener">Géorisques</a>. Ils ne répondent pas à la même question.</p>
<table>
<thead><tr><th>Base</th><th>Ce qu'elle recense</th><th>Ce qu'elle indique sur la pollution</th></tr></thead>
<tbody>
<tr><td><b>CASIAS</b> (ex-BASIAS)</td><td>Anciens sites industriels et activités de service : garages, stations-service, ateliers, usines…</td><td>Une activité <em>potentiellement</em> polluante a existé. L'inscription ne prouve pas une pollution.</td></tr>
<tr><td><b>BASOL</b></td><td>Sites et sols pollués ou potentiellement pollués appelant une action des pouvoirs publics, à titre préventif ou curatif.</td><td>Une pollution est avérée ou fortement suspectée ; des études ou travaux ont été prescrits par le préfet.</td></tr>
<tr><td><b>SIS</b></td><td>Secteurs d'information sur les sols (article L. 125-6 du code de l'environnement) : terrains où une pollution connue justifie des études avant tout changement d'usage.</td><td>Pollution connue ; obligations d'information et d'études pour construire.</td></tr>
<tr><td><b>ICPE</b></td><td>Installations classées pour la protection de l'environnement, en activité ou à l'arrêt.</td><td>Signal indirect ; une installation en cessation d'activité doit remettre le site en état selon l'usage prévu.</td></tr>
</tbody></table>

<h2>CASIAS, l'ex-BASIAS : un historique, pas un diagnostic</h2>
<p>BASIAS, l'inventaire historique des anciens sites industriels et activités de service, est devenu <b>CASIAS</b> (carte des anciens sites industriels et activités de services). C'est la base la plus fournie, et la plus mal comprise : elle recense des <em>activités</em>, souvent anciennes, géolocalisées parfois approximativement. Une ancienne teinturerie ou un dépôt de carburant laisse présumer certains polluants ; rien de plus tant qu'aucune étude n'a été faite.</p>
<p>Deux pièges fréquents : prendre une inscription CASIAS pour une pollution avérée (et écarter à tort un site), ou au contraire attribuer à une petite parcelle toutes les fiches CASIAS du quartier parce que la recherche a été faite dans un rayon trop large.</p>

<h2>BASOL : la pollution avérée ou fortement suspectée</h2>
<p>Un site BASOL a fait l'objet d'une action de l'administration : diagnostic prescrit, surveillance des eaux souterraines, travaux, restrictions d'usage. C'est le signal le plus lourd pour le budget d'une reconversion : le coût de dépollution dépend alors surtout des milieux touchés (sols seuls, ou sols et eaux souterraines) et de l'usage futur, plus exigeant pour du logement ou une école que pour de l'activité.</p>

<h2>Les SIS : des obligations à anticiper</h2>
<p>Les secteurs d'information sur les sols, créés par la loi ALUR, sont arrêtés par le préfet et annexés aux documents d'urbanisme. Ils emportent une information obligatoire des acquéreurs et des locataires et, pour un projet de construction ou de lotissement, la réalisation d'une étude de sols et la prise en compte de ses conclusions dans la conception du projet. À intégrer dès le pré-bilan : délai et coût d'études supplémentaires.</p>

<h2>ICPE : la cessation d'activité, un moment clé</h2>
<p>Quand une installation classée cesse son activité, l'exploitant doit mettre le site en sécurité puis le remettre en état pour un usage déterminé. Pour un aménageur, c'est à la fois un signal d'opportunité (le site va se libérer) et un point de vigilance : l'usage retenu pour la remise en état n'est pas forcément celui de votre projet.</p>

<h2>Comment s'en servir pour prioriser des friches</h2>
<ol>
<li><b>Interroger les quatre bases pour chaque friche</b>, dans un rayon adapté à la taille du site plutôt qu'un rayon fixe.</li>
<li><b>Retenir le signal le plus grave</b> : diagnostic de terrain &gt; BASOL ou SIS &gt; ICPE &gt; CASIAS &gt; aucun signal.</li>
<li><b>Moduler par l'usage visé</b> : la même pollution coûte davantage pour du logement que pour de la logistique.</li>
<li><b>Raisonner en fourchettes</b>, larges tant qu'aucun diagnostic n'existe, et dater chaque information : une fiche CASIAS de 1995 ne vaut pas un diagnostic de 2024.</li>
<li><b>Décider quelle étude lancer</b> : une étude historique et documentaire coûte peu et lève souvent l'essentiel de l'incertitude sur un site CASIAS ; un site BASOL appelle un vrai diagnostic.</li>
</ol>
<div class="encart"><b>Dans FricheScore</b> — les bases CASIAS, BASOL, SIS et ICPE sont interrogées automatiquement pour chaque friche, dans un rayon proportionné à sa surface. Le coût de dépollution est estimé en fourchette selon le signal le plus grave et l'usage, chaque valeur affiche sa source et sa date, et l'outil indique quelles études ont le plus de chances de changer votre classement.</div>
""",
        "faq": [
            ("BASIAS et CASIAS, est-ce la même chose ?", "Oui : BASIAS, l'inventaire historique des anciens sites industriels et activités de service, a été remplacé par CASIAS, la carte des anciens sites industriels et activités de services, consultable sur Géorisques."),
            ("Un site inscrit dans CASIAS est-il pollué ?", "Pas nécessairement. CASIAS recense des activités passées susceptibles d'avoir pollué les sols ; seule une étude (historique, puis diagnostic de sol) permet de conclure."),
            ("Quelle différence entre BASOL et SIS ?", "BASOL recense les sites pollués ou potentiellement pollués appelant une action des pouvoirs publics. Les SIS sont des secteurs arrêtés par le préfet où la pollution connue impose information des acquéreurs et études de sols avant construction."),
        ],
        "sources": [("Géorisques — pollution des sols", "https://www.georisques.gouv.fr/"),
                    ("Rapport du 120e congrès des notaires — CASIAS", "https://www.rapport-congresdesnotaires.fr/2024-rapport-du-120e-congres/la-carte-des-anciens-sites-industriels-et-activites-de-services-casias"),
                    ("Rapport du 120e congrès des notaires — BASOL", "https://www.rapport-congresdesnotaires.fr/2024-rapport-du-120e-congres/la-base-de-donnees-des-sites-et-sols-pollues-ou-potentiellement-pollues-basol"),
                    ("Plaquette SIS (Géorisques)", "https://www.georisques.gouv.fr/sites/default/files/Plaquette%20SIS%202018%20V4.pdf")],
    },
    {
        "slug": "loi-zan-friches",
        "titre": "Loi ZAN : ce que la trajectoire change pour vos friches",
        "h1": "Loi ZAN : ce que le zéro artificialisation nette change pour vos friches",
        "description": "Zéro artificialisation nette : objectifs de la loi Climat et Résilience, assouplissements de la loi du 20 juillet 2023, échéances pour les SCoT et PLU, état des débats en 2026, et pourquoi les friches deviennent le premier gisement foncier.",
        "chapo": "Le ZAN ne dit pas seulement « construire moins » : il dit « construire là où le sol est déjà artificialisé ». Pour les aménageurs et les collectivités, les friches passent du statut de problème à celui de réserve foncière prioritaire.",
        "corps": """
<h2>Ce que prévoit la loi</h2>
<p>La loi Climat et Résilience du 22 août 2021 fixe un objectif de <b>zéro artificialisation nette des sols en 2050</b>. Pour la première décennie, de 2021 à 2031, la consommation d'espaces naturels, agricoles et forestiers (ENAF) doit être divisée par deux par rapport à la décennie précédente (2011-2021). Après 2031, c'est l'artificialisation nette elle-même qui est mesurée : toute nouvelle surface artificialisée devra être compensée par une surface « désartificialisée ».</p>

<h2>La loi du 20 juillet 2023 : des ajustements</h2>
<ul>
<li><b>Garantie communale</b> : une surface minimale de consommation d'un hectare jusqu'en 2031 pour les communes couvertes par un document d'urbanisme, mutualisable à l'échelle intercommunale.</li>
<li><b>Projets d'envergure nationale ou européenne</b> : décomptés à l'échelle nationale (enveloppe forfaitaire de 12 500 ha) et non sur l'enveloppe des territoires.</li>
<li><b>Calendrier d'intégration</b> de la trajectoire dans les documents de planification : SRADDET au 22 novembre 2024, <b>SCoT au 22 février 2027</b>, <b>PLU(i) et cartes communales au 22 février 2028</b>.</li>
</ul>

<h2>Où en est-on fin 2026 ?</h2>
<p>Le ZAN reste discuté. Plusieurs textes visant à l'assouplir ont été débattus en 2025 et 2026, dont la proposition de loi « TRACE », adoptée au Sénat en première lecture en mars 2025. À la date de mise à jour de ce guide, le cadre applicable reste celui des lois de 2021 et 2023 : les échéances des SCoT (2027) et des PLU (2028) structurent déjà les choix fonciers des collectivités. Vérifiez l'état des textes sur les sites de l'Assemblée nationale et du Sénat avant toute décision.</p>

<h2>Pourquoi les friches deviennent prioritaires</h2>
<p>Reconstruire sur une friche — un terrain déjà artificialisé — ne consomme pas d'espace naturel, agricole ou forestier. Chaque logement, entrepôt ou équipement installé sur une friche préserve donc l'enveloppe de consommation de la collectivité. Et la renaturation d'une friche peut, après 2031, contribuer à compenser une artificialisation ailleurs.</p>
<p>Le revers : une friche coûte plus cher et prend plus de temps qu'un terrain nu. Dépollution, démolition, désamiantage, multipropriété, zones humides, servitudes, modification du PLU… La difficulté n'est plus de trouver des friches — l'inventaire national du Cerema en recense plus de 20 000 — mais de savoir <b>lesquelles traiter d'abord</b>.</p>

<h2>Quatre questions à se poser pour chaque friche</h2>
<ol>
<li><b>Quel usage ?</b> Logement, activité, équipement, photovoltaïque, renaturation : la même friche n'a pas le même potentiel ni le même coût selon l'usage.</li>
<li><b>Quel coût de remise en état ?</b> En fourchette, avec le signal de pollution le plus grave et l'état du bâti.</li>
<li><b>Quel délai ?</b> Procédures d'urbanisme, études environnementales, zones humides, PPRi : un site bloqué cinq ans ne sert pas l'échéance 2031.</li>
<li><b>Quelle fiabilité ?</b> Un bon score construit sur des données anciennes ou manquantes doit être vérifié avant d'engager des études lourdes.</li>
</ol>
<div class="encart"><b>Dans FricheScore</b> — l'horloge ZAN croise les échéances réglementaires avec le délai estimé de chaque friche de votre short-list : vous voyez quels sites peuvent réellement compter dans la trajectoire 2031, et lesquels relèvent du long terme.</div>
""",
        "faq": [
            ("Que signifie ZAN ?", "Zéro artificialisation nette : objectif fixé par la loi Climat et Résilience de 2021 pour 2050, avec une division par deux de la consommation d'espaces naturels, agricoles et forestiers entre 2021 et 2031 par rapport à 2011-2021."),
            ("Construire sur une friche consomme-t-il de l'espace au sens du ZAN ?", "Non : une friche est déjà artificialisée. Y reconstruire ne consomme pas d'espace naturel, agricole ou forestier, ce qui en fait un gisement foncier prioritaire."),
            ("Quand les PLU doivent-ils intégrer la trajectoire ZAN ?", "Selon la loi du 20 juillet 2023, les SCoT doivent l'intégrer avant le 22 février 2027 et les PLU(i) et cartes communales avant le 22 février 2028."),
        ],
        "sources": [("Vie publique — loi du 20 juillet 2023", "https://www.vie-publique.fr/loi/288650-loi-20-juillet-2023-accompagnement-elus-contre-artificialisation-sols"),
                    ("Banque des Territoires — ce que contient la loi de 2023", "https://www.banquedesterritoires.fr/mise-en-oeuvre-du-zero-artificialisation-nette-ce-que-contient-la-nouvelle-loi"),
                    ("Ministère de la Transition écologique — proposition de loi TRACE", "https://www.ecologie.gouv.fr/presse/proposition-loi-trace-maintenir-assouplir"),
                    ("Portail de l'artificialisation des sols", "https://artificialisation.developpement-durable.gouv.fr/")],
    },
    {
        "slug": "friche-industrielle",
        "titre": "Friche industrielle : définition, inventaire et étapes de reconversion",
        "h1": "Friche industrielle : définition, inventaire et étapes de reconversion",
        "description": "Qu'est-ce qu'une friche industrielle au sens du code de l'urbanisme, combien en compte la France, quelles sont les étapes et les coûts d'une reconversion, et comment choisir les sites à traiter en premier.",
        "chapo": "Une friche industrielle est un terrain qui a perdu son usage et ne peut être réutilisé sans travaux. C'est aussi, avec le ZAN, l'un des rares gisements fonciers encore disponibles en ville.",
        "corps": """
<h2>Définition</h2>
<p>Depuis la loi Climat et Résilience, le code de l'urbanisme (article L. 111-26) définit la friche comme <b>tout bien ou droit immobilier, bâti ou non bâti, inutilisé et dont l'état, la configuration ou l'occupation totale ou partielle ne permet pas un réemploi sans un aménagement ou des travaux préalables</b>. La friche industrielle en est le cas le plus connu : ancienne usine, entrepôt, site de production, souvent marqué par une pollution des sols et un bâti à démolir.</p>
<p>On parle aussi de friches commerciales (zones commerciales vacantes), urbaines (îlots dégradés, bureaux vides), ferroviaires, militaires ou hospitalières.</p>

<h2>Combien de friches en France ?</h2>
<p>L'inventaire national <b>Cartofriches</b>, tenu par le Cerema, recense plus de 20 000 friches en 2026, à partir de données nationales et des observatoires locaux. Le portail de l'artificialisation des sols estime entre 90 000 et 150 000 hectares la surface occupée par les friches industrielles en France en 2020.</p>

<h2>Les étapes d'une reconversion</h2>
<ol>
<li><b>Repérage et pré-qualification</b> : localisation, surface, propriété, zonage du PLU, signaux de pollution, risques naturels.</li>
<li><b>Choix de l'usage</b> : logement, activité, équipement, énergie, renaturation, selon le marché local et les contraintes du site.</li>
<li><b>Études</b> : étude historique et documentaire, diagnostic de pollution, repérage amiante, diagnostic structurel, délimitation des zones humides, étude géotechnique.</li>
<li><b>Bilan d'opération</b> : charge foncière admissible, coût de remise en état, subventions mobilisables (Fonds vert, ADEME, régions), compte à rebours aménageur.</li>
<li><b>Maîtrise foncière et procédures</b> : acquisition (amiable ou par un établissement public foncier), évolution du PLU, autorisations environnementales.</li>
<li><b>Travaux</b> : démolition, désamiantage, dépollution selon un plan de gestion, viabilisation.</li>
</ol>

<h2>Ce qui fait dérailler un projet</h2>
<ul>
<li><b>La pollution découverte tard</b>, quand l'usage visé (logement, école) exige un niveau de dépollution élevé.</li>
<li><b>Le bâti</b> : amiante dans les bâtiments antérieurs à 1997, structures à démolir ou, au contraire, réhabilitables.</li>
<li><b>La propriété</b> : multipropriété, successions, liquidations.</li>
<li><b>Les contraintes réglementaires</b> : zone humide, PPRi, abords de monuments historiques, PLU à modifier.</li>
<li><b>Le marché</b> : un bilan déficitaire sans subvention mobilisable.</li>
</ul>

<h2>Choisir les friches à traiter d'abord</h2>
<p>Avec des dizaines de friches sur un même territoire, tout étudier coûte trop cher. La bonne méthode : un classement multicritère par usage, des coûts et délais en fourchettes, une mesure de la fiabilité des données — puis des études ciblées sur les sites dont le classement peut basculer.</p>
<div class="encart"><b>Dans FricheScore</b> — chaque friche reçoit un score par usage sur cinq dimensions (potentiel, coût de remise en état, friction réglementaire, attractivité économique, impact et financements), avec ses fourchettes de coûts et de délais, la source et la date de chaque donnée, et la liste des études à mener en priorité.</div>
""",
        "faq": [
            ("Quelle est la définition légale d'une friche ?", "L'article L. 111-26 du code de l'urbanisme la définit comme tout bien ou droit immobilier, bâti ou non bâti, inutilisé et dont l'état, la configuration ou l'occupation ne permet pas un réemploi sans aménagement ou travaux préalables."),
            ("Combien y a-t-il de friches en France ?", "L'inventaire national Cartofriches du Cerema recense plus de 20 000 friches en 2026. Le portail de l'artificialisation estime entre 90 000 et 150 000 hectares la surface des friches industrielles en 2020."),
            ("Combien coûte la reconversion d'une friche ?", "Le coût dépend surtout de la pollution, du bâti à démolir et de l'usage visé ; il se raisonne en fourchettes, de quelques dizaines à plusieurs centaines d'euros par mètre carré, à affiner par des études."),
        ],
        "sources": [("Vie publique — plus de 20 000 friches recensées en 2026", "https://www.vie-publique.fr/en-bref/304490-foncier-plus-de-20-000-friches-recensees-en-2026"),
                    ("Portail de l'artificialisation — enjeux d'un inventaire des friches", "https://artificialisation.developpement-durable.gouv.fr/"),
                    ("ADEME — foncier et friches", "https://agirpourlatransition.ademe.fr/collectivites/conseils/urbanisme/foncier-friches")],
    },
    {
        "slug": "cartofriches",
        "titre": "Cartofriches : bien utiliser l'inventaire national des friches",
        "h1": "Cartofriches : bien utiliser l'inventaire national des friches (et aller plus loin)",
        "description": "Ce que contient Cartofriches, l'inventaire national des friches du Cerema : statuts, sources, indices de mutabilité, contribution des observatoires locaux, limites, et comment passer de l'inventaire à la priorisation.",
        "chapo": "Cartofriches est le point de départ de toute stratégie de recyclage foncier : un inventaire national, gratuit, alimenté par l'État et les observatoires locaux. Ce n'est pas un outil de décision — et il ne prétend pas l'être.",
        "corps": """
<h2>Ce que contient Cartofriches</h2>
<p>Cartofriches, développé par le <b>Cerema</b>, recense les friches à partir de bases nationales (anciens sites industriels, appels à projets, inventaires) et des données transmises par les <b>observatoires locaux</b> (collectivités, établissements publics fonciers, agences d'urbanisme). En 2026, l'inventaire compte plus de 20 000 friches.</p>
<p>Chaque friche porte notamment :</p>
<ul>
<li>un <b>statut</b> : friche sans projet, friche avec projet, friche potentielle (à vérifier), friche reconvertie ;</li>
<li>un <b>type</b> : industrielle, commerciale, d'habitat, ferroviaire, militaire… ;</li>
<li>sa surface, sa localisation et, selon les sources, des informations sur le bâti, la propriété et les signaux de pollution ;</li>
<li>pour les friches sans projet, des <b>indices de mutabilité</b> calculés pour six usages (habitat, équipement, tertiaire, industrie, renaturation, photovoltaïque au sol).</li>
</ul>

<h2>Contribuer : les observatoires locaux</h2>
<p>Une collectivité ou un EPF peut transmettre son propre inventaire au Cerema, sous forme de fichier géographique (contour, nom, type et statut de chaque friche). C'est le meilleur moyen d'améliorer la qualité des données sur son territoire : les friches « potentielles » issues des bases nationales sont souvent à confirmer sur le terrain.</p>

<h2>Les limites à connaître</h2>
<ul>
<li><b>Hétérogénéité</b> : la richesse des fiches dépend fortement de l'existence d'un observatoire local.</li>
<li><b>Friches potentielles</b> : issues de bases nationales, elles ne sont pas toutes de vraies friches.</li>
<li><b>Pas de coûts ni de délais</b> : l'inventaire décrit les sites, il ne chiffre pas leur remise en état.</li>
<li><b>Pas de classement</b> : les indices de mutabilité évaluent chaque friche pour chaque usage, sans comparer les sites d'un territoire entre eux.</li>
</ul>

<h2>De l'inventaire à la décision</h2>
<p>Pour choisir les friches à étudier, il faut compléter Cartofriches par d'autres sources — bases de pollution de Géorisques, valeurs foncières DVF, zonage du PLU, risques naturels, données de marché — et raisonner en coûts, délais et fiabilité.</p>
<div class="encart"><b>Dans FricheScore</b> — les friches Cartofriches de votre territoire sont importées automatiquement, puis enrichies par Géorisques, DVF, le Géoportail de l'urbanisme, l'INSEE et d'autres sources publiques. Elles sont ensuite classées entre elles, avec coûts et délais en fourchettes, et mises à jour chaque nuit.</div>
""",
        "faq": [
            ("Cartofriches est-il gratuit ?", "Oui. Cartofriches est un service public du Cerema, consultable librement en ligne, et ses données sont réutilisables."),
            ("Que signifie « friche potentielle » dans Cartofriches ?", "Une friche issue de bases nationales et non encore confirmée par un observatoire local : elle doit être vérifiée sur le terrain."),
            ("Comment ajouter des friches dans Cartofriches ?", "Les observatoires locaux (collectivités, EPF, agences) transmettent un fichier géographique au Cerema ; il n'est pas possible de déclarer une friche isolée."),
        ],
        "sources": [("Cerema — documentation Cartofriches", "https://doc-datafoncier.cerema.fr/doc/export/511"),
                    ("Banque des Territoires — plus de 20 000 friches en 2026", "https://www.banquedesterritoires.fr/plus-de-20000-friches-recensees-en-2026-selon-linventaire-national-publie-par-le-cerema"),
                    ("Questions-réponses Cartofriches (2025)", "https://artificialisation.developpement-durable.gouv.fr/sites/artificialisation/files/inline-files/Cartofriches_QR_2025_02_1.pdf")],
    },
    {
        "slug": "fonds-friches-fonds-vert",
        "titre": "Fonds friches et Fonds vert : financer le recyclage foncier",
        "h1": "Fonds friches et Fonds vert : financer la reconversion d'une friche",
        "description": "Du fonds friches au Fonds vert « recyclage foncier » : qui peut en bénéficier, quelles opérations sont aidées, calendrier 2026 par région, autres financements (ADEME, régions, EPF) et comment préparer un dossier.",
        "chapo": "Une friche coûte souvent plus cher à aménager qu'un terrain nu. Les aides publiques au recyclage foncier servent précisément à combler ce déficit — à condition d'anticiper leur calendrier.",
        "corps": """
<h2>Du fonds friches au Fonds vert</h2>
<p>Créé en 2021 dans le cadre du plan de relance, le <b>fonds friches</b> a été intégré au <b>Fonds vert</b>, sous l'axe « recyclage foncier ». Il finance le déficit d'opérations de reconversion de friches : acquisition, études, dépollution, démolition, aménagement, dès lors que le bilan de l'opération reste déficitaire après les autres financements.</p>

<h2>Qui peut en bénéficier ?</h2>
<p>Collectivités, établissements publics (dont les EPF), aménageurs, bailleurs sociaux et, selon les cahiers régionaux, entreprises privées portant un projet de reconversion. Les projets doivent être suffisamment mûrs : maîtrise foncière engagée ou en cours, programme défini, bilan d'opération établi.</p>

<h2>Calendrier 2026</h2>
<p>Les appels à candidatures sont organisés par région, avec des cahiers d'accompagnement propres. En 2026, les dates limites de dépôt se situaient au printemps dans plusieurs régions (par exemple fin mai en Île-de-France et en Auvergne-Rhône-Alpes), sur la plateforme Démarches simplifiées. À la date de mise à jour de ce guide, il convient de surveiller l'annonce de l'édition 2027 auprès de votre DREAL ou de votre DDT(M).</p>
<p>L'<b>ADEME</b> a par ailleurs porté un appel à projets spécifique au recyclage des <b>friches polluées</b>, pour les opérations dont le surcoût tient principalement à la dépollution.</p>

<h2>Les autres financements</h2>
<ul>
<li><b>Régions</b> : dispositifs propres de reconquête des friches, souvent articulés avec le Fonds vert.</li>
<li><b>Établissements publics fonciers</b> : portage foncier, minoration foncière, prise en charge de travaux de proto-aménagement.</li>
<li><b>Photovoltaïque</b> : les appels d'offres de la CRE pour les centrales au sol favorisent les terrains dégradés.</li>
<li><b>Programmes territoriaux</b> : Action cœur de ville, Petites villes de demain, Territoires d'industrie.</li>
</ul>

<h2>Préparer un dossier solide</h2>
<ol>
<li><b>Chiffrer le déficit</b> : charge foncière admissible pour l'usage visé, moins le coût de remise en état et d'acquisition.</li>
<li><b>Documenter la pollution et le bâti</b> : études historiques, diagnostics, repérage amiante.</li>
<li><b>Démontrer la maturité</b> : maîtrise foncière, programme, calendrier, compatibilité avec le PLU.</li>
<li><b>Anticiper la fenêtre</b> : le dépôt se prépare plusieurs mois avant la date limite.</li>
</ol>
<div class="encart"><b>Dans FricheScore</b> — le calendrier des financements (Fonds vert, ADEME, régions, CRE) est croisé avec votre short-list : vous voyez quelles friches sont éligibles, quand déposer, et quel déficit chiffrer. Le calendrier est modifiable pour suivre les annonces officielles.</div>
""",
        "faq": [
            ("Le fonds friches existe-t-il encore ?", "Il a été intégré au Fonds vert, dans l'axe « recyclage foncier », qui finance le déficit des opérations de reconversion de friches."),
            ("Quand déposer un dossier Fonds vert friches ?", "Les appels sont régionaux. En 2026, plusieurs régions fixaient la date limite au printemps (fin mai en Île-de-France et en Auvergne-Rhône-Alpes). Surveillez l'annonce de l'édition suivante auprès de votre DREAL ou DDT."),
            ("Une entreprise privée peut-elle être aidée ?", "Selon les cahiers régionaux, des porteurs privés peuvent être éligibles lorsque l'opération présente un déficit et un intérêt public ; vérifiez les conditions de votre région."),
        ],
        "sources": [("Démarches simplifiées — Fonds vert recyclage foncier", "https://demarche.numerique.gouv.fr/commencer/fonds-vert-3-friches"),
                    ("DRIEAT Île-de-France — cahier régional Fonds vert friches 2026", "https://www.drieat.ile-de-france.developpement-durable.gouv.fr/IMG/pdf/fonds_vert_friches_cahier_regional_idf_2026_vf.pdf"),
                    ("ADEME — recyclage foncier des friches polluées", "https://agirpourlatransition.ademe.fr/collectivites/aides-financieres/20230206/fonds-vert-recyclage-foncier-friches-polluees")],
    },
]

CSS = """
:root{--ink:#16232b;--ink2:#3a4a53;--muted:#64737b;--line:#e3e6df;--bg:#f6f7f3;--accent:#1f6f5c;--accent2:#e3efe9;--dark:#13212a;--gold:#f2b134}
*{box-sizing:border-box}body{margin:0;font:17px/1.7 system-ui,-apple-system,"Segoe UI",Roboto,Inter,sans-serif;color:var(--ink);background:var(--bg)}
a{color:var(--accent)}header.top{background:var(--dark)}header.top .wrap{display:flex;align-items:center;gap:14px;height:60px}
.wrap{max-width:1100px;margin:0 auto;padding:0 20px}.brand{display:flex;align-items:center;gap:10px;color:#fff;text-decoration:none;font-weight:700;font-size:18px}
.logo-img{width:34px;height:34px;display:block}
.logo{width:32px;height:32px;border-radius:8px;background:var(--accent);display:grid;place-items:center;font-weight:800;position:relative}
.logo:after{content:"";position:absolute;right:5px;bottom:5px;width:7px;height:7px;border-radius:50%;background:var(--gold)}
.sp{flex:1}.navl{color:#c9d3d9;text-decoration:none;font-size:15px}
.btn{display:inline-block;background:var(--accent);color:#fff;text-decoration:none;font-weight:650;padding:10px 16px;border-radius:9px;font-size:15px;white-space:nowrap}
article{max-width:760px;margin:0 auto;padding:36px 20px 60px}.crumbs{font-size:14px;color:var(--muted)}.crumbs a{color:var(--muted)}
h1{font-size:clamp(28px,4vw,40px);line-height:1.15;letter-spacing:-.01em;margin:12px 0}h2{font-size:24px;line-height:1.25;margin:38px 0 10px}
.meta{color:var(--muted);font-size:14px}.chapo{font-size:20px;color:var(--ink2);border-left:4px solid var(--accent);padding-left:16px;margin:22px 0}
table{width:100%;border-collapse:collapse;font-size:15px;background:#fff;border:1px solid var(--line)}th,td{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{background:var(--bg);font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}.tw{overflow-x:auto}
.encart{background:var(--accent2);border-radius:10px;padding:16px 18px;margin:28px 0;font-size:16px}
.faq details{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:8px 0}.faq summary{cursor:pointer;font-weight:650}
.sources{font-size:14px;color:var(--ink2)}.cta{background:var(--dark);color:#fff;border-radius:12px;padding:24px;margin-top:40px}
.cta p{color:#c9d3d9;margin:6px 0 14px}.cards{display:grid;grid-template-columns:repeat(2,1fr);gap:16px;margin-top:24px}
.cards a{display:block;background:#fff;border:1px solid var(--line);border-radius:12px;padding:18px;text-decoration:none;color:var(--ink)}
.cards a:hover{border-color:var(--accent)}.cards b{display:block;font-size:18px;margin-bottom:6px}.cards span{color:var(--ink2);font-size:15px}
.autres{margin-top:36px}.autres a{display:block;margin:6px 0}
footer{background:#0e1920;color:#9fb1ba;padding:26px 0;font-size:14px}footer a{color:#c9d3d9}
@media (max-width:640px){.cards{grid-template-columns:1fr}.navl{display:none}body{font-size:16px}}
"""

ICON = ("data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'><rect width='32' height='32' rx='7' "
        "fill='%231f6f5c'/><path d='M8 23V9h11M8 16h8' stroke='white' stroke-width='3.5' fill='none' stroke-linecap='round'/>"
        "<circle cx='23' cy='22' r='3' fill='%23f2b134'/></svg>")


def page(title, description, canonical_path, body, jsonld, robots="index, follow"):
    ld = "\n".join(f'<script type="application/ld+json">\n{json.dumps(x, ensure_ascii=False, indent=1)}\n</script>' for x in jsonld)
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{{{{SITE_URL}}}}{canonical_path}">
<meta name="robots" content="{robots}">
<meta property="og:type" content="article"><meta property="og:locale" content="fr_FR">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(description)}">
<meta property="og:url" content="{{{{SITE_URL}}}}{canonical_path}">
<link rel="icon" type="image/svg+xml" href="/site/assets/marque/favicon.svg">
<link rel="stylesheet" href="/site/guides/guides.css">
{ld}
</head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="/"><img class="logo-img" src="/site/assets/marque/symbole.svg" width="36" height="36" alt="" aria-hidden="true">FricheScore</a><span class="sp"></span>
<a class="navl" href="/guides">Guides</a><a class="btn" href="/#demo">Demander une démo</a></div></header>
{body}
<footer><div class="wrap">FricheScore — priorisation des friches industrielles et urbaines · <a href="/">Accueil</a> · <a href="/guides">Guides</a> · <a href="/mentions-legales">Mentions légales</a></div></footer>
</body>
</html>
"""


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "guides.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    for g in GUIDES:
        path = f"/guides/{g['slug']}"
        faq = "".join(f"<details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>" for q, a in g["faq"])
        src = "".join(f'<li><a href="{u}" rel="noopener">{html.escape(t)}</a></li>' for t, u in g["sources"])
        autres = "".join(f'<a href="/guides/{o["slug"]}">{html.escape(o["titre"])}</a>' for o in GUIDES if o is not g)
        body = f"""<main><article>
<nav class="crumbs" aria-label="Fil d'Ariane"><a href="/">Accueil</a> › <a href="/guides">Guides</a> › {html.escape(g['titre'].split(':')[0])}</nav>
<h1>{html.escape(g['h1'])}</h1>
<p class="meta">Mis à jour le <time datetime="{MAJ}">{MAJ_TXT}</time> · Guide FricheScore</p>
<p class="chapo">{html.escape(g['chapo'])}</p>
{g['corps'].replace('<table>', '<div class="tw"><table>').replace('</table>', '</table></div>')}
<section class="faq"><h2>Questions fréquentes</h2>{faq}</section>
<section class="sources"><h2>Sources</h2><ul>{src}</ul>
<p>Ce guide est informatif et ne constitue pas un conseil juridique ; vérifiez les textes en vigueur et les conditions des dispositifs auprès des services compétents.</p></section>
<div class="cta"><b style="font-size:20px">Classez les friches de votre territoire</b><p>FricheScore croise ces données pour chaque friche et vous dit par laquelle commencer.</p><a class="btn" href="/#demo">Demander une démonstration</a></div>
<nav class="autres" aria-label="Autres guides"><h2>À lire aussi</h2>{autres}</nav>
</article></main>"""
        jsonld = [
            {"@context": "https://schema.org", "@type": "Article", "headline": g["h1"], "description": g["description"],
             "inLanguage": "fr", "datePublished": MAJ, "dateModified": MAJ,
             "author": {"@type": "Organization", "name": "FricheScore"}, "publisher": {"@type": "Organization", "name": "FricheScore"},
             "mainEntityOfPage": "{{SITE_URL}}" + path},
            {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in g["faq"]]},
            {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Accueil", "item": "{{SITE_URL}}/"},
                {"@type": "ListItem", "position": 2, "name": "Guides", "item": "{{SITE_URL}}/guides"},
                {"@type": "ListItem", "position": 3, "name": g["titre"], "item": "{{SITE_URL}}" + path}]},
        ]
        (OUT / f"{g['slug']}.html").write_text(page(f"{g['titre']} | FricheScore", g["description"], path, body, jsonld), encoding="utf-8")
    cards = "".join(f'<a href="/guides/{g["slug"]}"><b>{html.escape(g["titre"])}</b><span>{html.escape(g["description"])}</span></a>' for g in GUIDES)
    body = f"""<main><article style="max-width:1000px">
<nav class="crumbs"><a href="/">Accueil</a> › Guides</nav>
<h1>Guides : friches, pollution des sols, ZAN et financements</h1>
<p class="chapo">Des repères clairs et sourcés pour les aménageurs, établissements publics fonciers et collectivités qui recyclent le foncier.</p>
<div class="cards">{cards}</div>
</article></main>"""
    (OUT / "index.html").write_text(page("Guides friches, pollution des sols, ZAN et financements | FricheScore",
                                         "Guides pratiques sur les friches industrielles : bases de pollution (BASIAS, CASIAS, BASOL, SIS), loi ZAN, Cartofriches, Fonds vert et reconversion.",
                                         "/guides", body, []), encoding="utf-8")
    return [g["slug"] for g in GUIDES]


if __name__ == "__main__":
    print("\n".join(build()))
