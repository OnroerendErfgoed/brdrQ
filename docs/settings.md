---
title: "Settings"
format: html
lang: en
---

# Settings

brdrQ has a small settings window for the options that apply to the whole plugin. Open it with the menu `Vector` → `brdrQ` → **Settings...** (there is no toolbar button). **OK** stores the settings, **Cancel** keeps the old ones.

The settings are stored in your QGIS user profile and apply to every project. The settings of a tool (for example the **Settings** of the FeatureAligner panel) are separate.

## General

| Setting | Meaning |
| :--- | :--- |
| **UI level** | **Simple** or **Advanced**. A new installation starts with *Simple*. If brdrQ settings from an earlier version are found in your profile, the level starts as *Advanced*, so existing users keep the look they know until they change it. The choice is stored the first time brdrQ starts. Other parts of brdrQ use this level to show fewer or more options (the FeatureAligner settings). The Processing tools (Autocorrectborders, GRB Updater) keep all parameters at both levels: the basic ones come first and the rest is under *Advanced Parameters*, see the [parameter guide](autocorrectborders.md). |
| **Show Flanders (GRB) tools** | Shows or hides the Flanders-specific tool, the **GRB Updater**: the submenu **Flanders (GRB)** in the brdrQ menu, its toolbar button and its entry in the Processing Toolbox. On by default. Switch it off when you work outside Flanders. |

The change of **Show Flanders (GRB) tools** applies immediately, without restarting QGIS. If the Processing Toolbox does not update, restart QGIS. The algorithm is only hidden from the Toolbox: models and scripts that use `brdrqprovider:brdrqautoupdateborders` keep working.

The settings are stored under `brdrq/` in the QGIS profile: `brdrq/ui_level` (`simple` or `advanced`) and `brdrq/show_grb_tools` (`true` or `false`).
