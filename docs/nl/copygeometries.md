---
title: "Geometrieën kopiëren naar originele laag"
lang: nl
---

# Geometrieën kopiëren naar de originele laag

De bulktools wijzigen je invoerlaag nooit: ze maken nieuwe lagen. Dit Processing-algoritme neemt de geometrieën die je in de `CORRECTION_`-laag hebt aanvaard en schrijft ze terug in je **originele** laag.

## Werking

1. Voer Autocorrectborders of de GRB Updater uit met de `CORRECTION_`-laag en werk de objecten bij die nagekeken moeten worden (bv. in de FeatureAligner).
2. Voer **brdrQ - Copy geometries to original layer** uit (menu `Vector` → `brdrQ` → `Generic`, of Processing Toolbox, groep *brdrQ - Generic*; ook bruikbaar in de Model Designer).
3. Controleer de wijzigingen in de originele laag. Ze staan in de **edit buffer**: sla de laagwijzigingen op om ze te bewaren, of maak ze ongedaan met Ctrl+Z. De tool bewaart zelf niets.

## Parameters

| Parameter | Betekenis |
| :--- | :--- |
| `INPUT_ORIGINAL` | De originele thematische laag die de geometrieën krijgt. |
| `ID_FIELD` | Het thematische ID-veld. Het moet met dezelfde naam in beide lagen bestaan (de `CORRECTION_`-laag is een kopie van je laag, dus dat is zo). |
| `INPUT_CORRECTION` | De `CORRECTION_`-laag (met het veld `brdrq_state`). |
| `STATES` | Welke `brdrq_state`-waarden gekopieerd worden. Standaard: `auto_updated` en `manual_updated`. Objecten met een andere status blijven ongewijzigd. |

## Regels

* Objecten worden gekoppeld op het thematische ID. Lege ID's en ID's die in een van beide lagen dubbel voorkomen worden overgeslagen en in de log gemeld; ook ID's uit de `CORRECTION_`-laag die niet in de originele laag staan.
* Heeft de `CORRECTION_`-laag een ander CRS dan de originele laag, dan worden de geometrieën geherprojecteerd.
* Het geometrietype moet in beide lagen gelijk zijn. Een enkelvoudige geometrie wordt omgezet naar multi-part (en een multi-geometrie met één deel naar enkelvoudig) zodat ze in de originele laag past.
* Enkel de geometrie wordt gekopieerd; attributen van de originele laag blijven ongewijzigd.
