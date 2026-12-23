---
title: "GRB Updater (Flanders)"
lang: nl
---

# GRB Updater (AutoUpdateBorders): GRB-uitgelijnde data bijwerken

*Enkel Vlaanderen.* Het GRB (de grootschalige referentiekaart van Vlaanderen) verandert voortdurend. Data die enkele jaren geleden op het GRB werd uitgelijnd, past niet meer op het actuele GRB. De GRB Updater lijnt die data opnieuw uit op het **actuele** GRB.

Nieuw met brdrQ? Lees eerst [Begrippen](concepts.qmd).

<img src="../figures/autoupdateborders.png" width="50%" />

## Beschrijving

`AutoUpdateBorders` is een QGIS-processing script om geometrieen die uitgelijnd zijn op een oude GRB-referentielaag (Vlaanderen) automatisch te updaten naar een nieuwere GRB-referentielaag. Het gebruikt voorspellingen om de resulterende uitgelijnde geometrie te bepalen. Wanneer meerdere voorspellingen gevonden worden, kan je kiezen tussen ALLE voorspellingen, de BESTE voorspelling, of de ORIGINELE geometrie (voor verdere analyse).

Omdat **AutoUpdateBorders** beschikbaar is als QGIS Processing-algoritme, kan het ook gebruikt worden in de QGIS
Model Designer.

## Snel starten

1. Gebruik een thematische laag die al op een oudere GRB-referentiesituatie uitgelijnd is.
2. Kies het juiste GRB-referentietype voor de update.
3. Gebruik `PREDICTION_STRATEGY=BEST` voor een productiegerichte update, of `ALL` wanneer je eerst alle kandidaten wil inspecteren.
4. Kies of je workflow de directe `brdrQ_RESULT_`/`brdrQ_DIFF_`-output gebruikt, of de optionele `CORRECTION_`-reviewlaag.
5. Zet in Model Designer `LOAD_OUTPUT_LAYERS=False` wanneer dit algoritme alleen een tussenstap is.

## Hoe werkt het?

1. brdrQ leest de GRB-versiedatum (`last_version_date`) van elk object uit het [brdr_metadata-veld](#brdr_metadata-veld). De datum staat in `brdr_observations`, niet in `brdr_metadata`.
2. Het vraagt aan de GRB-dienst welke GRB-objecten van het gekozen type veranderden **sinds de oudste van die datums**, en houdt alleen de objecten over die binnen de relevante afstand van zo'n verandering liggen. Zonder bruikbare datums wordt elk object verwerkt.
3. Voor die objecten berekent het het resultaat op de relevante afstand. Een object waarvan het resultaat gelijk is aan de huidige geometrie krijgt `brdr_evaluation = no_change`.
4. Voor de andere objecten berekent en evalueert het predictions voor elke afstand van 0 tot de relevante afstand (stappen van 10 cm), en vergelijkt ze met de vorige uitlijning uit `brdr_metadata`. Een resultaat dat dezelfde GRB-objecten bedekt als vroeger (`equality_...`) is het meest betrouwbaar.

## Parametergids

Het toolvenster toont eerst de **basisparameters**; alle andere parameters staan in het ingeklapte deel **Advanced Parameters** (klik erop om uit te klappen). Verschillende parameters werken zoals in Autocorrectborders; de uitleg hieronder focust op wat ze betekenen voor een update.

| Niveau | Parameters |
|---|---|
| **Basis** (altijd zichtbaar) | Thematic layer, Thematic ID (unique), Reference (GRB), Relevant distance (m), Metadata field |
| **Geavanceerd** | Prediction strategy, Full reference strategy, Processor, Open domain strategy, Snap strategy, Threshold overlap (%), Review percentage (%), Generate CORRECTION layer, Generate NOT_CHANGED layer, Load created layers in QGIS project, Work folder |
| **Expert** (laatst; debug) | Write extra brdr log |

Het [UI-niveau](settings.md) verbergt in deze tool geen parameters: elke parameter blijft beschikbaar in het venster, in modellen en in `processing.run`, zodat een opgeslagen model nooit een waarde verliest. Een parameter die je niet meegeeft, houdt de waarde van je laatste run (of de standaardwaarde), en het logboek van elke run toont de waarden die gebruikt zijn voor de geavanceerde en expert-parameters (`Advanced parameters used: ...`).

### Thematic layer
De laag met objecten die eerder op het GRB uitgelijnd werden. Polygonen, lijnen of punten, in een geprojecteerd CRS in meter (Belgian Lambert 72 of 2008). Vink `Alleen geselecteerde objecten` aan om alleen de geselecteerde objecten bij te werken. Je inputlaag wordt nooit aangepast.

### Thematic ID (unique)
Een veld met een unieke, ingevulde waarde voor elk object. De tool stopt en somt lege of dubbele waarden op. Gebruik hetzelfde ID als in je productiedata, zodat je de update daar kunt terugbrengen.

### Reference (GRB)
De GRB-laag die je data volgt. De lijst wordt uit de GRB-dienst gelezen.

| Keuze | Wanneer gebruiken? |
| :--- | :--- |
| `ADP` (administratieve percelen) | Data getekend op percelen: perceelsgebonden zones, vergunningen, eigendom, … De meest gebruikte keuze. |
| `GBG` (gebouwen) | Data getekend op gebouwen. |
| `KNW` (kunstwerken) | Data getekend op bruggen, tunnels, muren, … |
| `WBN` (wegbaan), `WGO` (wegopdeling), andere types | Data getekend op deze GRB-lagen. |

**Impact:** kies het type waarop je data uitgelijnd werd. Een verkeerd type vindt andere wijzigingen en trekt je grenzen naar andere objecten.

### Relevant distance (m)
Standaard 3 m. Twee rollen:

* **Welke objecten gecontroleerd worden**: alleen objecten binnen deze afstand van een GRB-wijziging worden verwerkt.
* **Hoe ver grenzen mogen verschuiven**: de maximale afstand van de predictions (alle afstanden van 0 tot deze waarde worden berekend, in stappen van 10 cm).

| Keuze | Effect |
| :--- | :--- |
| klein (1–2 m) | Alleen kleine GRB-correcties worden gevolgd; minder objecten gecontroleerd; sneller. |
| middel (2–5 m) | Typische GRB-updates (opnieuw ingemeten perceelsgrenzen) worden gevolgd. Goed vertrekpunt. |
| groot (> 5 m) | Ook grote GRB-wijzigingen worden gevolgd (nieuwe perceelsplitsingen, hertekende gebouwen), maar meer alternatieven en meer na te kijken. |

### Prediction strategy
Wat er in de uitvoer komt als een object meer dan één prediction heeft.

| Keuze | Wat gebeurt er? | Wanneer gebruiken? |
| :--- | :--- | :--- |
| `BEST` (standaard) | Eén resultaat per object: de prediction met de hoogste score. | Productie. |
| `ALL` | Elke prediction wordt een rij (meerdere rijen per `brdr_id`). Geen `CORRECTION_`-laag. | Analyse van moeilijke gevallen. |
| `ORIGINAL` | Bij meer dan één prediction blijft de huidige geometrie behouden (`to_check_original`). | Als je alleen zekere updates automatisch wilt laten toepassen. |

### Full reference strategy
Hoeveel gewicht een prediction krijgt die volledig uit hele GRB-polygonen bestaat (bijvoorbeeld precies drie volledige percelen).

| Keuze | Wat gebeurt er? | Wanneer gebruiken? |
| :--- | :--- | :--- |
| `ONLY_FULL_REFERENCE` | Alleen full-reference-predictions blijven over; anders blijft de huidige geometrie behouden. | Data die uit hele percelen moet bestaan. |
| `PREFER_FULL_REFERENCE` | Full-reference-predictions krijgen +50 op hun score en winnen meestal. | Data die meestal hele percelen volgt. |
| `NO_FULL_REFERENCE` (standaard) | Geen voorkeur; stabiliteit en de vergelijking met de vorige uitlijning tellen. | Data die door percelen snijdt. |

### Processor, Open domain strategy, Snap strategy, Threshold overlap (%)

::: {.callout-warning}
In deze versie worden deze vier instellingen getoond, maar **niet gebruikt** door de GRB Updater: de update gebruikt altijd de standaardwaarden van brdr (`AlignerGeometryProcessor`, `SNAP_ALL_SIDE`, `PREFER_VERTICES`, 50 %). Werd je data met andere instellingen uitgelijnd, dan kan de update ook objecten veranderen waar het GRB niet veranderde.
:::

### Metadata field {#brdr_metadata-veld}
- **Wat het is**: het veld met de vorige uitlijning die brdrQ schreef toen de data eerder uitgelijnd werd: door een eerdere run van AutoUpdateBorders (die altijd `brdr_metadata` en `brdr_observations` schrijft), of door Autocorrectborders met `Add METADATA to output` aan. Beide velden zeggen welke GRB-objecten het object bedekte. Alleen `brdr_observations` heeft ook de **datum** van de GRB-versie waarop het object uitgelijnd werd (`last_version_date`); `brdr_metadata` heeft geen datum.
- **Waarom het belangrijk is**: met een datum lijnt de GRB Updater alleen de objecten opnieuw uit die in de buurt liggen van GRB-wijzigingen **sinds** die datum. Alle andere objecten blijven zoals ze zijn; dat is sneller en vermijdt onnodige wijzigingen. De bewaarde GRB-objecten dienen ook om een update te herkennen die dezelfde percelen bedekt als vroeger (`equality_by_id`), die je met vertrouwen kunt aanvaarden.

| Keuze | Wat gebeurt er? |
| :--- | :--- |
| `brdr_observations` | Alleen objecten bij GRB-wijzigingen sinds hun datum worden verwerkt; resultaten worden vergeleken met de vorige uitlijning. |
| `brdr_metadata` (standaard) | Resultaten worden vergeleken met de vorige uitlijning, maar er is geen datum: **elk** object wordt getoetst aan het actuele GRB. Het log zegt dat, en verwijst naar `brdr_observations` als je laag dat veld heeft. |
| leeg, een ontbrekend veld, of objecten zonder bruikbare datum | **Elk** object wordt opnieuw op het actuele GRB uitgelijnd, zonder vergelijking. Dat werkt ook, maar duurt langer en kan ook objecten veranderen waar het GRB niet veranderde. |

**Metadata uit eerdere bestanden.** brdrQ leest ook `brdr_metadata` die in een bestand bewaard werd: JSON-tekst die twee keer gecodeerd werd (oudere GeoPackage-exports) en Python-tekst (`{'a': 1}`) worden omgezet. Een waarde die niet bruikbaar is wordt genegeerd, met een waarschuwing in het log: tekst die geen JSON is (bijvoorbeeld afgekapt op 254 tekens door een tekstveld van een Shapefile; een Shapefile kort ook de veldnaam in tot `brdr_metad`), JSON die geen brdr-metadata is, of metadata van een brdr-versie vóór 0.15.4. Het object wordt dan uitgelijnd zonder vorige uitlijning.

### Work folder
Map voor de uitvoerbestanden en het log van elke run: `<werkmap>/brdrqautoupdateborders/<datum-tijd>/`. Standaard `brdrQ`. Een relatief pad komt in de map van je QGIS-project (of je persoonlijke map als het project niet bewaard is). Kan er niet in de map geschreven worden, dan wordt een tijdelijke map gebruikt, met een waarschuwing. Zie [Waar staat mijn uitvoer?](concepts.qmd#output-location).

### Review percentage (%)
Standaard 10. In de `CORRECTION_`-laag krijgt een update die een object meer dan dit percentage verandert (`brdr_sym_diff_area_index_perc`) `to_review` in plaats van `auto_updated`. Lager = meer na te kijken, hoger = meer automatisch aanvaard. Het verandert de geometrie niet.

### Generate CORRECTION layer (review workflow)
Standaard aan. Maakt de `CORRECTION_`-laag: een kopie van je laag met de update toegepast en de velden `brdrq_state`, `brdrq_original_wkt`, `brdr_evaluation`, `brdr_metadata` en het veranderingspercentage. Zet het uit als je alleen `brdrQ_RESULT_` en `brdrQ_DIFF_` gebruikt. Wordt niet gemaakt met `Prediction Strategy = ALL`.

### Load created layers in QGIS project
Standaard aan. Zet het uit in Model Designer als de uitvoer naar een volgende stap gaat en niet in het lagenpaneel moet verschijnen.

### Review in FeatureAligner
Met **Load created layers in QGIS project** aan biedt de berichtenbalk na de run een knop **Nakijken in FeatureAligner** aan, met de GRB-laag van de run als referentie. Werking zoals bij [Autocorrectborders](autocorrectborders.md#review-in-featurealigner).

### Write extra brdr log
Standaard uit. Schrijft het gedetailleerde brdr-log naar een bestand in de werkmap, om uit te zoeken waarom een object (niet) bijgewerkt werd. Ook als deze instelling uit staat, toont het logtabblad waarschuwingen van brdr (bijvoorbeeld weggelaten Z/M-waarden), samengevat in één waarschuwing per soort.

## Aanbevolen presets
- **Stabiele productie-update**: `PREDICTION_STRATEGY=BEST`, `FULL_REFERENCE_STRATEGY=PREFER_FULL_REFERENCE`, `Relevant Distance=3-5`.
- **Strikte grens-QA**: `FULL_REFERENCE_STRATEGY=ONLY_FULL_REFERENCE`, lagere `REVIEW_PERCENTAGE`, voorzichtige afstand.
- **Analyse van ambiguiteit**: `PREDICTION_STRATEGY=ALL`, hogere afstand, `LOG_INFO=True`.
- **Veilige fallback**: `PREDICTION_STRATEGY=ORIGINAL` wanneer het behouden van de brongeometrie beter is dan een onzekere verschuiving.
- **Enkel directe output**: `GENERATE_CORRECTION_LAYER=False` wanneer verdere verwerking alleen `brdrQ_RESULT_` en `brdrQ_DIFF_` gebruikt.
- **Tussenstap in Model Designer**: `LOAD_OUTPUT_LAYERS=False` zodat volgende modelstappen de outputs kunnen gebruiken zonder de QGIS-lagenlijst te vullen met tussenlagen.


### Uitvoerparameters

Met `LOAD_OUTPUT_LAYERS=True` genereert het script een groep in de QGIS-lagenlijst. De laagnamen krijgen een suffix volgens dit patroon: `_<reference>_<timestamp>`.

Met `LOAD_OUTPUT_LAYERS=False` worden dezelfde outputs gemaakt en aan QGIS Processing teruggegeven, maar niet automatisch in het project geladen. Dit is nuttig wanneer AutoUpdateBorders een tussenstap is in Model Designer.

Met `LOAD_OUTPUT_LAYERS=False` worden de uitvoerbestanden nog altijd naar de werkmap geschreven (en kunnen daar bestanden overschrijven), zie [Bestanden blijven op schijf](concepts.qmd#output-files-on-disk). Bevat het resultaat meerdere geometrietypes, dan wordt het gesplitst in één laag per type; de `RESULT`-output is de laag met de hoogste dimensie, zie [Gemengde geometrietypes in het resultaat](concepts.qmd#mixed-geometry-result).

De belangrijkste outputlagen zijn:

* `<GRB-type>_...` (bijvoorbeeld `ADP_...`): de actuele GRB-referentielaag voor het gebied van je data (voor weergave een tweede keer gedownload). Alleen toegevoegd met `LOAD_OUTPUT_LAYERS=True`.
* `brdrQ_RESULT_...`: resulterende geometrieen na update.
* `brdrQ_DIFF_...`: verschillen (+ en -) tussen originele en resulterende geometrie.
* `brdrQ_DIFF_PLUS_...`: verschillen (+).
* `brdrQ_DIFF_MIN_...`: verschillen (-).
* optioneel `CORRECTION_...`: workflowlaag op basis van de thematische laag, met aangepaste geometrieen en `brdrq_state` voor review.
* optioneel `NOT_CHANGED_...`: de objecten die niet veranderd zijn, zie hieronder.

AutoUpdateBorders voegt **altijd** de velden `brdr_metadata` en `brdr_observations` toe aan de resultaten (er is geen optie om ze uit te zetten). `brdr_observations` bevat de datum van de GRB-versie waarop elk object werd uitgelijnd, zodat de volgende run het kan gebruiken als [brdr_metadata-veld](#brdr_metadata-veld) en alleen de objecten bijwerkt waar het GRB sindsdien veranderde. Behoud deze velden wanneer je de resultaten in je eigen data overneemt. Zie [Metadata](concepts.qmd#metadata-brdr_metadata).

De `brdrQ_RESULT_`- en `brdrQ_DIFF_`-lagen zijn de primaire tooloutput. Je kan die rechtstreeks gebruiken zonder iets met de `CORRECTION_`-laag te doen.

De `CORRECTION_`-laag wordt alleen aangemaakt wanneer `GENERATE_CORRECTION_LAYER=True` en de output een gekozen resultaat per feature bevat. Gebruik `PREDICTION_STRATEGY=ALL` voor analyse van ambiguiteit. In die modus wordt geen `CORRECTION_`-laag aangemaakt omdat de output alle kandidaatvoorspellingen bevat in plaats van een reviewbaar updatevoorstel per feature.

### NOT_CHANGED-laag (optioneel)

Met `GENERATE_NOT_CHANGED_LAYER=True` (geavanceerde parameter, standaard uit) voegt de tool een laag `NOT_CHANGED_...` toe met de objecten van je thematische laag die volgens het actuele GRB niet veranderd zijn. Dat zijn de objecten met `brdrq_state = not_changed`, plus de objecten die niet geraakt worden door GRB-wijzigingen (`brdr_evaluation = not_evaluated`). De objecten behouden hun **originele** attributen en geometrie, zodat je met de laag ziet welke delen van je data nog up-to-date zijn. Als er niets veranderd is in het GRB, zitten alle invoerobjecten in deze laag. De log toont hoeveel objecten onveranderd en hoeveel veranderd zijn. Met `LOAD_OUTPUT_LAYERS=False` wordt de laag teruggegeven als output `OUTPUT_NOT_CHANGED`, maar niet in het project geladen. Met de optie uit zijn de outputs zoals voorheen.

## Workflowkeuzes

Voor directe verwerking gebruik je `brdrQ_RESULT_...` als geactualiseerde geometrielaag en de `brdrQ_DIFF_...`-lagen voor QA, rapportering of filtering. Zet `GENERATE_CORRECTION_LAYER` uit wanneer de extra reviewlaag niet gebruikt wordt. Zet in Model Designer ook `LOAD_OUTPUT_LAYERS=False` wanneer de volgende modelstap de output gebruikt en de lagen niet in het project moeten verschijnen.

Voor review in QGIS zet je de `CORRECTION_`-laag aan en gebruik je `brdrq_state` om te bepalen welke features menselijke aandacht vragen. De waarden hebben dezelfde workflowbetekenis als bij Autocorrectborders: `auto_updated` is automatisch toegepast, `to_review` vraagt controle, `to_update` moet nog manueel behandeld worden, en `manual_updated` wordt door FeatureAligner gezet na het opslaan van een gekozen voorspelling.

## Voorbeeldgebruik

Voorbeeld in Python:

```python
import processing

# De keuzelijst-parameters verwachten de positie (index) van de optie; toon de
# lijsten met processing.algorithmHelp("brdrqprovider:brdrqautoupdateborders").
# De GRB-types worden uit de GRB-dienst gelezen: controleer ENUM_REFERENCE daar.
output = processing.run(
    "brdrqprovider:brdrqautoupdateborders",
    {
        "INPUT_THEMATIC": "themelayer",
        "COMBOBOX_ID_THEME": "theme_identifier",
        "ENUM_REFERENCE": 0,                  # GRB-type, bv. ADP (administratieve percelen)
        "METADATA_FIELD": "brdr_metadata",    # leeg: alle objecten worden opnieuw uitgelijnd
        "RELEVANT_DISTANCE": 5,               # meter
        "WORK_FOLDER": "D:/gis/brdrq_output", # gebruik een volledig pad in scripts
        "ENUM_OD_STRATEGY": 3,                # 0 = EXCLUDE, 1 = AS_IS, 2 = SNAP_INNER_SIDE, 3 = SNAP_ALL_SIDE
        "ENUM_SNAP_STRATEGY": 1,
        "ENUM_PROCESSOR": 0,                  # 0 = AlignerGeometryProcessor
        "THRESHOLD_OVERLAP_PERCENTAGE": 50,
        "REVIEW_PERCENTAGE": 10,
        "GENERATE_CORRECTION_LAYER": True,
        "LOAD_OUTPUT_LAYERS": True,
        "PREDICTION_STRATEGY": 1,             # 0 = ALL, 1 = BEST, 2 = ORIGINAL
        "FULL_REFERENCE_STRATEGY": 2,         # 0 = ONLY_, 1 = PREFER_, 2 = NO_FULL_REFERENCE
        "LOG_INFO": False,
    },
)
```

## Uitvoervelden

De velden in de uitvoerlagen worden uitgelegd op een aparte pagina: [Uitvoervelden](output-attributes.qmd). Voor de GRB Updater zijn vooral de velden in [Vergelijking met de vorige uitlijning](output-attributes.qmd#comparison-with-metadata) nuttig: ze vertellen of een object nog dezelfde GRB-objecten bedekt als vroeger.
