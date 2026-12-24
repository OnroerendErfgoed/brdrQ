---
title: "Instellingen"
format: html
lang: nl
---

# Instellingen

brdrQ heeft een klein instellingenvenster voor de opties die voor de hele plugin gelden. Open het via het menu `Vector` → `brdrQ` → **Settings...** of de knop **Settings** in de brdrQ-werkbalk. **OK** bewaart de instellingen, **Cancel** behoudt de oude.

De instellingen worden bewaard in je QGIS-gebruikersprofiel en gelden voor elk project. De instellingen van een tool (bv. de **Settings** van het FeatureAligner-paneel) staan los hiervan.

## Algemeen

| Instelling | Betekenis |
| :--- | :--- |
| **UI level** | **Simple** (eenvoudig) of **Advanced** (geavanceerd). Een nieuwe installatie start met *Simple*. Vindt brdrQ instellingen van een eerdere versie in je profiel, dan start het niveau als *Advanced*, zodat bestaande gebruikers het vertrouwde uitzicht houden tot ze het wijzigen. De keuze wordt bewaard bij de eerste start van brdrQ. Andere onderdelen van brdrQ gebruiken dit niveau om minder of meer opties te tonen (de FeatureAligner-instellingen). De Processing-tools (Autocorrectborders, GRB Updater) houden op beide niveaus alle parameters: de basisparameters staan eerst en de rest onder *Advanced Parameters*, zie de [parametergids](autocorrectborders.md). |
| **Show Flanders (GRB) tools** | Toont of verbergt de Vlaanderen-specifieke tool, de **GRB Updater**: het submenu **Flanders (GRB)** in het brdrQ-menu, de knop in de werkbalk en het item in de Processing Toolbox. Standaard aan. Zet dit uit als je buiten Vlaanderen werkt. |
| **Ask for confirmation before saving a geometry in the FeatureAligner** | Standaard aan: **Save geometry** vraagt eerst "De geometrie bewaren in laag '...'?", omdat bewaren je laag wijzigt en niet met Ctrl+Z ongedaan kan worden gemaakt. De vraag heeft een vakje **Niet meer vragen** dat deze instelling uitzet; zet ze hier weer aan om de vraag terug te krijgen. **Restore original** vraagt nooit om bevestiging. |

De wijziging van **Show Flanders (GRB) tools** geldt meteen, zonder QGIS te herstarten. Wordt de Processing Toolbox niet bijgewerkt, herstart dan QGIS. Het algoritme wordt enkel uit de Toolbox verborgen: modellen en scripts die `brdrqprovider:brdrqautoupdateborders` gebruiken blijven werken.

## Referentiebronnen

Het tweede tabblad bepaalt welke referentiebronnen verschijnen in de referentielijst van de FeatureAligner en in de parameter `Reference` van het dialoogvenster van Autocorrectborders. De bronnen zijn gegroepeerd per aanbieder, met een selectievakje per groep en per bron:

| Groep | Bevat |
| :--- | :--- |
| **Local layer** | `LOCREF`, altijd beschikbaar (kan niet worden uitgezet). |
| **GRB Flanders (types)** | De GRB-collecties (`BE - GRB - ...`). |
| **ADPF (administrative fiscal parcels)** | De fiscale percelen per jaar. |
| **OpenStreetMap (OSM)** | Gebouwen, landgebruik, straten. |
| **Belgian cadastral parcels** | `BE - Cadastral Parcels`. |
| **Dutch cadastre (BRK)** | De `NL - BRK - ...`-collecties. |
| **My WFS layers (FeatureAligner only)** | De bewaarde WFS-referenties, met de knoppen om een WFS-laag van het project te bewaren (**Save as reference**) en om er een te verwijderen (**Remove selected WFS reference**). Bewaren en verwijderen gelden meteen; de selectievakjes worden bewaard met **OK**. |

Bij een nieuwe installatie, en voor bestaande gebruikers, staat elke bron aan. Een bron die later opduikt (een nieuw GRB-type, een nieuw bewaarde WFS-laag) staat aan tot je ze uitzet. Een bron uitzetten verbergt ze enkel in de lijsten: modellen, scripts en `processing.run` blijven met elke bron werken, de Model Designer toont de volledige lijst, en een bron die je eerder koos en daarna uitzette blijft geselecteerd, met een waarschuwing. Zie [Referentiebronnen](concepts.qmd#reference-sources).

Het **Settings**-venster van de FeatureAligner heeft een knop **Reference sources...** die dit tabblad opent.

De instellingen staan onder `brdrq/` in het QGIS-profiel: `brdrq/ui_level` (`simple` of `advanced`), `brdrq/confirm_save` (`true` of `false`, standaard `true`), `brdrq/show_grb_tools` (`true` of `false`) en `brdrq/reference_enabled` (een JSON-lijst met de vaste sleutels van de ingeschakelde referentiebronnen, bv. `["locref", "grb:GBG", "osm:osm_streets"]`; niet bewaard betekent dat alles aan staat; `brdrq/reference_known` bevat de sleutels die bestonden toen het werd bewaard).
