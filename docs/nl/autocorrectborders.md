---
title: "Autocorrectborders (bulk)"
lang: nl
---

# Autocorrectborders: een hele laag uitlijnen

Nieuw met brdrQ? Volg [Aan de slag](getting-started.qmd) voor een eerste run, en lees [Begrippen](concepts.qmd) voor de betekenis van relevante afstand, referentiebronnen, predictions en `brdrq_state`.

## Video

{{< video src="../figures/brdrQ_autocorrectborders_bulk.mp4" muted width="600" height="400" title="BrdrQ Autocorrectborders Demo" >}}

## Beschrijving

<img src="../figures/autocorrectborders.png" width="50%" />

Het processing-algoritme **Autocorrectborders** is ontwikkeld om thematische grenzen automatisch aan te passen aan referentiegrenzen. Het zoekt relevante overlap tussen thematische grenzen en referentiegrenzen en maakt op basis daarvan een resulterende grens.

Omdat **Autocorrectborders** beschikbaar is als QGIS Processing-algoritme, kan het ook gebruikt worden in de QGIS
Model Designer.

## Snel starten

1. Kies je thematische laag en een uniek thematisch ID.
2. Kies een referentiebron: `LOCREF` voor een lokale referentielaag, of een on-the-fly referentiebron.
3. Start voorzichtig met een beperkte `RELEVANT_DISTANCE`, bijvoorbeeld `2-5` meter.
4. Kies hoe je de output wil gebruiken: rechtstreeks met `RESULT_` en `DIFF_`, of met de optionele `CORRECTION_`-reviewlaag.
5. Zet in Model Designer `LOAD_OUTPUT_LAYERS=False` wanneer het algoritme alleen een tussenstap is en je de gemaakte lagen niet in de QGIS-lagenlijst wil laden.
6. Gebruik je de `CORRECTION_`-workflow, open dan twijfelgevallen in FeatureAligner en sla een gekozen voorspelling op indien nodig.

## Parametergids

Het toolvenster toont eerst de **basisparameters**; alle andere parameters staan in het ingeklapte deel **Advanced Parameters** (klik erop om uit te klappen). De standaardwaarden van de geavanceerde parameters zijn een goed vertrekpunt. Bij elke parameter staan de **keuzes** en wat elke keuze **betekent voor je resultaat**.

| Niveau | Parameters |
|---|---|
| **Basis** (altijd zichtbaar) | Thematic layer, Thematic ID (unique), Reference, Local reference layer, Local reference ID (unique), Relevant distance (m), Use predictions |
| **Geavanceerd** | Prediction strategy, Full reference strategy, Processor, Open domain strategy, Snap strategy, Threshold overlap (%), Review percentage (%), Generate CORRECTION layer, Generate NOT_CHANGED layer, Add metadata to output, Add attributes to output, Load created layers in QGIS project, Work folder |
| **Expert** (laatst; debug en performantie) | Verwerk objecten in batches, Show intermediate results, Write extra brdr log |

Het [UI-niveau](settings.md) verbergt in deze tool geen parameters: elke parameter blijft beschikbaar in het venster, in modellen en in `processing.run`, zodat een opgeslagen model nooit een waarde verliest. Een parameter die je niet meegeeft, houdt de waarde van je laatste run (of de standaardwaarde), en het logboek van elke run toont de waarden die gebruikt zijn voor de geavanceerde en expert-parameters (`Advanced parameters used: ...`).

### Thematic layer
De laag met de objecten die je wilt uitlijnen (polygonen, lijnen of punten).

* **Alleen geselecteerde objecten**: als er objecten geselecteerd zijn, vink je `Alleen geselecteerde objecten` aan om enkel die uit te lijnen. Handig om instellingen eerst op enkele objecten te testen voordat je de hele laag verwerkt.
* **CRS**: de laag moet in een geprojecteerd CRS in meter staan (bijvoorbeeld Belgian Lambert 72 of 2008). Een laag zonder CRS of in graden wordt geweigerd: herprojecteer ze eerst. Het resultaat wordt berekend en geschreven in het CRS van deze laag.
* **Je inputlaag wordt nooit aangepast.** Alle resultaten komen in nieuwe lagen.

### Thematic ID (unique)
Een veld met een unieke, ingevulde waarde voor elk object, bijvoorbeeld een perceelnummer of `fid`.

* Elke uitvoerrij is via deze waarde gekoppeld aan het inputobject (veld `brdr_id`).
* Heeft het veld lege of dubbele waarden, dan stopt de tool en somt ze op. Kies een ander veld, of maak er een met de veldberekening (bijvoorbeeld met de expressie `$id`).

### Reference {#reference}
Waarop je grenzen worden uitgelijnd. Zie [Referentiebronnen](concepts.qmd#reference-sources).

| Keuze | Wat gebeurt er? | Wanneer gebruiken? |
| :--- | :--- | :--- |
| `LOCREF` (standaard) | Een laag uit je project wordt als referentie gebruikt. Vul `Local reference layer` en `Local reference ID` in. | Je eigen referentie, elk land, zeer grote gebieden, of als je offline werkt. |
| `BE - GRB - ...` (bv. ADP administratieve percelen, GBG gebouwen, KNW kunstwerken, WBN wegbaan) | Het actuele GRB van dat type wordt rond je objecten gedownload. | Vlaanderen: uitlijnen op de grootschalige referentiekaart. |
| `BE - ADPF` (per jaar) | De fiscale administratieve percelen (toestand op 1 januari van dat jaar) worden gedownload. | Vlaanderen: uitlijnen op de perceelstoestand van een bepaald jaar. |
| `BE - Cadastral Parcels` | Belgische kadastrale percelen voor heel België. | Buiten Vlaanderen, of als je de kadastrale toestand nodig hebt. |
| `NL - BRK - ...` | Nederlandse kadastrale percelen. | Nederland. |
| `OSM - ...` | OpenStreetMap-objecten van het gekozen type. | Als er geen officiële referentie bestaat; let op de wisselende kwaliteit van OSM. |

* Downloads zijn beperkt tot 550 km² thematische oppervlakte. Voor grotere gebieden download je de referentie zelf en gebruik je `LOCREF`.
* De lijst van on-the-fly bronnen wordt deels uit online diensten gelezen en kan dus in de tijd veranderen.

### Local reference layer en local reference ID (unique)
Alleen gebruikt bij `LOCREF`; anders genegeerd.

* **Local reference layer**: een polygoon-, lijn- of puntlaag. Een laag in een ander CRS wordt geherprojecteerd naar het CRS van de thematische laag.
* **Local reference ID**: een uniek veld van de referentielaag (bijvoorbeeld `CAPAKEY`). Het ID wordt in `brdr_observations` en `brdr_metadata` gebruikt om vast te leggen welke referentieobjecten een resultaat bedekt. Referentieobjecten met een leeg of dubbel ID worden overgeslagen, met een waarschuwing.

### Relevant distance (m)
De grootste afstand waarover een grens mag verschuiven. Standaard 3 m. Zie [Relevante afstand](concepts.qmd#relevant-distance).

| Keuze | Wat gebeurt er? | Wanneer gebruiken? |
| :--- | :--- | :--- |
| 0 | Er verschuift niets; brdrQ beschrijft alleen de originele geometrie. | Alleen om te analyseren (bv. met metadata). |
| klein (0,5–2 m) | Alleen kleine afwijkingen worden gecorrigeerd; de vorm blijft zoals getekend. | Data die op dezelfde (of een oudere versie van de) referentie getekend werd. |
| middel (2–5 m) | Typische afwijkingen van gedigitaliseerde data worden gecorrigeerd. | De meeste datasets. |
| groot (5–20 m en meer) | Grote afwijkingen worden gecorrigeerd, maar hele referentiepolygonen kunnen erbij komen of wegvallen. | Ruw getekende data (bv. bestemmingsplannen getekend op een kleinschalige kaart). Kijk de resultaten goed na. |

**Impact:**

* Te klein: grenzen die verder van de referentie liggen dan deze afstand blijven waar ze zijn; het resultaat is een mengeling van uitgelijnde en niet-uitgelijnde grenzen.
* Te groot: kleine, bewuste details (een inham, een smalle strook) verdwijnen omdat ze binnen de afstand vallen. De berekening duurt ook langer.
* Met `PREDICTIONS` is dit het **maximum**: elke afstand van 0 tot en met deze waarde wordt berekend in stappen van 10 cm, en het beste stabiele resultaat wordt gekozen. De gekozen afstand komt in `brdr_relevant_distance`.

### Use predictions
Of brdrQ één resultaat berekent, of het beste resultaat zoekt over een reeks afstanden. Zie [Predictions en evaluatie](concepts.qmd#predictions-and-evaluation).

| Keuze | Wat gebeurt er? | Wanneer gebruiken? |
| :--- | :--- | :--- |
| `NO_PREDICTIONS` (standaard) | Eén berekening, op precies de relevante afstand. `brdr_evaluation` is `not_evaluated`. | Een snelle eerste blik, zeer grote lagen, of als je de juiste afstand kent. |
| `PREDICTIONS` | Elke afstand van 0 tot de relevante afstand wordt berekend (stappen van 10 cm). De stabiele resultaten zijn de predictions; ze worden geëvalueerd en gescoord, en één of meer ervan komen in de uitvoer. | Beste kwaliteit. Aanbevolen voor productie, en als de afwijking van object tot object verschilt. |

**Impact:** `PREDICTIONS` duurt veel langer (bij een relevante afstand van 3 m: 31 berekeningen per object in plaats van 1), maar elk object krijgt zijn eigen beste afstand, plus de velden `brdr_prediction_score`, `brdr_prediction_count` en `brdr_evaluation` om het resultaat te beoordelen.

### Prediction strategy
Alleen gebruikt met `PREDICTIONS`. Wat er in de uitvoer komt als een object meer dan één prediction heeft.

| Keuze | Wat gebeurt er? | Wanneer gebruiken? |
| :--- | :--- | :--- |
| `BEST` (standaard) | Eén resultaat per object: de prediction met de hoogste `brdr_prediction_score`. Waren er alternatieven, dan begint `brdr_evaluation` met `to_check_`. | Productie: één resultaat per object, met een `CORRECTION_`-laag. |
| `ALL` | Elke prediction wordt een rij: een object kan meerdere rijen met dezelfde `brdr_id` hebben, elk met een eigen `brdr_relevant_distance`. Er wordt geen `CORRECTION_`-laag gemaakt. | Analyse: de alternatieven vergelijken, of zelf kiezen met een filter. |
| `ORIGINAL` | Bij meer dan één prediction blijft de **originele** geometrie behouden (`brdr_evaluation = to_check_original`); een object met precies één prediction krijgt die prediction. | Als een verkeerde automatische keuze erger is dan geen wijziging: je beslist zelf (bv. in FeatureAligner) voor de twijfelgevallen. |

### Full reference strategy
Alleen gebruikt met `PREDICTIONS`. Hoeveel gewicht een "full reference"-prediction krijgt: een prediction die volledig uit hele referentiepolygonen bestaat (bijvoorbeeld precies drie volledige percelen).

| Keuze | Wat gebeurt er? | Wanneer gebruiken? |
| :--- | :--- | :--- |
| `ONLY_FULL_REFERENCE` | Alleen full-reference-predictions blijven over. Een object zonder zo'n prediction krijgt er geen (`to_check_no_prediction`, origineel behouden). | Data die uit hele referentiepolygonen moet bestaan, bv. een verzameling volledige percelen. |
| `PREFER_FULL_REFERENCE` | Full-reference-predictions krijgen +50 op hun score en winnen dus als ze bestaan; andere predictions blijven mogelijk. | Data die *meestal* hele referentiepolygonen volgt. |
| `NO_FULL_REFERENCE` (standaard) | Geen voorkeur; alleen de stabiliteit telt. | Data die door referentiepolygonen snijdt, bv. zones, buffers, natuurgebieden. |

### Processor {#processor}
De rekenmethode. Zie [Processor](concepts.qmd#processor).

| Keuze | Wat gebeurt er? | Wanneer gebruiken? |
| :--- | :--- | :--- |
| `AlignerGeometryProcessor` (standaard) | Kiest de juiste methode per geometrietype: polygonen volgen de referentiepolygonen (met de open-domeinstrategie); lijnen en punten snappen naar de referentie. | Begin hiermee; geschikt voor bijna elk geval. |
| `NetworkGeometryProcessor` | Beschouwt de referentie als een netwerk van lijnen en laat je grenzen het kortste pad erlangs volgen. | Lijndata (of polygoongrenzen) die een lijnennetwerk moeten volgen, bv. wegassen of waterlopen. |
| `SnapGeometryProcessor` | Verplaatst hoekpunten naar het dichtstbijzijnde referentiehoekpunt of -grens binnen de relevante afstand, zonder naar referentiepolygonen te kijken. | Eenvoudig snappen, als de vorm moet blijven zoals getekend en enkel de hoekpunten op de referentie moeten liggen. |

### Open domain strategy {#open-domain-strategy}
Wat er gebeurt met de delen van een object die door geen enkele referentiepolygoon bedekt zijn (het open domein, bijvoorbeeld een straat of een rivier tussen percelen). Zie [Open domein](concepts.qmd#open-domain).

| Keuze | Wat gebeurt er? | Wanneer gebruiken? |
| :--- | :--- | :--- |
| `EXCLUDE` | Delen in het open domein worden uit het resultaat verwijderd. | Data die alleen referentiepolygonen bedekt, bv. percelen, als straten er niet bij mogen. |
| `AS_IS` | Delen in het open domein blijven precies zoals getekend. | Als het open domein correct getekend werd en niet mag veranderen. |
| `SNAP_INNER_SIDE` | Delen in het open domein blijven behouden, maar hun grenzen verschuiven alleen naar de binnenkant van je object: het object kan open domein verliezen, maar groeit er niet in. | Zones die een deel van een straat bevatten, waarvan de straatkant niet door de referentie bepaald wordt. |
| `SNAP_ALL_SIDE` (standaard) | Delen in het open domein blijven behouden, en hun grenzen verschuiven naar de referentie aan zowel de binnen- als de buitenkant: het object kan open domein verliezen of erbij krijgen. | De algemene keuze. |

**Impact:** met polygoonreferenties kan deze keuze de oppervlakte van een resultaat sterk veranderen. Met een lijn- of puntreferentie heeft ze weinig effect.

### Snap strategy {#snap-strategy}
Voor lijnen en punten (en voor het snappen door de processors): waar op de referentie een hoekpunt mag terechtkomen.

| Keuze | Wat gebeurt er? | Wanneer gebruiken? |
| :--- | :--- | :--- |
| `ONLY_VERTICES` | Alleen naar referentiehoekpunten, nooit naar een punt halverwege een referentiegrens. | Punten die exact op een referentiehoekpunt moeten liggen (bv. grenspunten). |
| `PREFER_VERTICES` (standaard) | Bij voorkeur naar een referentiehoekpunt; naar het dichtstbijzijnde punt op een referentiegrens als er geen hoekpunt in de buurt is. | De algemene keuze. |
| `PREFER_ENDS_AND_ANGLES` | Eerst de eindpunten van referentielijnen, dan scherpe hoeken, dan andere hoekpunten. | Lijnen waarvan de uiteinden en hoeken belangrijk zijn, bv. netwerksegmenten. |
| `NO_PREFERENCE` | Naar het dichtstbijzijnde punt op de referentie, hoekpunt of niet. | Vloeiende lijnen; de kortste verplaatsing. |

### Threshold overlap (%) {#threshold-overlap-percentage}
Een terugvalregel. Standaard 50. Normaal beslist brdrQ op basis van de relevante afstand of een referentiepolygoon bij je object hoort. Lukt dat niet (de polygoon ligt niet duidelijk binnen en niet duidelijk buiten), dan beslist dit percentage: de referentiepolygoon wordt meegenomen als minstens dit percentage ervan door je object bedekt is.

| Keuze | Effect |
| :--- | :--- |
| laag (bv. 20) | Twijfelachtige referentiepolygonen worden sneller meegenomen: resultaten worden eerder groter. |
| 50 (standaard) | Meegenomen als minstens de helft bedekt is. |
| hoog (bv. 80) | Alleen meegenomen als (bijna) volledig bedekt: resultaten worden eerder kleiner. |

### Work folder
Map voor de uitvoerbestanden en het log van elke run: `<werkmap>/brdrqautocorrectborders/<datum-tijd>/`. Standaard `brdrQ`. Zie [Waar staat mijn uitvoer?](concepts.qmd#output-location).

* Elke run krijgt een eigen submap, zodat eerdere resultaten nooit overschreven worden.
* Een relatief pad komt in de map van je QGIS-project (of je persoonlijke map als het project niet bewaard is). Gebruik een volledig pad om een andere plaats te kiezen.
* Kan er niet in de map geschreven worden, dan wordt een tijdelijke map gebruikt, met een waarschuwing; die map wordt verwijderd als QGIS sluit. **Bewaar de lagen** die je wilt houden.

### Review percentage (%)
Standaard 10. Gebruikt voor de `CORRECTION_`-laag: een object waarvan het resultaat meer dan dit percentage van het origineel verschilt (`brdr_sym_diff_area_index_perc`) krijgt `brdrq_state = to_review` in plaats van `auto_updated`.

| Keuze | Effect |
| :--- | :--- |
| laag (bv. 2–5) | Meer objecten na te kijken; ook kleine veranderingen worden gecontroleerd. |
| 10 (standaard) | Alleen duidelijk zichtbare veranderingen worden nagekeken. |
| hoog (bv. 25–50) | Minder objecten na te kijken; meer wordt automatisch aanvaard. |

Het verandert de berekende geometrie niet; alleen de workflowstatus.

### Verwerk objecten in batches (`PROCESS_IN_BATCHES`)
Standaard uit. Als je dit inschakelt, worden de thematische objecten verdeeld in kleinere groepen en wordt per groep één brdr-berekening uitgevoerd.

* **Aan**: verwerkt 50 objecten per batch zonder predictions, of 5 objecten per batch met predictions. Tussen batches wordt de voortgang bijgewerkt en vóór de volgende batch wordt gecontroleerd of de gebruiker de verwerking heeft geannuleerd. Dit kan QGIS responsief houden bij grote verwerkingen.
* **Uit (standaard)**: verwerkt alle objecten in één brdr-aanroep. Dat vermijdt overhead per batch, maar voortgang en annulering zijn pas beschikbaar wanneer die aanroep klaar is.

De batchgrootte wordt door brdrQ bepaald. Deze keuze verandert het berekende resultaat niet.

### Generate CORRECTION layer (review workflow)
Standaard aan. Maakt de `CORRECTION_`-laag: een kopie van je laag met het resultaat als geometrie en de velden `brdrq_state`, `brdrq_original_wkt`, `brdr_evaluation`, `brdr_metadata` en het veranderingspercentage. Zie [Workflow: review met de CORRECTION-laag](#workflow-review-met-de-correction-laag).

* **Aan**: je krijgt een werklaag om het resultaat na te kijken en te corrigeren, bijvoorbeeld met FeatureAligner.
* **Uit**: alleen `RESULT_`- en `DIFF_`-lagen; handig als een ander proces het resultaat gebruikt.
* Wordt niet gemaakt met `Prediction Strategy = ALL` (meer dan één rij per object).

### Load created layers in QGIS project
Standaard aan. Voegt de gemaakte lagen toe aan het lagenpaneel, in een groep.

* **Aan**: normaal interactief gebruik.
* **Uit**: de lagen worden gemaakt en aan Processing teruggegeven (bv. aan de volgende stap in een model), maar niet aan het project toegevoegd.

### Review in FeatureAligner
Met **Load created layers in QGIS project** aan toont de berichtenbalk na de run een knop **Nakijken in FeatureAligner** (alleen in QGIS met de brdrQ-plugin geladen; niet in modellen of `processing.run`). Die opent de FeatureAligner op één object van je thematische laag, met de referentie van deze run:

* Welk object: het object dat je selecteerde in de `RESULT_`-laag, anders het eerste object met `brdrq_state = to_review`, dan `to_update`, anders het eerste object.
* Welke referentie: dezelfde bron als in de run (bij `LOCREF` ook de lokale laag en ID). Heeft de FeatureAligner geen equivalent (de bron is niet meer beschikbaar of de lokale referentielaag is verdwenen), dan zegt de melding dat, en behoudt de FeatureAligner zijn eigen referentie.
* De FeatureAligner werkt op de thematische laag, die dus in het project moet zitten (niet in bewerkmodus, geprojecteerd CRS).

### Add metadata to output
Standaard uit. Voegt `brdr_metadata` (en `brdr_observations`) toe aan `RESULT_`, `DIFF_` en de `CORRECTION_`-laag. Zie [Traceerbaarheid](output-attributes.qmd#traceability).

* **Aan**: elk resultaat legt vast wanneer en hoe het gemaakt werd, en op welke versie van de referentie. Zet het aan als het resultaat in productiedata komt die je later wilt bijwerken met de [GRB Updater](autoupdateborders.md).
* **Uit**: kleinere uitvoer, iets sneller.

### Add attributes to output
Standaard uit. Kopieert de attributen van je inputlaag naar de `RESULT_`- en `DIFF_`-lagen.

* **Aan**: de resultaatlagen zijn meteen bruikbaar, zonder join.
* **Uit**: alleen de `brdr_`-velden; join op `brdr_id` als je je eigen attributen nodig hebt. (De `CORRECTION_`-laag heeft altijd je attributen, want ze is een kopie van je laag.)

### Show intermediate results (if the processor provides them)
Standaard uit. Voegt lagen toe die tonen *waarom* het resultaat eruitziet zoals het eruitziet:

* `RLVNT_ISECT_...`: de relevante intersecties, de delen van referentiepolygonen die meegenomen werden;
* `RLVNT_DIFF_...`: de relevante verschillen, de delen van je object die weggelaten werden.

Nuttig om een verrassend resultaat te begrijpen; niet nodig voor productie. Niet elke processor levert ze.

### Write extra brdr log
Standaard uit. Schrijft het gedetailleerde log van de brdr-bibliotheek naar een bestand in de werkmap (het logtabblad toont waar).

* **Aan**: als een resultaat onverwacht is of iets misloopt en je wilt weten waarom (of om naar support te sturen).
* **Uit**: normaal gebruik; het logtabblad toont alleen de hoofdstappen.

Ook als deze instelling uit staat, toont het logtabblad waarschuwingen van brdr (bijvoorbeeld weggelaten Z/M-waarden of herstelde geometrieën), samengevat in één waarschuwing per soort.

## Aanbevolen presets
- **Snelle scan**: `PREDICTIONS=NO_PREDICTIONS`, `Relevant Distance=2-4`, `REVIEW_PERCENTAGE=10`.
- **Gebalanceerde productie**: `PREDICTIONS=PREDICTIONS`, `Prediction Strategy=BEST`, `Full Reference Strategy=PREFER_FULL_REFERENCE`, `Relevant Distance=3-5`.
- **Strikte QA**: lagere `REVIEW_PERCENTAGE` (`5-8`), voorzichtige `Relevant Distance`, striktere full-reference-instelling.
- **Verkenning**: `PREDICTIONS=PREDICTIONS`, `Prediction Strategy=ALL`, `SHOW_INTERMEDIATE_LAYERS=True`, `LOG_INFO=True`.
- **Enkel directe output**: `GENERATE_CORRECTION_LAYER=False` wanneer je proces alleen `RESULT_`- en `DIFF_`-lagen gebruikt.
- **Tussenstap in Model Designer**: `LOAD_OUTPUT_LAYERS=False` zodat volgende modelstappen de outputs kunnen gebruiken zonder de QGIS-lagenlijst te vullen met tussenlagen.

## Uitvoerparameters

Met `LOAD_OUTPUT_LAYERS=True` genereert het script een groep in de QGIS-lagenlijst. De laagnamen krijgen een suffix volgens dit patroon: `_DIST_<relevant_distance>_<reference>_<timestamp>`. Bij `PREDICTIONS=PREDICTIONS` komt daar `_PREDICTIONS` bij.

Met `LOAD_OUTPUT_LAYERS=False` worden dezelfde outputs gemaakt en aan QGIS Processing teruggegeven, maar niet automatisch in het project geladen. Dit is nuttig wanneer Autocorrectborders een tussenstap is in Model Designer.

Met `LOAD_OUTPUT_LAYERS=False` worden de uitvoerbestanden nog altijd naar de werkmap geschreven (en kunnen daar bestanden overschrijven), zie [Bestanden blijven op schijf](concepts.qmd#output-files-on-disk). Bevat het resultaat meerdere geometrietypes, dan wordt het gesplitst in één laag per type; de `RESULT`-output is de laag met de hoogste dimensie, zie [Gemengde geometrietypes in het resultaat](concepts.qmd#mixed-geometry-result).

De belangrijkste outputlagen zijn:

* `RESULT_DIST_...`: resulterende geometrieen na uitlijning.
* `DIFF_DIST_...`: verschillen (+ en -) tussen origineel en resultaat.
* `DIFF_MIN_DIST_...`: verschillen (-) tussen origineel en resultaat.
* `DIFF_PLUS_DIST_...`: verschillen (+) tussen origineel en resultaat.
* optioneel `RLVNT_DIFF_DIST_...`: relevante verschillen (te verwijderen delen), gebruikt bij verwerken van resultaat.
* optioneel `RLVNT_ISECT_DIST_...`: relevante intersectie (op te nemen delen), gebruikt bij verwerken van resultaat.
* optioneel `CORRECTION_DIST_...`: workflowlaag op basis van de thematische laag, met aangepaste geometrieen en `brdrq_state` voor review.

De `RESULT_`- en `DIFF_`-lagen zijn de primaire tooloutput. Je kan die rechtstreeks gebruiken in je eigen workflow zonder iets met de `CORRECTION_`-laag te doen.

De `CORRECTION_`-laag wordt alleen aangemaakt wanneer `GENERATE_CORRECTION_LAYER=True` en de output een gekozen resultaat per feature bevat. Wanneer je `PREDICTIONS=PREDICTIONS` combineert met `Prediction Strategy=ALL`, wordt er geen `CORRECTION_`-laag aangemaakt omdat die instelling bedoeld is om alle kandidaatvoorspellingen te analyseren.

### NOT_CHANGED-laag (optioneel)

Met `GENERATE_NOT_CHANGED_LAYER=True` (geavanceerde parameter, standaard uit) voegt de tool een laag `NOT_CHANGED_...` toe met de objecten van je thematische laag waarvan `brdrq_state` gelijk is aan `not_changed`, met hun **originele** attributen en geometrie. De log toont hoeveel objecten onveranderd en hoeveel veranderd zijn. Met `LOAD_OUTPUT_LAYERS=False` wordt de laag teruggegeven als output `OUTPUT_NOT_CHANGED`, maar niet in het project geladen. Met de optie uit zijn de outputs zoals voorheen.

<img src="../figures/output.png" width="100%" />

## Workflow: rechtstreeks RESULT/DIFF gebruiken

Gebruik deze workflow wanneer je proces alleen de berekende geometrie en de verschillen met de originele input nodig heeft:

1. Run Autocorrectborders.
2. Gebruik `RESULT_DIST_...` als uitgelijnde geometrie-output.
3. Gebruik `DIFF_DIST_...`, `DIFF_PLUS_DIST_...` en `DIFF_MIN_DIST_...` voor QA, rapportering of filtering.
4. Zet `GENERATE_CORRECTION_LAYER` uit wanneer de extra reviewlaag alleen ruis in je project zou geven.
5. Zet in Model Designer ook `LOAD_OUTPUT_LAYERS=False` wanneer de volgende modelstap de output gebruikt en de lagen niet in het project moeten verschijnen.

Dit is vaak de duidelijkste keuze voor ETL, model builder, batchverwerking of gebruikers die al een eigen QA-proces hebben.

## Workflow: review met de CORRECTION-laag

Gebruik deze workflow wanneer je wil dat brdrQ een QGIS-werklaag klaarzet voor menselijke review.

De `CORRECTION_DIST_...`-laag bevat een kopie van de thematische laag, aangevuld met brdr/brdrQ-velden. De originele inputlaag wordt niet aangepast.

`brdrq_state` is een workflowstatus van brdrQ. Het is dus geen kwaliteits- of evaluatiescore van het onderliggende brdr-algoritme. Gebruik deze status om te bepalen welke features automatisch verwerkt zijn en welke nog manueel aandacht vragen.

| `brdrq_state` | Betekenis | Typische actie |
| :--- | :--- | :--- |
| `not_changed` | De feature wordt als ongewijzigd beschouwd. Dit gebeurt bijvoorbeeld wanneer brdr `no_change` teruggeeft of wanneer het symmetrisch verschil zeer klein is. | Geen actie nodig, tenzij je steekproefsgewijs controleert. |
| `auto_updated` | Autocorrectborders heeft een bruikbaar resultaat gevonden en de berekende geometrie automatisch in de `CORRECTION_`-laag geplaatst. | Controleer eventueel steekproefsgewijs of volgens je QA-procedure. |
| `to_review` | Er is een resultaat of voorstel, maar brdrQ markeert de feature voor controle. Dat kan bijvoorbeeld door meerdere kandidaten voor dezelfde ID, een wijzigingspercentage boven `REVIEW_PERCENTAGE`, of een stabiel maar niet automatisch af te handelen resultaat. | Open de feature in FeatureAligner en beslis of de voorgestelde geometrie inhoudelijk klopt. |
| `to_update` | Er kon geen automatisch toepasbaar resultaat worden bepaald. In de `CORRECTION_`-laag blijft de originele geometrie zichtbaar en worden verschilwaarden op `-1` gezet. | Behandel de feature manueel in FeatureAligner of in QGIS. Bekijk eventuele predicties als startpunt. |
| `manual_updated` | Een gebruiker heeft in FeatureAligner zelf een voorgestelde geometrie gekozen en opgeslagen met `Save geometry`. Deze status wordt dus niet door Autocorrectborders zelf gezet. | Beschouw als manueel nagekeken en aangepast. |
| `none` | Technische beginwaarde voordat brdrQ een workflowstatus toekent. | Hoort normaal niet als eindstatus voor te komen. Controleer verwerking/logs als dit toch in output staat. |

`brdr_evaluation` is iets anders dan `brdrq_state`. Dit veld komt uit de evaluatiefase van brdr en beschrijft hoe brdr een voorspelling inhoudelijk categoriseert. brdrQ vertaalt die evaluatie daarna naar een praktische workflowstatus in `brdrq_state`.

Mogelijke waarden zijn onder meer:

| `brdr_evaluation` | Interpretatie |
| :--- | :--- |
| `no_change` | brdr beoordeelt dat de geometrie niet hoeft te wijzigen. |
| `prediction_unique`, `prediction_unique_full` | Er is een unieke kandidaatvoorspelling gevonden; `full` wijst op volledige referentie-overlap. |
| `equality_by_id`, `equality_by_full_reference`, `equality_by_id_and_full_reference` | brdr vindt gelijkheid op basis van ID, volledige referentie-overlap, of beide. |
| `to_check_prediction_full`, `to_check_prediction_multi`, `to_check_prediction_multi_full` | Er zijn kandidaten, maar menselijke controle is nodig. |
| `to_check_original`, `to_check_no_prediction` | De originele geometrie of het ontbreken van een voorspelling vraagt controle. |
| `not_evaluated` | Er is geen volledige evaluatiefase uitgevoerd of geen bruikbare evaluatiewaarde beschikbaar. |

Als je alleen `not_evaluated` ziet, is dat meestal verwacht bij `PREDICTIONS=NO_PREDICTIONS`. Autocorrectborders voert dan een snelle berekening uit voor de opgegeven `RELEVANT_DISTANCE` en doorloopt niet de volledige evaluatie en selectie van alle voorspellingen. Kies `PREDICTIONS=PREDICTIONS` als je de brdr-evaluaties van kandidaatvoorspellingen wil gebruiken.

## Gebruik buiten QGIS, bijvoorbeeld FME

Autocorrectborders is een QGIS Processing-algoritme rond de Python-bibliotheek `brdr`. Voor FME, ETL-pijplijnen of andere software is de aanbevolen integratie daarom om `brdr` rechtstreeks aan te roepen, bijvoorbeeld via een FME PythonCaller of een custom transformer.

Dat vermijdt een onnodige afhankelijkheid van QGIS en brdrQ in een geautomatiseerde datastroom. De bulklogica van Autocorrectborders kan inhoudelijk gereproduceerd worden door `brdr` met dezelfde conceptuele parameters aan te roepen: thematische geometrie, referentiegeometrie, relevante afstand, prediction-instellingen, open-domainstrategie, snapstrategie en evaluatiestrategie. brdrQ blijft vooral de kant-en-klare QGIS-interface en QGIS-workflow voor die functionaliteit.

Er is geen aparte brdrQ-API die je vanuit FME moet aanspreken. Als je een API-gebaseerde integratie nodig hebt, bouw je die best als een lichte service rond `brdr` zelf.

## Voorbeeldgebruik
Je kan Autocorrectborders uitvoeren vanuit de Python-console van QGIS of vanuit een script. Parameters die je weglaat, krijgen hun standaardwaarde.

De keuzelijst-parameters (`ENUM_...`, `PREDICTIONS`, `..._STRATEGY`) verwachten de **positie** (index, vanaf 0) van de optie in de lijst. Toon de actuele lijsten met:

```python
processing.algorithmHelp("brdrqprovider:brdrqautocorrectborders")
```

::: {.callout-warning}
De lijst van referentiebronnen wordt deels uit online diensten gelezen (GRB-collecties, ADPF-jaren, Nederlandse BRK-collecties). De index van een on-the-fly referentie kan dus wijzigen tussen brdrQ-versies of na verloop van tijd. Index `0` is altijd `LOCREF`. Voor scripts die moeten blijven werken, gebruik je `LOCREF` met een referentielaag die je zelf voorbereidde, of controleer je de index eerst met `processing.algorithmHelp`.
:::

```python
import processing

params = {
    "INPUT_THEMATIC": "themelayer",          # laagnaam, laag-id of pad
    "COMBOBOX_ID_THEME": "theme_identifier", # uniek ID-veld
    "ENUM_REFERENCE": 0,                     # 0 = LOCREF (lokale referentielaag)
    "INPUT_REFERENCE": "referencelayer",
    "COMBOBOX_ID_REFERENCE": "CAPAKEY",      # uniek ID-veld van de referentie
    "RELEVANT_DISTANCE": 2,                  # meter
    "PREDICTIONS": 0,                        # 0 = NO_PREDICTIONS, 1 = PREDICTIONS
    "PREDICTION_STRATEGY": 1,                # 0 = ALL, 1 = BEST, 2 = ORIGINAL
    "FULL_REFERENCE_STRATEGY": 2,            # 0 = ONLY_, 1 = PREFER_, 2 = NO_FULL_REFERENCE
    "ENUM_PROCESSOR": 0,                     # 0 = AlignerGeometryProcessor
    "ENUM_OD_STRATEGY": 3,                   # 0 = EXCLUDE, 1 = AS_IS, 2 = SNAP_INNER_SIDE, 3 = SNAP_ALL_SIDE
    "ENUM_SNAP_STRATEGY": 1,                 # zie processing.algorithmHelp
    "THRESHOLD_OVERLAP_PERCENTAGE": 50,
    "REVIEW_PERCENTAGE": 10,
    "WORK_FOLDER": "D:/gis/brdrq_output",    # gebruik een volledig pad in scripts
    "PROCESS_IN_BATCHES": False,              # zet aan om in batches te verwerken
    "GENERATE_CORRECTION_LAYER": True,
    "LOAD_OUTPUT_LAYERS": True,
    "ADD_METADATA": True,
    "ADD_ATTRIBUTES": True,
    "SHOW_INTERMEDIATE_LAYERS": False,
    "LOG_INFO": False,
}

result = processing.run("brdrqprovider:brdrqautocorrectborders", params)
```

## Tips

- Zet `PREDICTIONS` aan voor de beste resultaten. Dan wordt het volledige bereik van `RELEVANT_DISTANCE` geanalyseerd (FULL SCAN) en worden de beste stabiele resultaten gekozen. Nadeel: trager.

- Analyseer je thematische dataset en probeer inzicht te krijgen in de afwijking (precisie en accuratesse t.o.v. referentie):
  - Waar komt de thematische data vandaan?
  - Wanneer is ze aangemaakt?
  - Op basis van welke referentiegrenzen werd ze getekend?
  - Welke tekenregels/nauwkeurigheid werden toegepast (bv. 0.5 m)?

Dit helpt om een passende `RELEVANT_DISTANCE` te kiezen.

- De thematische laag moet in een geprojecteerd CRS met meter als eenheid staan. Het resultaat wordt in dat CRS berekend; een lokale referentielaag in een ander CRS wordt automatisch geherprojecteerd.
- Thematische grenzen met 1 of enkele referentiepolygonen worden meestal in seconden verwerkt. Voor zeer grote gebieden (~1000+ referentiepolygonen) kan de berekening minuten duren.
- In de praktijk zijn grote afbakeningen soms ruwer getekend, waardoor een hogere `RELEVANT_DISTANCE` nodig is (bv. >10 m):
  - `OD-strategy EXCLUDE`: volledig open domein uitsluiten
  - `OD-strategy AS_IS`: bedekt open domein ongewijzigd meenemen
  - `OD-strategy SNAP_INNER_SIDE`: open domein behouden, randen naar binnenzijde verplaatsen
  - `OD-strategy SNAP_ALL_SIDE`: open domein behouden, randen naar binnen- en buitenzijde verplaatsen

## Uitvoervelden

De velden in de uitvoerlagen (`brdr_area`, `brdr_stability`, `brdr_prediction_score`, `brdr_evaluation`, `brdrq_state`, …) worden uitgelegd op een aparte pagina: [Uitvoervelden](output-attributes.qmd). Ze somt elk veld op, wanneer je het krijgt en wat je ermee kunt doen.
