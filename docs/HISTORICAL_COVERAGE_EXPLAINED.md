# Comprendre la couverture historique de Ticker Afterlife

Généré le 2026-11-15T04:01:34.051758+00:00. Les nombres viennent de la version locale dont les empreintes sont enregistrées dans `data/validation/history_coverage_20261115.json`. Régénération après chaque reconstruction : `python scripts/audit_history_coverage_20261115.py --write-contribution`. Le script ne modifie ni la base, ni les modèles, ni le journal central.

## Une référence actuelle et une histoire ne répondent pas à la même question

Un répertoire courant répond à « quel déposant est associé à ce symbole dans le fichier observé aujourd’hui ? ». Une base historique cherche « quel émetteur utilisait ce symbole à cette date, selon quelles pièces, et avec quelle incertitude ? ». La présence actuelle d’un ticker ne permet pas de le reporter automatiquement dans les années antérieures. Un CIK décrit un déposant SEC; ce n’est pas un identifiant immuable de chaque action ou de toute continuité économique.

Le relevé SEC du 2026-11-15 contient **10,404 lignes de cotation / 7,997 CIKs**. 9,866 associations exactes ticker–CIK figurent quelque part dans la version reconstruite, 9,831 dans une période ouverte; 538 n’y figurent pas. C’est un rapprochement descriptif avec une référence actuelle, pas une mesure indépendante de qualité historique.

La base reconstruite contient **70,880 périodes ticker × émetteur**, **56,096 symboles** et **41,990 identifiants d’émetteur stockés**. Le périmètre NYSE/Nasdaq étiqueté stock représente 26,318 périodes / 20,513 identifiants, dont 17,085 CIKs distincts non vides. Les identifiants temporaires, réorganisations, classes multiples et changements de CIK empêchent d’appeler simplement ces totaux « sociétés vérifiées ». Aucun dénominateur historique exhaustif n’a été obtenu, donc aucun pourcentage d’exhaustivité n’est calculé.

## Les horloges et leurs limites

Une capture donne une présence observée; un rapport annuel donne une période de rapport; une publication date le document; une IPO peut fournir une date d’offre différente de la première séance; une liste FTD décrit des obligations de règlement; une source de prix donne sa couverture. Ces dates ne sont pas interchangeables.

Dans les preuves supplémentaires, **291,258 lignes** ont au moins une date au format/calendrier valide. **`date_quality=valid` signifie seulement une validation syntaxique et calendaire**, pas une date de cotation validée. Le tableau garde donc le sens de chaque horloge :

| Source | Lignes | Avec date calendaire | Première borne | Dernière borne | Sens des dates |
|---|---|---|---|---|---|
| canslim_inventory | 9600 | 9600 | 1997-04-07 | 1997-04-07 | publisher_asserted_publication_day_not_ticker_validity_or_trading_date |
| csi_inventory | 56524 | 0 | None | None | vendor series coverage retained separately; not ticker-use dates |
| fja_sp500 | 1262 | 1262 | 1996-01-02 | 2026-08-18 | index_membership_span |
| kibot_inventory | 40368 | 0 | None | None | vendor archive start; not listing date |
| nasd_nms_notice | 4893 | 4893 | 1984-05-29 | 1996-04-01 | publisher_asserted_publication_day_not_ticker_validity_or_trading_date |
| nyse_corpax | 367 | 367 | 2020-10-01 | 2026-07-31 | exchange_asserted_market_action_date_not_actual_execution |
| occ_symbol_changes | 4 | 4 | 2023-03-28 | 2023-05-03 | effective transition date |
| quarantined_wb_sec_company_tickers | 6256 | 6256 | 2017-08-28 | 2018-05-04 | archive observation envelope, not issuer validity dates |
| ritter_ipo | 15618 | 15618 | 1975-06-09 | None | offer_date |
| sec_ftd | 198478 | 198478 | 2004-04-01 | 2026-10-14 | settlement-report observations, not trading dates; publication delayed |
| tiingo | 50235 | 50235 | 1962-01-02 | 2026-11-12 | first_last_available_prices |
| wikidata | 4205 | 1777 | 1889-11-13 | 2026-11-01 | statement_qualifiers_precision_unknown |
| wrds_sp500 | 2768 | 2768 | 1925-12-31 | 2022-12-30 | permno_membership_span_not_ticker_dates |

Les sommes sont des lignes de preuve, avec recoupements possibles, et non des confirmations indépendantes. Le nombre de sources ou de familles éditrices n’est pas une probabilité de vérité.

## Ce qui est observé, grossier ou inféré

| Classe de diagnostic (exclusive) | Périodes |
|---|---|
| Bornes d’observations | 32704 |
| Rapport annuel / fiche / liste | 18553 |
| Continuité supplémentaire inférée | 13338 |
| Ticker non daté, date placée | 6010 |
| Heuristique de dépôts SEC | 275 |

Ces classes décrivent la mécanique des bornes; aucune ne certifie toute la durée. 19,677 périodes portent une fenêtre élargie autour d’au moins une borne; 6,010 reposent sur un dernier ticker non daté placé dans une fenêtre. 20,040 ont un compteur `inferred_days` positif. **Un compteur nul ne prouve pas une observation quotidienne** : les échantillons successifs d’une source sont déjà comprimés en enveloppes `first_seen–last_seen`, et ce compteur mesure surtout les raccordements/extensions supplémentaires. Les métadonnées de nom, type et place peuvent être les dernières observées pour ticker × CIK et ne sont pas garanties historiques à chaque date.

La couche séparée de titres contient 20 événements et 11 épisodes revus; 11 événements n’ont pas de jour de publication établi. Ce sont des exemples bornés, pas une validation exhaustive de la table des émetteurs. Le diagnostic trouve 25 périodes étiquetées par un jalon corporate primaire; pour 4, la date indiquée n’est même pas adjacente à une borne de cette ligne. L’étiquette porte sur un transfert précisément documenté, pas sur toute l’histoire du symbole ni sur une continuité de classe d’actions.

![Horloges et bornes historiques](figures/historical_coverage_20261115.png)

La partie A compte les débuts **stockés**, y compris les reconstructions et dates placées; elle ne décrit pas la population historique totale du marché. La partie B sépare les horloges des preuves. Les nombres de lignes ne mesurent ni précision, ni nouveauté, ni observations indépendantes.

## Fenêtres des sources de reconstruction

| Source | Runs | Début d’enveloppe min. | Fin d’enveloppe max. | Horloge / prudence |
|---|---|---|---|---|
| cmu_2008 | 7601 | 2008-01-15 | 2008-01-15 | Liste de 2008 sans CIK natif; un CIK complété vient d’un rapprochement |
| edgar_fts | 1623 | 2001-07-01 | 2003-07-01 | Propriétaire choisi par fréquence des résultats SEC; point de milieu d’année artificiel |
| massive_hist | 45547 | 2003-10-02 | 2026-10-02 | Rosters fournisseur reconstruits rétrospectivement, échantillonnés par trimestre |
| nasdaq_cross | 6651 | 2004-06-02 | 2006-11-30 | Répertoire de symboles et noms, pas une durée historique vérifiée |
| nasdaq_daily | 14482 | 2026-05-15 | 2026-11-13 | Présence dans un répertoire; CIK absent de la source native |
| openfigi_last | 20722 | 1993-12-13 | 2026-10-30 | Dernier symbole non daté; fenêtre placée avec les derniers dépôts SEC |
| regsho | 11272 | 2005-01-07 | 2026-11-12 | Présence sur des listes de seuil; CIK issu d’un rapprochement de noms |
| rr_symbols | 41397 | 2021-01-30 | 2026-11-13 | Répertoire secondaire; noms et présence observés |
| sec_daily | 13143 | 2026-05-15 | 2026-11-13 | Observation du répertoire SEC courant; pas une date d’entrée en Bourse |
| sec_primary_additions | 7 | 2026-09-30 | 2026-11-12 | Horloge non classée: ne pas supposer une validité historique exacte. |
| sec_verified_additions | 500 | 2026-11-15 | 2026-11-15 | Horloge non classée: ne pas supposer une validité historique exacte. |
| tenk_item5 | 39313 | 1993-01-01 | 2003-12-31 | Association symbole–déposant extraite par règle; année du rapport, pas jour de cotation |
| wb_sec_company_tickers | 6256 | 2017-08-28 | 2018-05-04 | Copie archivée du répertoire SEC; vérifier la quarantaine |

Les extrêmes des enveloppes ne garantissent pas une couverture continue entre eux. Les copies SEC anciennes peuvent être mises en quarantaine; les noms des profils et `formerNames` sont maintenus rétrospectivement. Les dates d’anciens noms ne donnent pas la durée de tous les tickers du déposant. Le filtrage SEC première déclaration −90 jours / dernière +730 jours est heuristique, pas une naissance/disparition juridique.

## Exemples : S, FB/META et GORO

| Ticker | Nom affiché (pas forcément as-of) | CIK / identifiant | Début stocké | Fin stockée | Base de borne |
|---|---|---|---|---|---|
| FB | FALCON BUILDING PRODUCTS INC | 923286 | 1994-11-02 | 1996-12-31 | tenk_report_year |
| FB | Meta Platforms, Inc. Class A Common Stock | 1326801 | 2012-05-18 | 2022-06-08 | observation_bounds;event_adjusted_end |
| FB | ProShares S&P 500 Dynamic Buffer ETF | FIGI:BBG01VRMNFB1 | 2025-07-02 | 2026-04-02 | observation_bounds |
| FB | ProShares S&P 500 Dynamic Buffer ETF | 1174610 | 2026-07-02 | ouverte | observed_with_inferred_continuity |
| GORO | GOLD RESOURCE CORP | 1160791 | 2006-11-22 | 2010-08-30 | primary_verified_corporate_effective_date |
| GORO | GOLD RESOURCE CORP | 1160791 | 2010-10-04 | 2026-07-16 | primary_verified_corporate_effective_date |
| GORO | Goldgroup Mining Inc. | 1515964 | 2026-07-17 | ouverte | primary_verified_corporate_effective_date |
| META | METATEC INC | 203200 | 1991-12-31 | 2001-12-31 | tenk_report_year |
| META | Roundhill Ball Metaverse ETF | FIGI:BBG011J1MN62 | 2021-07-02 | 2022-01-30 | observation_bounds;event_adjusted_end |
| META | Meta Platforms, Inc. | 1326801 | 2022-06-09 | ouverte | observation_bounds |
| S | Steelset, Inc | NAME:STEELSET | 1976-12-01 | 1977-03-31 | sec_fiche_report_period |
| S | Fiscal Year Ends: 3/31 Sic Wo: 652 | NAME:FISCAL YEAR ENDS SIC WO | 1977-04-01 | 1978-03-31 | sec_fiche_report_period |
| S | SEARS ROEBUCK CO | 319256 | 2003-10-02 | 2005-03-24 | observation_bounds;event_adjusted_end |
| S | Sprint  Corporation | 101830 | 2005-10-03 | 2020-01-02 | observation_bounds |
| S | SentinelOne, Inc. | 1583708 | 2021-06-30 | ouverte | observation_bounds |

**S :** Sears, Sprint et SentinelOne illustrent l’intérêt d’une jointure datée. Les anciennes lignes de microfiches sans CIK restent incertaines; une chaîne comme « Fiscal Year Ends: 3/31 Sic Wo: 652 » est un candidat évident à la revue d’extraction, pas une entreprise démontrée. Ce diagnostic ne la supprime pas et ne valide pas les autres noms anciens par proximité.

**FB/META :** le même CIK 1326801 permet de suivre le changement FB→META, tandis que d’autres émetteurs/titres ont utilisé ces symboles. Le changement de ticker du 9 juin 2022 est distinct du changement de nom de 2021. Pour l’introduction de Facebook, le [10-K 2012, Item5](https://www.sec.gov/Archives/edgar/data/1326801/000132680113000003/fb-12312012x10k.htm) et sa [copie du site investisseurs](https://s21.q4cdn.com/399680738/files/doc_financials/annual_reports/FB_2012_10K.pdf) indiquent le **18 mai 2012** pour la cotation. Le [communiqué de prix du 17 mai](https://about.fb.com/news/2012/05/facebook-announces-pricing-of-initial-public-offering/) annonçait la séance du lendemain. La borne FB/1326801 de la version lue correspond maintenant au 18 mai 2012. Les pièces, empreintes, courts extraits et le refus HTTP403 de l’HTML SEC sont conservés dans `data/validation/history_coverage_primary_20261115/`.

**GORO :** le transfert 1160791→1515964 prend effet corporate le 17 juillet 2026 après clôture; **la première séance du successeur comme GORO sur NYSE American est établie au 20 juillet** par les actions nominatives de la Bourse et les exécutions de place, selon l’[adjudication existante](ROUND3_GORO_ADJUDICATION.md). Le [dépôt de succession](https://www.sec.gov/Archives/edgar/data/1515964/000110465926085075/tm2620533d1_8k12b.htm) contient une affirmation contraire de non-cotation immédiate : elle reste conservée, mais ne remplace pas l’ensemble des preuves plus directes de la Bourse. L’heure exacte du premier échange reste inconnue. Une première lecture isolée de ce paragraphe dans le brouillon du diagnostic a été corrigée après lecture du dossier complet. Enfin, l’étiquette corporate du 17 juillet sur une ancienne ligne 2006–2010 ne valide pas toute cette ancienne période. Date juridique, première séance, horloge documentaire et anciennes lacunes restent séparées.

## Contrôles utiles avant et après l’ajout d’un répertoire courant

1. Une nouvelle observation actuelle commence à son jour observé, sauf pièce historique distincte et explicitement liée au bon émetteur/titre. Un nom courant ou ancien ne suffit pas à la rétroprojection.
2. Comparer les bornes avant/après reconstruction : les raccordements de runs, démarrages IPO et listes nominatives peuvent élargir une période.
3. Garder date d’annonce, date d’effet corporate, première séance, date du document et date de collecte distinctes; conserver les contradictions.
4. Limiter une correction primaire au CIK/ticker/classe concernés. Ne pas transformer une association d’émetteur en master complet de titres.

Points de code audités :

- `src/ticker_afterlife/runs.py:53` : Une suite d’échantillons devient une enveloppe first_seen–last_seen, pas un relevé quotidien.
- `src/ticker_afterlife/build.py:226` : Des trous entre enveloppes du même émetteur peuvent être raccordés.
- `src/ticker_afterlife/build.py:310` : Les premières/dernières déclarations SEC délimitent une fenêtre de filtrage heuristique.
- `src/ticker_afterlife/build.py:1128` : Une date d’offre d’IPO ne doit pas être confondue avec la première séance.
- `src/ticker_afterlife/build.py:1100` : Un nom actuel/ancien peut servir au recul d’une première borne; contrôler les homonymes.
- `src/ticker_afterlife/build.py:1327` : Les dernières métadonnées nom/place/type sont agrégées par ticker×émetteur, sans garantie as-of.
- `src/ticker_afterlife/sources/sec.py:142` : Les tickers du profil SEC sont courants et ne portent pas d’intervalle historique.
- `src/ticker_afterlife/sources/sec.py:149` : Les dates d’anciens noms concernent le nom, pas tous les symboles ou titres du déposant.
- `src/ticker_afterlife/historical.py:112` : date_quality=valid teste les chaînes calendaires, pas la vérité de la date de marché.

Le [cadre des API SEC](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) décrit les métadonnées courantes/anciens noms et l’historique des dépôts, pas une garantie de périodes boursières exhaustives. Ce rapport est un diagnostic scientifique reproductible de la base locale; aucune nouvelle performance ML ou supériorité sur un master commercial n’en est déduite.
<!-- current-primary-round2 -->

## Latest audited release —15 November2026

Current reconstruction: 56,098 symbols / 70,888 ticker×issuer periods. Primary corrections stop CLFD before2January2008 and TBI/CIK768899 before18December2007; other users of TBI are untouched. Historical reconstruction remains the core contribution, with partial observed dates, inferred intervals and unconfirmed claims explicitly distinguished. The latest round is documented in [current results](RESULTS.md) and [primary/history evidence](ROUND2_PRIMARY_HISTORY_20261115.md). Earlier dated sections remain historical experiment records, not current counts.
