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
`Save Geometry` schrijft de gekozen geometrie **rechtstreeks in je laag en bewaart ze**. Er is geen aparte stap "bewerkingen opslaan" en geen ongedaan maken. Werk op een kopie (bijvoorbeeld de `CORRECTION_`-laag van Autocorrectborders) als je de originele data wil behouden.
:::

## Video

{{< video src="../figures/brdrQ_featurealigner.mp4" muted width="600" height="400" title="BrdrQ FeatureAligner Demo" >}}

## Stap voor stap

<img src="../figures/featurealigner.png" width="50%" />

1. Klik op **FeatureAligner** in de brdrQ-werkbalk (of `Vector` → `brdrQ`). Het paneel opent rechts.
2. Klik op **Settings** en kies de referentie en de [instellingen](#instellingen). Sluit het instellingenvenster.
3. Kies je **laag** in de bovenste lijst. Ze moet een geprojecteerd CRS in meter hebben en mag **niet** in bewerkingsmodus staan.
4. Kies de **object(en)** waarmee je wil werken, op een van deze manieren:
   * kies een object uit de lijst **Features** (gebruik het filtervak om te zoeken);
   * klik op `Select feature(s) on map` en klik een of meer objecten aan op de kaart;
   * klik op `Select partial area on map` en teken een polygoon: alleen het deel van het object binnen die polygoon wordt uitgelijnd. Zie [Deelgebied](#deelgebied).
5. Klik op een object in de lijst. brdrQ zoomt ernaartoe, laadt de referentie errond en berekent de predictions. Ze verschijnen in de lijst **Prediction(s)**, met de relevante afstand van elke prediction.
6. Bekijk de predictions op de kaart: klik ze aan in de lijst, of verschuif de schuifbalk of het afstandsvak om het resultaat voor eender welke afstand te zien.
   * `Visualize` toont de predictions naast elkaar;
   * `Plot` toont een grafiek van de wijziging (m²) tegenover de relevante afstand. De vlakke delen van de grafiek zijn de stabiele resultaten, de predictions.
7. Zie je het resultaat dat je wil, klik dan op **`Save Geometry`**. De geometrie wordt in je laag geschreven. Heeft de laag een veld `brdrq_state`, dan wordt dat `manual_updated`.
8. Van gedachten veranderd? Klik op **`Reset Geometry`** om de originele geometrie terug te zetten. Heeft de laag een veld `brdrq_state`, dan wordt dat `to_update`.

Het vak **Log** onderaan toont wat brdrQ doet en waarom iets niet lukte.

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

## Instellingen

<img src="../figures/featurealigner_settings.png" width="50%" />

| Instelling | Wat ze doet |
| :--- | :--- |
| Reference layer | De referentiebron: `LOCREF` voor een laag in je project (vul dan de lokale referentielaag en haar unieke ID in), of een bron die on-the-fly gedownload wordt. Zie [Referentiebronnen](concepts.qmd#reference-sources). |
| Maximal relevant distance (m) | De grootste afstand waarvoor predictions berekend worden. Zie [Relevante afstand](concepts.qmd#relevant-distance). |
| Processing - algorithm | De [processor](concepts.qmd#processor). Behoud `AlignerGeometryProcessor`, tenzij je een reden hebt om te wijzigen. |
| OpenDomain Strategy | Wat er gebeurt met delen van het object buiten de referentie. Zie [Open domein](concepts.qmd#open-domain). |
| Snap Strategy (for lines/points) | Of lijnen en punten overal op de referentie mogen snappen, of liever op hoekpunten van de referentie. |
| FullReference Strategy | Of predictions die uit hele referentiepolygonen bestaan voorrang krijgen. Zie [Predictions](concepts.qmd#predictions-and-evaluation). |
| Threshold value (%) | Terugvalregel voor referentiepolygonen waarover op basis van afstand alleen niet beslist kan worden (standaard 50 %). |
| Add brdr_metadata? | Ook `brdr_metadata` wegschrijven bij het bewaren van een geometrie, als de laag dat veld heeft. Zie [Metadata](concepts.qmd#metadata-brdr_metadata). |

De instellingen worden onthouden in je QGIS-project en in je QGIS-gebruikersprofiel, zodat ze de volgende keer opnieuw ingevuld zijn.

## Beperkingen

FeatureAligner berekent elke afstandsstap voor één object terwijl je wacht. Om snel te blijven, gelden enkele beperkingen:

| Situatie | Wat er gebeurt |
| :--- | :--- |
| Object groter dan 0,1 km² (100 000 m²) | Predictions worden berekend in stappen van 50 cm in plaats van 10 cm. |
| Maximale relevante afstand boven 7,5 m | Stappen van 20 cm; boven 15 m stappen van 50 cm. |
| Object groter dan 1 km² (1 000 000 m²) | Geen berekening. Gebruik [Autocorrectborders](autocorrectborders.md) voor dit object. |
| Laag in bewerkingsmodus | Save en Reset worden geweigerd. Stop eerst met bewerken (en bewaar of verwerp je eigen wijzigingen). |
| Laag zonder CRS, of met een geografisch CRS (graden) | De laag wordt geweigerd. Herprojecteer ze naar een geprojecteerd CRS in meter. |
| Lokale referentielaag in een ander CRS dan de thematische laag | De referentie wordt geweigerd. Zet beide lagen in hetzelfde CRS. |

## Reset: wat is de "originele" geometrie?

* Heeft de laag een veld `brdrq_original_wkt` (elke `CORRECTION_`-laag heeft er een), dan bewaart brdrQ daar de originele geometrie de eerste keer dat je bewaart. Reset gaat altijd terug naar die geometrie, ook in een latere QGIS-sessie.
* Zonder dat veld gebruikt Reset de geometrie zoals ze was toen brdrQ de predictions berekende. Dat werkt alleen zolang het object nog geladen is in FeatureAligner. Voeg een tekstveld `brdrq_original_wkt` toe aan je laag als je een reset wil die altijd werkt.

## Tips

* Begin met een kleine maximale relevante afstand (bijvoorbeeld 3 m); verhoog ze alleen als het juiste resultaat niet tussen de predictions zit.
* De eerste prediction (0 m) is de originele geometrie. Zie je alleen die, dan ligt de referentie te ver of is de relevante afstand te klein.
* Voor veel objecten tegelijk gebruik je eerst [Autocorrectborders](autocorrectborders.md) en kom je alleen voor de objecten met `to_review` of `to_update` terug naar FeatureAligner.
