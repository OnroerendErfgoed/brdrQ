---
title: "Instellingen"
format: html
lang: nl
---

# Instellingen

brdrQ heeft een klein instellingenvenster voor de opties die voor de hele plugin gelden. Open het via het menu `Vector` → `brdrQ` → **Settings...** (er is geen knop in de werkbalk). **OK** bewaart de instellingen, **Cancel** behoudt de oude.

De instellingen worden bewaard in je QGIS-gebruikersprofiel en gelden voor elk project. De instellingen van een tool (bv. de **Settings** van het FeatureAligner-paneel) staan los hiervan.

## Algemeen

| Instelling | Betekenis |
| :--- | :--- |
| **UI level** | **Simple** (eenvoudig) of **Advanced** (geavanceerd). Een nieuwe installatie start met *Simple*. Vindt brdrQ instellingen van een eerdere versie in je profiel, dan start het niveau als *Advanced*, zodat bestaande gebruikers het vertrouwde uitzicht houden tot ze het wijzigen. De keuze wordt bewaard bij de eerste start van brdrQ. Andere onderdelen van brdrQ gebruiken dit niveau om minder of meer opties te tonen (de FeatureAligner-instellingen). De Processing-tools (Autocorrectborders, GRB Updater) houden op beide niveaus alle parameters: de basisparameters staan eerst en de rest onder *Advanced Parameters*, zie de [parametergids](autocorrectborders.md). |
| **Show Flanders (GRB) tools** | Toont of verbergt de Vlaanderen-specifieke tool, de **GRB Updater**: het submenu **Flanders (GRB)** in het brdrQ-menu, de knop in de werkbalk en het item in de Processing Toolbox. Standaard aan. Zet dit uit als je buiten Vlaanderen werkt. |

De wijziging van **Show Flanders (GRB) tools** geldt meteen, zonder QGIS te herstarten. Wordt de Processing Toolbox niet bijgewerkt, herstart dan QGIS. Het algoritme wordt enkel uit de Toolbox verborgen: modellen en scripts die `brdrqprovider:brdrqautoupdateborders` gebruiken blijven werken.

De instellingen staan onder `brdrq/` in het QGIS-profiel: `brdrq/ui_level` (`simple` of `advanced`) en `brdrq/show_grb_tools` (`true` of `false`).
