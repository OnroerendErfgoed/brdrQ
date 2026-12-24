---
title: "FeatureAligner"
lang: nl
---

# FeatureAligner: objecten één voor één uitlijnen

FeatureAligner is een paneel naast de kaart. Je kiest een object, brdrQ berekent de mogelijke resultaten ("predictions") ervoor, en jij kiest welke je behoudt. Gebruik het om:

* enkele objecten manueel uit te lijnen, met volledige controle over het resultaat;
* de objecten af te handelen die [Autocorrectborders](autocorrectborders.md) in zijn `CORRECTION_`-laag als `to_review` of `to_update` markeerde.

Nieuw met brdrQ? Lees eerst [Begrippen](concepts.qmd), vooral [relevante afstand](concepts.qmd#relevant-distance) en [predictions](concepts.qmd#predictions-and-evaluation).

::: {.callout-warning}
`Save geometry` schrijft de gekozen geometrie **rechtstreeks in je laag en bewaart ze**. Er is geen aparte stap "bewerkingen opslaan" en het kan niet met Ctrl+Z ongedaan worden gemaakt (gebruik `Restore original` om terug te gaan). Standaard vraagt brdrQ eerst om bevestiging. Werk op een kopie (bijvoorbeeld de `CORRECTION_`-laag van Autocorrectborders) als je de originele data wil behouden.
:::

## Video

{{< video src="../figures/brdrQ_featurealigner.mp4" muted width="600" height="400" title="BrdrQ FeatureAligner Demo" >}}

## Stap voor stap

<img src="../figures/featurealigner.png" width="50%" />

1. Klik op **FeatureAligner** in de brdrQ-werkbalk (of `Vector` → `brdrQ`). Het paneel opent rechts. Het is ingedeeld in vijf genummerde stappen, van boven naar onder (de knop **Docs** rechtsboven opent deze pagina):
2. **1. Layer**: kies je **laag**. Ze moet een geprojecteerd CRS in meter hebben en mag **niet** in bewerkingsmodus staan.
3. **2. Feature(s)**: kies de object(en) waarmee je wil werken, op een van deze manieren:
   * kies een object uit de lijst **Features** (gebruik het filtervak om te zoeken);
   * klik op `Select feature(s) on map` en klik een of meer objecten aan op de kaart.

   Klik daarna op een object in de lijst. brdrQ zoomt ernaartoe, laadt de referentie errond en berekent de predictions (de voortgangsbalk staat in stap 4).
4. **3. Reference & distance**: toont de **referentie** waarop de objecten worden uitgelijnd en de **maximale relevante afstand**. Klik op de referentie (of op **Change...**) om de [instellingen](#instellingen) te openen en een andere referentie of andere uitlijningsinstellingen te kiezen. Sluit het instellingenvenster om ze te gebruiken.
5. **4. Predictions**: de predictions van het gekozen object verschijnen in de lijst, met de relevante afstand van elke prediction. Bekijk ze op de kaart: klik ze aan in de lijst, of verschuif de schuifbalk of het afstandsvak (**Relevant distance**) om het resultaat voor eender welke afstand te zien.
6. **5. Save**: zie je het resultaat dat je wil, klik dan op **`Save geometry`**. brdrQ vraagt "De geometrie bewaren in laag '...'?" (vink **Niet meer vragen** aan, of gebruik de [instelling](settings.md), om die vraag over te slaan). Daarna wordt de geometrie in je laag geschreven en tonen de berichtenbalk en de statusregel `Geometrie bewaard in laag '...'`. Heeft de laag een veld `brdrq_state`, dan wordt dat `manual_updated`.
7. Van gedachten veranderd? Klik op **`Restore original`** (ook in stap 5) om de originele geometrie terug te zetten (hier wordt niet om bevestiging gevraagd). De originele geometrie komt uit het veld `brdrq_original_wkt` als de laag dat heeft, anders is het de ongewijzigde geometrie van deze sessie. Heeft de laag een veld `brdrq_state`, dan wordt dat `to_update`.

Onder stap 5 toont het paneel een **statusregel** met de laatste melding van brdrQ (bijvoorbeeld hoeveel objecten er in de lijst staan, of waarom iets niet lukte). Een fout staat in het rood. Beweeg de muis over de regel om de volledige melding te lezen. Twee delen onder de statusregel staan standaard ingeklapt, zodat het paneel kort blijft; klik op hun titel om ze te openen of te sluiten (brdrQ onthoudt je keuze in je QGIS-profiel):

* **More tools**: `Plot` toont een grafiek van de wijziging (m²) tegenover de relevante afstand (de vlakke delen van de grafiek zijn de stabiele resultaten, de predictions), `Visualize` toont de predictions naast elkaar, `WKT` toont de geometrie van de gekozen prediction als tekst en `Select partial area on map` beperkt de uitlijning tot een deel van het object. Zolang een deelgebied actief is, opent dit deel vanzelf en vermeldt de titel *(partial area active)*.
* **Log**: de technische meldingen van de laatste berekening, met meer detail dan de statusregel.

<!-- Partial area: hidden while PARTIAL_AREA_ENABLED = False in plugin/brdrq/brdrq_dockwidget_featurealigner.py.
Restore this section, and this bullet in step 4 of the step-by-step list, when the feature is switched on again:
   * klik op `Select partial area on map` en teken een polygoon: alleen het deel van het object binnen die polygoon wordt uitgelijnd. Zie [Deelgebied](#deelgebied).

## Deelgebied: slechts een deel van een object uitlijnen {#deelgebied}

Soms moet maar één kant van een object de referentie volgen: bijvoorbeeld de grens met een straat die recent opnieuw werd opgemeten, terwijl de rest van de omtrek klopt en moet blijven zoals ze is. Met een **deelgebied** (partial area) zeg je aan brdrQ waar het de geometrie mag wijzigen.

**Zo gebruik je het**

1. Kies je laag en klik op **`Select partial area on map`**.
2. Teken op de kaart een polygoon rond het deel dat mag wijzigen: klik om punten toe te voegen. Sluit af met een **dubbelklik** of **`Enter`** (minstens 3 punten).
3. De polygoon blijft in het groen zichtbaar op de kaart. Alle objecten van de laag die de polygoon raken, verschijnen in de lijst **Features**. Is er maar één, dan wordt dat meteen geselecteerd.
4. Klik op een object in de lijst. De predictions worden zoals gewoonlijk berekend, maar alleen voor het deel van het object binnen het deelgebied.
5. Bewaar of reset de geometrie zoals gewoonlijk.

**Wat er met het object gebeurt**

* Het deel van het object **binnen** het deelgebied wordt uitgelijnd op de referentie.
* Het deel **buiten** het deelgebied blijft ongewijzigd en wordt weer samengevoegd met het uitgelijnde deel. Het resultaat is één geometrie, die je zoals gewoonlijk bewaart.
* brdrQ kijkt naar de referentie rond het deelgebied (binnen de relevante afstand), zodat het uitgelijnde deel aansluit op de referentie net buiten de polygoon.
* Een object dat het deelgebied niet raakt, kan niet berekend worden: de log toont *"Selected feature does not intersect the partial processing area."*

**Het deelgebied verwijderen**

Zolang er een deelgebied actief is, heet de knop **`Reset partial area`**. Klik erop om het deelgebied te verwijderen: de volgende berekening gebruikt weer het hele object. Het deelgebied verdwijnt ook als je een andere laag kiest of de FeatureAligner sluit.

**Tips**

* Teken de polygoon iets ruimer dan de grens die je wil wijzigen, maar blijf weg van de grenzen die ongewijzigd moeten blijven.
* Een deelgebied is handig voor grote objecten (bijvoorbeeld lange wegen of grote percelen): alleen het deel waaraan je werkt, wordt berekend.
* Het deelgebied geldt voor elk object dat je berekent zolang het actief is. Verwijder het als je weer hele objecten wil uitlijnen.

-->

## Een object uit een bulkrun openen {#review-from-bulk}
Na [Autocorrectborders](autocorrectborders.md#review-in-featurealigner) of de [GRB Updater](autoupdateborders.md#review-in-featurealigner) opent de knop **Nakijken in FeatureAligner** in de berichtenbalk het paneel op het object dat je moet nakijken, met de referentie van die run.

## Instellingen {#instellingen}

<img src="../figures/featurealigner_settings.png" width="50%" />

Klik op **Settings** in het paneel. De instellingen worden onthouden in je QGIS-project en in je QGIS-gebruikersprofiel. Een wijziging geldt voor de volgende berekening: klik opnieuw op het object om te herberekenen.

#### Eenvoudig en Geavanceerd {#instellingen-niveaus}
Wat het venster toont, hangt af van het **UI level** in de [brdrQ Settings](settings.md):

| Instelling | Eenvoudig | Geavanceerd |
| :--- | :---: | :---: |
| Reference layer, Local reference layer en zijn ID | getoond | getoond |
| Maximal relevant distance (m) | getoond | getoond |
| OpenDomain Strategy, FullReference Strategy, Processing - algorithm, Snap Strategy, Threshold value (%), Add brdr_metadata | verborgen | getoond |

In *Eenvoudig* eindigt het venster met de regel "Basisinstellingen worden getoond. Wijzig dit in de brdrQ-instellingen." Een verborgen instelling behoudt haar opgeslagen waarde (of de standaardwaarde als je ze nooit instelde), zodat een ander niveau je resultaten nooit verandert. Wijzig je het niveau terwijl het paneel open staat, dan volgt het instellingenvenster meteen. Het paneel zelf (schuifbalk, voorspellingen, Save en Reset) is op beide niveaus gelijk.

### Reference layer, Local reference layer en zijn ID
Waarop de objecten uitgelijnd worden. Zie [Referentiebronnen](concepts.qmd#reference-sources) en de [referentiekeuzes van Autocorrectborders](autocorrectborders.md#reference).

| Keuze | Wat gebeurt er? |
| :--- | :--- |
| `LOCREF` | Een laag uit je project. Vul de lokale referentielaag en haar unieke ID in. Een laag in een ander CRS wordt meteen geherprojecteerd naar het CRS van de thematische laag. |
| een on-the-fly bron (GRB, ADPF, kadastrale percelen, BRK, OSM) | De referentie rond het geselecteerde object wordt gedownload telkens je een object berekent. Vraagt een internetverbinding. |

#### Je eigen WFS-referenties {#wfs-references}
Je kunt een WFS-service bewaren als een eigen referentiekeuze:

1. Voeg de WFS-laag toe aan je QGIS-project (**Laag > Laag toevoegen > WFS-laag toevoegen**). Gebruik een QGIS-authenticatieconfiguratie als de service een login vraagt: brdrQ leest de objecten via de QGIS-laag, dus de proxy- en authenticatie-instellingen van QGIS blijven werken.
2. Open de brdrQ Settings, tabblad **Reference sources** (de knop **Reference sources...** naast de referentielijst in de **Settings** van de FeatureAligner opent het). Kies bij **WFS layer** de laag (enkel WFS-lagen van het project staan in de lijst) en bij **WFS unique ID** het unieke ID-veld. Geef een naam bij **WFS reference name** en klik op **Save as reference**.
3. De keuze `WFS - <naam>` verschijnt in de referentielijst, na de ingebouwde keuzes (ze staat onder **My WFS layers** en kan daar worden uitgeschakeld). Selecteer ze in de **Settings** van de FeatureAligner en klik op **OK**. Ze blijft beschikbaar na een herstart van QGIS (ze wordt bewaard in je QGIS-gebruikersprofiel, niet in het project).

Enkel de objecten rond het geselecteerde object worden uit de service gelezen. Je mag de laag nadien uit het project verwijderen: de bewaarde keuze houdt haar eigen verbinding. Als de service niet bereikbaar is (of de login niet klopt) toont brdrQ een melding in plaats van te berekenen; de wachttijd is de netwerk-timeout van QGIS (**Instellingen > Opties > Netwerk**).

Verwijderen: selecteer de keuze onder **My WFS layers** op het tabblad **Reference sources** en klik op **Remove selected WFS reference**. De WFS-referenties bestaan enkel in de FeatureAligner, niet in de Processing-tools.

### Maximal relevant distance (m)
Standaard 5 m, maximaal 100 m. De grootste afstand waarvoor predictions berekend worden: brdrQ berekent elke afstand van 0 tot deze waarde, en met de schuifbalk kun je het resultaat voor elk ervan bekijken.

| Keuze | Effect |
| :--- | :--- |
| klein (1–3 m) | Snel; stappen van 10 cm; alleen kleine correcties. |
| middel (3–7,5 m) | Stappen van 10 cm; dekt de meeste data. |
| groot (> 7,5 m) | Grote correcties zijn mogelijk, maar de stappen worden 20 cm (boven 7,5 m), 50 cm (boven 15 m) of 1 m (boven 50 m), en de berekening duurt langer. Vanaf 25 m toont brdrQ een melding dat de berekening langer kan duren: tot tientallen seconden voor een object met veel referentie-objecten rondom. |

Zie ook [Beperkingen](#beperkingen).

### Processing - algorithm
De [processor](autocorrectborders.md#processor): `AlignerGeometryProcessor` (algemene keuze, wordt bij elke start op deze waarde gezet), `NetworkGeometryProcessor` (een lijnennetwerk volgen) of `SnapGeometryProcessor` (alleen hoekpunten snappen).

### OpenDomain Strategy
Standaard `SNAP_ALL_SIDE`. Wat er gebeurt met de delen van het object buiten de referentiepolygonen: `EXCLUDE` verwijdert ze, `AS_IS` behoudt ze zoals getekend, `SNAP_INNER_SIDE` behoudt ze maar verschuift grenzen alleen naar binnen, `SNAP_ALL_SIDE` behoudt ze en verschuift grenzen naar binnen en naar buiten. Zie [Open Domain Strategy](autocorrectborders.md#open-domain-strategy).

### Snap Strategy (for Lines/Points)
Standaard `PREFER_VERTICES`. Waar op de referentie een hoekpunt van een lijn of punt mag terechtkomen: `ONLY_VERTICES`, `PREFER_VERTICES`, `PREFER_ENDS_AND_ANGLES` of `NO_PREFERENCE`. Zie [Snap Strategy](autocorrectborders.md#snap-strategy). Heeft geen effect op polygonen met de standaardprocessor.

### FullReference Strategy
Standaard `PREFER_FULL_REFERENCE`. Welke predictions getoond worden, en in welke volgorde. De lijst **Prediction(s)** toont maximaal 4 predictions:

| Keuze | Effect in FeatureAligner |
| :--- | :--- |
| `ONLY_FULL_REFERENCE` | Alleen predictions die uit hele referentiepolygonen bestaan, worden getoond. |
| `PREFER_FULL_REFERENCE` (standaard) | Alle predictions worden getoond; full-reference-predictions krijgen een hogere score. |
| `NO_FULL_REFERENCE` | Alle predictions, geen voorkeur. |

### Threshold value (%)
Standaard 50. De terugvalregel voor referentiepolygonen waarover op basis van afstand alleen niet beslist kan worden: zo'n polygoon wordt meegenomen als minstens dit percentage ervan door het object bedekt is. Lager = resultaten eerder groter, hoger = eerder kleiner. Zie [Threshold overlap percentage](autocorrectborders.md#threshold-overlap-percentage).

### Add brdr_metadata?
Standaard uit. Of de berekende resultaten `brdr_metadata` meekrijgen (zie [Metadata](concepts.qmd#metadata-brdr_metadata)).

| Keuze | Effect |
| :--- | :--- |
| aan | Als je een geometrie bewaart in een laag met een veld `brdr_metadata` (elke `CORRECTION_`-laag heeft er een), wordt de metadata van het bewaarde resultaat erin geschreven. Zet het aan als je de data later wilt bijwerken met de [GRB Updater](autoupdateborders.md). |
| uit | Iets sneller. Heeft de laag een veld `brdr_metadata`, dan maakt `Save geometry` het leeg, omdat de oude waarde de nieuwe geometrie niet meer beschrijft. |

## Beperkingen {#beperkingen}

FeatureAligner berekent elke afstandsstap voor één object terwijl je wacht. Om snel te blijven, gelden enkele beperkingen:

| Situatie | Wat er gebeurt |
| :--- | :--- |
| Object groter dan 0,1 km² (100 000 m²) | Predictions worden berekend in stappen van 50 cm in plaats van 10 cm. |
| Maximale relevante afstand boven 7,5 m | Stappen van 20 cm; boven 15 m stappen van 50 cm; boven 50 m stappen van 1 m. |
| Maximale relevante afstand van 25 m of meer | Een melding dat de berekening langer kan duren. |
| Object groter dan 1 km² (1 000 000 m²) | Geen berekening. Gebruik [Autocorrectborders](autocorrectborders.md) voor dit object. |
| Laag in bewerkingsmodus | Save en Reset worden geweigerd. Stop eerst met bewerken (en bewaar of verwerp je eigen wijzigingen). |
| Laag zonder CRS, of met een geografisch CRS (graden) | De laag wordt geweigerd. Herprojecteer ze naar een geprojecteerd CRS in meter. |
| Lokale referentielaag zonder CRS | De referentie wordt geweigerd. Definieer het CRS van de referentielaag. |

## Reset: wat is de "originele" geometrie?

* Heeft de laag een veld `brdrq_original_wkt` (elke `CORRECTION_`-laag heeft er een), dan bewaart brdrQ daar de originele geometrie de eerste keer dat je bewaart. Reset gaat altijd terug naar die geometrie, ook in een latere QGIS-sessie.
* Zonder dat veld gebruikt Reset de geometrie zoals ze was toen brdrQ de predictions berekende. Dat werkt alleen zolang het object nog geladen is in FeatureAligner. Voeg een tekstveld `brdrq_original_wkt` toe aan je laag als je een reset wil die altijd werkt.

## Tips

* Begin met een kleine maximale relevante afstand (bijvoorbeeld 3 m); verhoog ze alleen als het juiste resultaat niet tussen de predictions zit.
* De eerste prediction (0 m) is de originele geometrie. Zie je alleen die, dan ligt de referentie te ver of is de relevante afstand te klein.
* Voor veel objecten tegelijk gebruik je eerst [Autocorrectborders](autocorrectborders.md) en kom je alleen voor de objecten met `to_review` of `to_update` terug naar FeatureAligner.

## Velden die FeatureAligner schrijft

Bij het bewaren of resetten van een geometrie verandert FeatureAligner alleen de geometrie en, als je laag ze heeft, deze velden: `brdrq_state` (`manual_updated` na Save, `to_update` na Reset), `brdrq_original_wkt` en `brdr_metadata`. Zie [Uitvoervelden](output-attributes.qmd#workflow-fields).
