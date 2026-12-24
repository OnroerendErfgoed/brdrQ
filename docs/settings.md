---
title: "Settings"
format: html
lang: en
---

# Settings

brdrQ has a small settings window for the options that apply to the whole plugin. Open it with the menu `Vector` → `brdrQ` → **Settings...** or the **Settings** button on the brdrQ toolbar. **OK** stores the settings, **Cancel** keeps the old ones.

The settings are stored in your QGIS user profile and apply to every project. The settings of a tool (for example the **Settings** of the FeatureAligner panel) are separate.

## General

| Setting | Meaning |
| :--- | :--- |
| **UI level** | **Simple** or **Advanced**. A new installation starts with *Simple*. If brdrQ settings from an earlier version are found in your profile, the level starts as *Advanced*, so existing users keep the look they know until they change it. The choice is stored the first time brdrQ starts. Other parts of brdrQ use this level to show fewer or more options (the FeatureAligner settings). The Processing tools (Autocorrectborders, GRB Updater) keep all parameters at both levels: the basic ones come first and the rest is under *Advanced Parameters*, see the [parameter guide](autocorrectborders.md). |
| **Show Flanders (GRB) tools** | Shows or hides the Flanders-specific tool, the **GRB Updater**: the submenu **Flanders (GRB)** in the brdrQ menu, its toolbar button and its entry in the Processing Toolbox. On by default. Switch it off when you work outside Flanders. |
| **Ask for confirmation before saving a geometry in the FeatureAligner** | On by default: **Save geometry** first asks "Save the geometry to layer '...'?", because saving changes your layer and cannot be undone with Ctrl+Z. The question has a **Do not ask again** box that switches this setting off; switch it on here again to get the question back. **Restore original** never asks. |

The change of **Show Flanders (GRB) tools** applies immediately, without restarting QGIS. If the Processing Toolbox does not update, restart QGIS. The algorithm is only hidden from the Toolbox: models and scripts that use `brdrqprovider:brdrqautoupdateborders` keep working.

## Reference sources

The second tab decides which reference sources appear in the reference list of the FeatureAligner and in the `Reference` parameter of the Autocorrectborders dialog. The sources are grouped by provider, with a checkbox per group and per source:

| Group | Contains |
| :--- | :--- |
| **Local layer** | `LOCREF`, always available (it cannot be switched off). |
| **GRB Flanders (types)** | The GRB collections (`BE - GRB - ...`). |
| **ADPF (administrative fiscal parcels)** | The fiscal parcels per year. |
| **OpenStreetMap (OSM)** | Buildings, land use, streets. |
| **Belgian cadastral parcels** | `BE - Cadastral Parcels`. |
| **Dutch cadastre (BRK)** | The `NL - BRK - ...` collections. |
| **My WFS layers (FeatureAligner only)** | The saved WFS references, with the controls to save a WFS layer of the project (**Save as reference**) and to remove one (**Remove selected WFS reference**). Saving and removing take effect at once; the checkboxes are stored with **OK**. |

On a new installation, and for existing users, every source is on. A source that appears later (a new GRB type, a newly saved WFS layer) is on until you switch it off. Switching a source off only hides it from the lists: models, scripts and `processing.run` keep working with every source, the Model Designer shows the full list, and a source that you chose earlier and then switched off stays selected with a warning. See [Reference sources](concepts.qmd#reference-sources).

The FeatureAligner **Settings** window has a **Reference sources...** button that opens this tab.

The settings are stored under `brdrq/` in the QGIS profile: `brdrq/ui_level` (`simple` or `advanced`), `brdrq/show_grb_tools` (`true` or `false`), `brdrq/confirm_save` (`true` or `false`, default `true`) and `brdrq/reference_enabled` (a JSON list of the stable keys of the enabled reference sources, for example `["locref", "grb:GBG", "osm:osm_streets"]`; not stored means everything is on; `brdrq/reference_known` lists the keys that existed when it was saved).
