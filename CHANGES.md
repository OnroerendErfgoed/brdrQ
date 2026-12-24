# v1.2.0

- FeatureAligner: plain **Save geometry** / **Restore original** buttons (no asterisks; **Save** / **Restore** when the panel is narrow), a correct tooltip (saving changes your layer directly and cannot be undone with Ctrl+Z; the old text wrongly said the layer stays in edit mode), an optional confirmation before saving (on by default, with a **Do not ask again** box and a switch in the brdrQ Settings window, stored as `brdrq/confirm_save`) and clearer messages (`Geometry saved to layer '...'`, `Original geometry restored`). Docs (EN + NL) updated [#395]
- Toolbar: every entry of the brdrQ menu now also has a toolbar button, in menu order (FeatureAligner, Autocorrectborders, Copy geometries, GRB Updater, Settings, About): **Copy geometries** and **Settings** get a button with a new icon and tooltip (same action as the menu entry). The Flanders (GRB) switch still hides only the GRB Updater button. The two new icons are packaged with the plugin. Docs (EN + NL) updated [#400]

- FeatureAligner: the log and the secondary tools (Plot, Visualize, WKT, partial area) are collapsed by default (**Log** and **More tools**; your choice is remembered in your QGIS profile) so the panel is shorter; the last message stays visible in a one-line status line under step 5 (errors in red, full text as tooltip), and **More tools** opens by itself while a partial area is active. Docs (EN + NL) updated [#394]
- FeatureAligner: the dock is organised in five numbered steps (**1. Layer**, **2. Feature(s)**, **3. Reference & distance**, **4. Predictions**, **5. Save**) and shows the reference in step 3: the reference in use is a link to the settings (with a tooltip), **Settings** became **Change...**, and the maximal relevant distance is shown next to it. The relevant distance slider and box have a caption and sit with the predictions; **Docs** is a flat button in the header; the captions *Layer & Feature selection*, *Prediction(s)* and *Log* are gone. Widget names, settings and behaviour are unchanged. Docs (EN + NL) updated [#393]

- Settings: new tab **Reference sources** in the brdrQ Settings window: choose which reference sources (local layer, GRB Flanders types, ADPF, OSM, Belgian cadastral parcels, Dutch BRK, your own WFS layers) are offered. The FeatureAligner reference list and the `Reference` parameter in the Autocorrectborders dialog only show the enabled sources; on a new installation and for existing users everything stays enabled. Switching a source off only filters the dialog: the Processing option list keeps its full, fixed order (stored indexes of models and scripts do not change), `processing.run` and the Model Designer accept every source, and a saved choice that is switched off stays selected with a warning instead of being replaced. The enabled sources are stored by stable key (`brdrq/reference_enabled`). The saved WFS references are now added and removed on this tab; the FeatureAligner Settings has a **Reference sources...** button that opens it. Docs (EN + NL) updated [#371]
- Tool names: one naming scheme in the menu, the toolbar and the Processing Toolbox, brand names first and the purpose in a tooltip and the short description: **FeatureAligner**, **Autocorrectborders (bulk)**, **Copy geometries** and **GRB Updater (Flanders)** (before: "Feature Aligner (individual predictions)", "brdrQ - AutoCorrectBorders", "Copy geometries to original layer" and "GRB Updater (bulk)"). The Toolbox groups are called **Generic** and **Flanders (GRB)** like the menu, the provider is called **brdrQ**; the menu texts are now translatable. The parameters of Autocorrectborders, GRB Updater and Copy geometries get plain labels (no HTML headers, no ALL CAPS or raw names, for example `Relevant distance (m)`, `Review percentage (%)`, `Local reference layer (only if Reference is LOCREF)`); the explanation stays in the parameter help. Algorithm ids, group ids, parameter names, option order and defaults are unchanged (snapshot test). Docs (EN + NL) and the agent skill use the same names [#368]

- Settings: new brdrQ Settings window (menu `Vector` > `brdrQ` > `Settings...`, no toolbar button) with a General tab: **UI level** (Simple for new installations, Advanced for profiles that already have brdrQ settings; stored as `brdrq/ui_level`, used by later simple/advanced changes) and **Show Flanders (GRB) tools**, which hides or shows the GRB Updater in the menu, the toolbar and the Processing Toolbox without restarting QGIS (the algorithm is only hidden from the Toolbox, models keep working). New module `brdrq_config.py` with a change signal. Docs: new Settings page (EN + NL) [#370]

- Tooltips and help for the brdr concepts: the FeatureAligner (layer, features, predictions, slider, settings, save/reset), every field of its settings dialog and every parameter of Autocorrectborders, GRB Updater and Copy geometries now have a short explanation with a link target in the documentation (`concepts`); the help panel of the three Processing tools now describes what the tool does, the outputs (RESULT, DIFF, CORRECTION) and when to use predictions. The texts come from one glossary (`brdrq_help.py`) and have a Dutch translation. Parameter names, option order and defaults are unchanged [#367]

- Internal: the reference sources get stable keys (`grb:GBG`, `adpf:slot0`, `wfs:<id>`, ...) in a registry (`brdrq_reference_registry`); the index of every existing reference option in models and settings stays the same, new sources (older fiscal parcel years, saved WFS references, new brdr types) are only appended, a removed source gives a clear message instead of another source, and the FeatureAligner remembers its reference by key (the old label setting is migrated). No change in the tools [#369]

- AutoUpdateBorders: `brdr_metadata` that was saved to a file by an earlier version is read more broadly: JSON text that was encoded twice (the old GeoPackage export of brdr) and Python-style text (`{'a': 1}`) are converted and used as the earlier alignment; values that cannot be used (text cut off by a Shapefile text field, JSON that is no brdr metadata, metadata of a brdr version before 0.15.4) are ignored with a warning in the log, and the log says when the metadata field has no `last_version_date`, so every feature is checked against the current GRB. The date is in `brdr_observations`, not in `brdr_metadata`: choose `brdr_observations` as the metadata field to only check the changes since that date (docs corrected, EN + NL)
- Fixed: AutoUpdateBorders: the CORRECTION layer was not created (warning "problem generating correction layer: 'brdr_metadata'") when the RESULT has no `brdr_metadata` column, e.g. when no feature was evaluated with `brdr_observations` as metadata field
- Reference options: the fiscal parcels (ADPF) list now offers all available years, taken from brdr (`get_available_fiscal_parcel_years`) in a background task and remembered for offline use; the five most recent years keep their place in the list, older years are appended at the end so the indexes of all other options (stored in models and settings) do not change [#363]
- Autocorrectborders/AutoUpdateBorders: warnings of brdr (for example Z/M values that are dropped while loading, or geometries that are repaired) are now shown in the log as one aggregated warning per kind, with the number of messages and examples; before, they were only visible with `LOG_INFO` on (and then only in the extra log). FeatureAligner has no Processing log, so it is unchanged [#364]
- Upgrade to brdr release version 0.20.0 (the `result_time` in `brdr_metadata` now carries the UTC offset; see the brdr release notes for the other changes) [#334]
- Fixed: AutoUpdateBorders: when the `brdr_metadata` field of the thematic layer is a text field, the RESULT layer no longer gets a double-encoded JSON text (`"{\"a\": 1}"`) for the features that are not updated, which AutoUpdateBorders could not read back as metadata [#334]
- Fixed: AutoUpdateBorders: the CORRECTION layer lost `brdr_metadata` (NULL for every feature) when the thematic layer has a JSON-typed `brdr_metadata` field (GeoJSON/GeoPackage JSON column); the same for `Save Geometry` of the FeatureAligner [#334]
- Docs: explain (EN + NL) that a mixed-geometry result is split into one layer per geometry type and that only the highest-dimension layer is the Processing `RESULT` output, and that `LOAD_OUTPUT_LAYERS` off still writes (and can overwrite) the GeoPackages in the work folder [#350] [#351]
- Autocorrectborders/AutoUpdateBorders: new optional output layer `NOT_CHANGED_<suffix>` (advanced parameter `GENERATE_NOT_CHANGED_LAYER`, off by default) with the thematic features that did not change (`brdrq_state = not_changed`; for the GRB Updater also the features not affected by GRB changes), with their original attributes and geometry; the log shows the number of unchanged and changed features [#228]
- Menu and Processing Toolbox: the brdrQ menu now has the submenus **Generic** (FeatureAligner, Autocorrectborders, Copy geometries to original layer) and **Flanders (GRB)** (GRB Updater); the Processing Toolbox groups are renamed to *brdrQ - Generic* and *brdrQ - Flanders (GRB)*. Algorithm ids and parameters are unchanged, so existing models keep working [#239]
- Autocorrectborders/AutoUpdateBorders: the RESULT layer now has the columns `brdrq_state` and `brdrq_original_wkt` (appended after the existing columns), also with `GENERATE_CORRECTION_LAYER` off. RESULT and CORRECTION use the same state rules; with `PREDICTION_STRATEGY=ALL` each row gets its own state. `to_update` in RESULT means the result is not applied in CORRECTION (documented, EN + NL) [#212] [#215]
- Fixed: AutoUpdateBorders: the chosen GRB reference layer is added to the result group, as in Autocorrectborders (the actual GRB is downloaded a second time for the extent of the thematic data); not added with `LOAD_OUTPUT_LAYERS` off [#322]
- Copy geometries to original layer: new Processing algorithm (`brdrqcopygeometries`, usable in models) that copies the geometries of a CORRECTION layer back to the original thematic layer; matching on the thematic ID, only the selected `brdrq_state` values (default `auto_updated` and `manual_updated`) are copied, unmatched and duplicate IDs are reported; the changes stay in the edit buffer of the original layer (undoable) [#192]
- FeatureAligner: a WFS layer of your QGIS project can be saved in the Settings as a named reference option (`WFS - <name>`); it is stored in your QGIS profile, appears in the reference list after the built-in options and can be removed again. The features are read through the QGIS WFS layer (QGIS proxy and authentication keep working), only around the selected feature; an unreachable service gives a clear message [#268]
- Docs: "Use with an AI agent" page (EN + NL) and a brdrQ skill (`.claude/skills/brdrq-usage`) for agents such as Claude Code; the agent uses `brdr` in its own environment, never the QGIS Python [#348]
- Fixed: Autocorrectborders: with `ADD_ATTRIBUTES` the original columns in the RESULT and DIFF layers keep the field order of the thematic layer (they were sorted alphabetically); the brdr_* columns follow them [#211]
- Docs: installation troubleshooting for 'packages do not match the hashes' (EN + NL) [#333]
- Fixed: Autocorrectborders/AutoUpdateBorders: when the result contains several geometry types (e.g. polygons and lines), `OUTPUT_RESULT` was empty and the CORRECTION layer was not created; now the polygon (highest-dimension) result layer is used, a warning explains the split, and features with another result geometry type are marked to update in the CORRECTION layer [#327]
- Fixed: Autocorrectborders/AutoUpdateBorders: with `LOAD_OUTPUT_LAYERS` off, existing project layers with the same name as an output layer (RESULT, DIFF, CORRECTION, ...) are no longer removed; with it on, they are still replaced [#331]
- Fixed: Autocorrectborders/AutoUpdateBorders: time, binary (blob) and NULL attribute values are converted to plain Python before they are passed to brdr, so the RESULT/DIFF export no longer fails or writes the text "NULL" or a Qt object; a NULL `brdr_metadata` value is treated as no metadata [#326]
- Fixed: FeatureAligner: `Save Geometry` writes `brdr_metadata` as JSON (it was a Python repr that AutoUpdateBorders could not read); without metadata, Save and Reset empty the field (NULL) instead of writing `{}` [#329]
- Fixed: AutoUpdateBorders: the log now shows how many features were affected by GRB changes (updated, to check, unchanged) and how many were not; when no feature changes it says "nothing to update" (this message was never shown before). The output layers are still created [#330]
- FeatureAligner: a local reference layer in another CRS than the thematic layer is reprojected on the fly to the thematic CRS (as the bulk tools do) instead of being refused; a reference layer without CRS is still refused [#328]
- Fixed: Docs: the dropdown menus of the top navigation bar of the documentation site open as a floating menu below the bar again, instead of showing a scrollbar inside the bar [#379]

# v1.1.0

- Upgrade to brdr release version 0.19.0
- Uses the current brdr export API (`AlignerResult.to_geojson`) instead of the deprecated `get_results_as_geojson`, which is removed in brdr 0.20
- Installation of brdr and its dependencies: progress dialog with cancel, time limits, clear restart message, no changes to the QGIS Python environment (user site on Windows, plugin `deps` folder on macOS/Linux) [#318 #321]
- brdrQ always uses its own brdr installation: package folders of other plugins (such as the qpip dependencies folder) are ignored when installing, an installation that depended on them is repaired at startup, and another brdr copy there is mentioned in the log
- Autocorrectborders/AutoUpdateBorders: new parameters `GENERATE_CORRECTION_LAYER` (optional review layer) and `LOAD_OUTPUT_LAYERS` (for Model Designer workflows)
- Thematic IDs are validated: empty or duplicate IDs stop the run with a clear message; reference features with an empty or duplicate ID are skipped with a warning
- A thematic layer without CRS or with a geographic CRS is refused with a clear message; a local reference layer in another CRS is reprojected (bulk tools)
- Predictions now include the maximum relevant distance; a negative relevant distance is refused
- Work folder: a relative path is placed in the project folder (or home folder); a warning is shown when a temporary folder is used; the log shows the output folder
- FeatureAligner: Save and Reset write geometry and brdrQ fields in one edit session; Reset can no longer empty a geometry
- FeatureAligner: a typed relevant distance snaps to the nearest calculated step
- Fixed: QGIS could crash (access violation) during Autocorrectborders, AutoUpdateBorders and FeatureAligner: brdr 0.18.0/0.18.1 shared geometries between its parallel threads (fixed in brdr 0.19.0)
- Autocorrectborders can optionally process features in batches, with progress updates and cancellation checks between batches; enable `PROCESS_IN_BATCHES` to use batches, or leave it off to process all features in one brdr call
- Fixed: the WKT output window failed to open on QGIS 4 (Qt6)
- QGIS 4: scoped Qt/QGIS enums throughout the plugin, so the pyqgis4-checker reports no warnings
- FeatureAligner: maximal relevant distance up to 100 m (was 25 m), with steps of 1 m above 50 m and a message from 25 m on that the calculation can take longer
- FeatureAligner: on-the-fly references (GRB, ADPF, cadastral parcels, BRK) are downloaded within the maximal relevant distance around the feature, so reference features further than 10 m away are no longer missing
- FeatureAligner: predictions are sorted on score (best first)
- FeatureAligner: align only a part of the selected feature by drawing a processing area on the map; outside this area the geometry stays unchanged
- Fixed: FeatureAligner `Save Geometry` failed on a layer with a `brdr_metadata` field (such as a `CORRECTION_` layer) when `Add brdr_metadata?` was off; the field is now emptied instead
- The available ADPF years are looked up in the background, without blocking QGIS
- Fixed: plugin failed to load on Python 3.11; error when a feature had no result in the correction layer; saved settings with an out-of-range option
- Cleanup: removed unused Bulk Aligner and help dialogs, debug output, and the application-wide event filter; toolbar and translator are removed on unload
- Docs: new Getting started, Concepts and Output attributes pages, every tool parameter explained with its choices and their effect, rewritten home and FeatureAligner pages, installation troubleshooting (EN + NL)

# v1.0.0

- Upgrade to brdr release version 0.17.3
- Fix for Adpf-versions [#310]
- Release to v1 (based on v0.21.0-stability period) 

# v0.21.0

- Upgrade to brdr release version 0.16.0
- FeatureAligner cleanup UI [#301 #303]
- FeatureALigner: fixed bugs with double triggers [#300 #302]
- FeatureAligner: improved loading features [#296]
- Added dutch (nl) version to docs

# v0.20.1

- Bugfix for closing brdrQ-plugin

# v0.20.0

- QGIS3/QGIS4 compatibility: Improved Qt5/Qt6 compatibility across plugin UI and tests (enum/API compatibility wrappers)
- FeatureAligner: switched feature list UI handling to table-based flow in tests and removed duplicate alignment triggers on feature selection
- FeatureAligner: improved save/reset behavior to avoid immediate re-alignment after save, so reset remains possible
- FeatureAligner: prediction table now hides empty-geometry predictions
- FeatureAligner: evaluation values are displayed without enum prefix
- FeatureAligner: `brdrq_state` row coloring now applies to the full record (entire row)
- Processing logging hardening: extra brdr logging is no longer pushed to the Processing feedback widget to avoid UI flooding/stack overflow
- Added file-based logging for advanced logs: when `LOG_INFO=True`, logs are written to `brdr_show_log_info.log` in `WORK_FOLDER`
- Renamed and updated processing parameter `SHOW_LOG_INFO` to `LOG_INFO`

# v0.19.0

- Upgrade to brdr release version 0.15.6 (performance improvement)
- Added Loader for Cadastral Parcels (be) [#274]
- update UI settings window for snapStrategy [#288]
- Added SnapStrategy PREFER_ENDS_AND_ANGLES when aligning lines and points [#275]

# v0.18.2

- FeatureAligner: bugfix when using local reference layer [#282]
- FeatureAligner: bugfix when using WFS/OGC Feature API as local reference layer [#283]

# v0.18.1

- Updated UI of FeatureAligner: cleaned + icons

# v0.18.0

- Updated icons for brdrQ [#248]
- Correction layer adapted to support LineStrings [#223]
- Added Loaders for BRK (nl) [#249]
- Added filter to exclude empty geometries from the diff-layers [#256]
- brdrQ-arameters saved in qgis-project [#242]
- Possibility to autosave brdr_metadata in original layer by adding brdr_metadata-field [#241]
- Several bugfixes for empty layers, CRS-incompatibility,... [#266]

# v0.17.5

- Upgrade to brdr release version 0.15.5
- Improvement of NetworkGeometryProcessor for better stable results

# v0.17.4

- Upgrade to brdr release version 0.15.4
- Added correction layer to GRB-Updater
- FeatureAligner: Fixed list-slider
- GRB-updater: fixed brdr_metadata
- Improved brdr-installation
- Results written to geopackage (writable) instead of GeoJson
- FeatureAligner: Removed thematic web-layers from layer-combobox

# v0.17.0-3

- Upgrade to brdr release version 0.15.3 (stable API)
- brdr_formula changed to linked (meta)data brdr_metadata: actuations & observations
- Added OSMLoader to brdrQ
- added qgis minimum version (3.36) for brdrQ
- Added extra parameters to AutoCorrectBorders when using Predictions
- Added choice/enum of Processors
- Updated links to Documentation/API
- Saved settings in profile for brdrQ parameters

# v0.16.0

- Added logic for automatic non-Windows install of 'brdr' [#206]
- Added brdrQState-filter functionality to Feature Aligner [#198]
- Make plugin compatible with other CRS than 31370 en 3812 [#201]
- Unique name to resulting layers (bulk), so they stay available in the TOC [#216]
- Bugfix: Using slider without Aligner [#209]
- Bugfix: features categorised as 'unchanged' still have a small change [#214]
- Bugfix: autocorrectborders/autocorrectborders - 'only selected features does not work' [#210]

# v0.15.1

- CRS support for featureAligner

# v0.15.0

- info - version: added extra information [#180]
- Added units to the plot of the FeatureAligner [#196]
- brdrq_state: Added extra category 'not_changed' [#195]
- Toolbar-buttons customizable by user [#194]
- UI main language to English
- Bugfix: brdrq_state not added to attributes in qgis 3.34 [#191]
- FeatureAligner - Help-button - link to documentation

# v0.14.1

- Updated info - version
- Bugfix for FeatureAligner to update brdrq_state
- Reactivated processing tool Autoupdateborders

# v0.14.0

- Upgrade to brdr version 0.14.0
- Module loader improved
- Added stability parameter (brdr_stability) to retrieve stable results [#168]
- Added correction layer as output to AutoCorrectBorders (workflow) [#151][#156]
- Bugfix for AdpF loader [#181]

# v0.13.0

- Upgrade to brdr version 0.13.0
- Improvement: brdrQ-resulting-layer: adding diff-information (area) to the resultlayer [#95]
- Improvement:  FeatureAligner - deactivate grouplayer after saving geometry [#176]
- Improvement: FeatureAligner - zoom to predictions [#175]
- Bugfix: aligning gives result that is not fully correct [#174]
- Bugfix: FeatureAligner-tool with a layer in edit-modus results in crash [#172]
- Bugfix: Issue with dataset when using RDs >5meter [#170]

# v0.12.2

- Bugfix for feature-to-feature aligner

# v0.12.0

- Upgrade to brdr version 0.12.0
- Adaption ENUM OD_STRATEGY
- update diffMetrics-functions
- Use op point and line processing by network-algorithm (faster)

# v0.11.1

- Added auto-reload mechanism of brdr when upgrading plugin

# v0.11.0

- Upgrade to brdr version 0.11.0
- Added parameter ODStrategy and threshold to the GRB-Updater [#152]
- bugfix: when using a selection (subset) of a layer the brdrQ-processing tools crashed [#158]
- bugfix: featurealigner - settings: local reference layer not saved [#155]
- Added support for lines and points as thematic and reference geometry (experimental - slow)
- Adding extra snapping parameters to the featurealigner - settings dialog for line-point alignment (experimental) [#105]

# v0.10.2

- documentation fix
- fix for ID when using local reference layer

# v0.10.1

- version fix

# v0.10.0

- Upgrade to brdr version 0.10.0
- UI adapted
- Added parameter to autoupdateboders: Prediction-strategy
- Updated docs
- Added test structure

# v0.9.14

- Upgrade to brdr version 0.9.0
- Removed unused parameters for partial snapping
- Fixed bug when brdr_formula cannot be resolved

# v0.9.13

- Upgrade to brdr version 0.8.1
- issue when closing plugin (bug) [#120]
- function _thematic_preparation() to brdrQ_utils (refactoring) [#114]
- unblock processing screen when open (enhancement) [#118]
- GRB Updater: added choice of GRB-type and working without brdr_formula (enhancement) [#117]
- GRB Updater, fixed a non-existing function (bug) [#115]


# v0.9.12

- selection handling enhancement in plugin [#86]
- selectTool for selecting feature(s) on map in the plugin [#111]
- Added buttons in toolbar for version and autoupdateborders to the toolbar/menu [#107]
- clearing list of features and predictions when choosing a new layer in combobox [#108]
- warning on spinbox-change fixed (bug)  [#109]

# v0.9.11

- Optimize and block the calculation of big features when using the feature-by-feature tool, to prevent crashing [#99]
- Show waiting-icon and progressbar when waiting/calculating when using the feature-by-feature tool [#89]
- Add settings-parameter to add brdr_formula to the results of the feature-by-feature tool [#88]
- Add a control-check that a manually chosen working-foldr is writeble, (and use temp-folder if so) [#84]
- Saving the settings of the feature-by-feature tool when closing and opening tool [#94]
- Adding extra snapping parameters to the settings (disabled because of slowness on bigger features) [#105]
- Adding a evaluation-status and prediction-score to the predicted features in the feature-by-feature tool [#90]

# v0.9.10

- Upgrade to brdr version 0.6.0
- fix for handling IDs[#97]
- fix on visualisation[#85]

# v0.9.9

- Upgrade to brdr version 0.5.0
- Conversion from scripts to plugin (new installation method)
- Added experimental tool to align individual features based on predictions
- Bugfixes on ID-handling in Autocorrectborders

# v0.9.8

- Upgrade to brdr version 0.4.0
- Cleanup of variables in the scripts  [#21]
- Refinement of the progressbar, ending when process is fully complete [#54]
- Added/revised error-messages for CRS & when choosing unsupported combinations of checkboxes [#55]
- Added possibility of adding the original attributes to the result (ADD_ATTRIBUTES - default True)
- Refactored saving of result-layer: memory-geojson-layer changed by saved geojson layer (WORKFOLDER introduced as
  optional input variable for saving the resulting geojsons)

# v0.9.7

- Upgrade to brdr version 0.3.0
- Move function "update_to_actual_version" to brdr-code (generic)  [#26]
- Adding 'fixed geometries' before executing tool on thematic and referencelayer [#41]
- logging error in the QGIS-python console (print) bug fixed_with new_brdr_version [#28]
- Make predicted results for multiple relevant distences unique [#42]
- Add logic that all geojson- (multi-)polygons are explicit multipolygons

# v0.9.5

- initial version based on pyQGIS
- added exclusion of circles
- more efficient merge/union-logical
- removed resulting group layer (to prevent crashing of QGIS) - extra research needed
- add logic for openbaar domein (od_strategy)
- intermediate layers added as an advanced parameter
- Native processes as child_algorithms
- Process NonThreaded to fix QGIS from crashing
- Added advanced parameter for processing input-multipolygons as single polygon
- rewriting to use Aligner (shapely-python)
- cleanup and added docs to Aligner
- Resulting output made available for further QGIS-modelling
- added enum - parameter to download actual GRB (adp-gbg-knw)
- added enum - parameter for od-strategy
- changes implemented for refactored brdr

# older change-logs (pre-v0.9.5)

- initial version based on pyQGIS
- added exclusion of circles
- more efficient merge/union-logical
- removed resulting group layer (to prevent crashing of QGIS) - extra research needed
- add logic for openbaar domein (od_strategy)
- intermediate layers added as an advanced parameter
- Native processes as child_algorithms
- Process NonThreaded to fix QGIS from crashing
- Added advanced parameter for processing input-multipolygons as single polygons
- rewriting to use Aligner (shapely-python)
- cleanup and added docs to Aligner
- resulting output made available for further QGIS-modelling
- added enum - parameter to download actual GRB (adp-gbg-knw)
- added enum - parameter for od-strategy
- refactoring of functions to brdr-functions
- possibility to use predictor-function in brdr

# v1.2.0

- FeatureAligner: the Settings dialog follows the UI level of the brdrQ Settings: in **Simple** it only shows the reference and the maximal relevant distance (with the line "Showing basic settings. Change in brdrQ Settings."); **Advanced** also shows the OpenDomain and FullReference strategies, the processor, the snap strategy, the threshold and `brdr_metadata`. Hidden settings keep their stored values, the dialog updates when the level changes while the panel is open, and no setting keys changed. Docs EN + NL [#372]
- Settings: new brdrQ Settings window (menu `Vector` > `brdrQ` > `Settings...`, no toolbar button) with a General tab: **UI level** (Simple for new installations, Advanced for profiles that already have brdrQ settings; stored as `brdrq/ui_level`, used by later simple/advanced changes) and **Show Flanders (GRB) tools**, which hides or shows the GRB Updater in the menu, the toolbar and the Processing Toolbox without restarting QGIS (the algorithm is only hidden from the Toolbox, models keep working). New module `brdrq_config.py` with a change signal. Docs: new Settings page (EN + NL) [#370]

- Tooltips and help for the brdr concepts: the FeatureAligner (layer, features, predictions, slider, settings, save/reset), every field of its settings dialog and every parameter of Autocorrectborders, GRB Updater and Copy geometries now have a short explanation with a link target in the documentation (`concepts`); the help panel of the three Processing tools now describes what the tool does, the outputs (RESULT, DIFF, CORRECTION) and when to use predictions. The texts come from one glossary (`brdrq_help.py`) and have a Dutch translation. Parameter names, option order and defaults are unchanged [#367]

- Internal: the reference sources get stable keys (`grb:GBG`, `adpf:slot0`, `wfs:<id>`, ...) in a registry (`brdrq_reference_registry`); the index of every existing reference option in models and settings stays the same, new sources (older fiscal parcel years, saved WFS references, new brdr types) are only appended, a removed source gives a clear message instead of another source, and the FeatureAligner remembers its reference by key (the old label setting is migrated). No change in the tools [#369]

- AutoUpdateBorders: `brdr_metadata` that was saved to a file by an earlier version is read more broadly: JSON text that was encoded twice (the old GeoPackage export of brdr) and Python-style text (`{'a': 1}`) are converted and used as the earlier alignment; values that cannot be used (text cut off by a Shapefile text field, JSON that is no brdr metadata, metadata of a brdr version before 0.15.4) are ignored with a warning in the log, and the log says when the metadata field has no `last_version_date`, so every feature is checked against the current GRB. The date is in `brdr_observations`, not in `brdr_metadata`: choose `brdr_observations` as the metadata field to only check the changes since that date (docs corrected, EN + NL)
- Fixed: AutoUpdateBorders: the CORRECTION layer was not created (warning "problem generating correction layer: 'brdr_metadata'") when the RESULT has no `brdr_metadata` column, e.g. when no feature was evaluated with `brdr_observations` as metadata field
- Reference options: the fiscal parcels (ADPF) list now offers all available years, taken from brdr (`get_available_fiscal_parcel_years`) in a background task and remembered for offline use; the five most recent years keep their place in the list, older years are appended at the end so the indexes of all other options (stored in models and settings) do not change [#363]
- Autocorrectborders/AutoUpdateBorders: warnings of brdr (for example Z/M values that are dropped while loading, or geometries that are repaired) are now shown in the log as one aggregated warning per kind, with the number of messages and examples; before, they were only visible with `LOG_INFO` on (and then only in the extra log). FeatureAligner has no Processing log, so it is unchanged [#364]
- Upgrade to brdr release version 0.20.0 (the `result_time` in `brdr_metadata` now carries the UTC offset; see the brdr release notes for the other changes) [#334]
- Fixed: AutoUpdateBorders: when the `brdr_metadata` field of the thematic layer is a text field, the RESULT layer no longer gets a double-encoded JSON text (`"{\"a\": 1}"`) for the features that are not updated, which AutoUpdateBorders could not read back as metadata [#334]
- Fixed: AutoUpdateBorders: the CORRECTION layer lost `brdr_metadata` (NULL for every feature) when the thematic layer has a JSON-typed `brdr_metadata` field (GeoJSON/GeoPackage JSON column); the same for `Save Geometry` of the FeatureAligner [#334]
- Docs: explain (EN + NL) that a mixed-geometry result is split into one layer per geometry type and that only the highest-dimension layer is the Processing `RESULT` output, and that `LOAD_OUTPUT_LAYERS` off still writes (and can overwrite) the GeoPackages in the work folder [#350] [#351]
- Autocorrectborders/AutoUpdateBorders: new optional output layer `NOT_CHANGED_<suffix>` (advanced parameter `GENERATE_NOT_CHANGED_LAYER`, off by default) with the thematic features that did not change (`brdrq_state = not_changed`; for the GRB Updater also the features not affected by GRB changes), with their original attributes and geometry; the log shows the number of unchanged and changed features [#228]
- Menu and Processing Toolbox: the brdrQ menu now has the submenus **Generic** (FeatureAligner, Autocorrectborders, Copy geometries to original layer) and **Flanders (GRB)** (GRB Updater); the Processing Toolbox groups are renamed to *brdrQ - Generic* and *brdrQ - Flanders (GRB)*. Algorithm ids and parameters are unchanged, so existing models keep working [#239]
- Autocorrectborders/AutoUpdateBorders: the RESULT layer now has the columns `brdrq_state` and `brdrq_original_wkt` (appended after the existing columns), also with `GENERATE_CORRECTION_LAYER` off. RESULT and CORRECTION use the same state rules; with `PREDICTION_STRATEGY=ALL` each row gets its own state. `to_update` in RESULT means the result is not applied in CORRECTION (documented, EN + NL) [#212] [#215]
- Fixed: AutoUpdateBorders: the chosen GRB reference layer is added to the result group, as in Autocorrectborders (the actual GRB is downloaded a second time for the extent of the thematic data); not added with `LOAD_OUTPUT_LAYERS` off [#322]
- Copy geometries to original layer: new Processing algorithm (`brdrqcopygeometries`, usable in models) that copies the geometries of a CORRECTION layer back to the original thematic layer; matching on the thematic ID, only the selected `brdrq_state` values (default `auto_updated` and `manual_updated`) are copied, unmatched and duplicate IDs are reported; the changes stay in the edit buffer of the original layer (undoable) [#192]
- FeatureAligner: a WFS layer of your QGIS project can be saved in the Settings as a named reference option (`WFS - <name>`); it is stored in your QGIS profile, appears in the reference list after the built-in options and can be removed again. The features are read through the QGIS WFS layer (QGIS proxy and authentication keep working), only around the selected feature; an unreachable service gives a clear message [#268]
- Docs: "Use with an AI agent" page (EN + NL) and a brdrQ skill (`.claude/skills/brdrq-usage`) for agents such as Claude Code; the agent uses `brdr` in its own environment, never the QGIS Python [#348]
- Fixed: Autocorrectborders: with `ADD_ATTRIBUTES` the original columns in the RESULT and DIFF layers keep the field order of the thematic layer (they were sorted alphabetically); the brdr_* columns follow them [#211]
- Docs: installation troubleshooting for 'packages do not match the hashes' (EN + NL) [#333]
- Fixed: Autocorrectborders/AutoUpdateBorders: when the result contains several geometry types (e.g. polygons and lines), `OUTPUT_RESULT` was empty and the CORRECTION layer was not created; now the polygon (highest-dimension) result layer is used, a warning explains the split, and features with another result geometry type are marked to update in the CORRECTION layer [#327]
- Fixed: Autocorrectborders/AutoUpdateBorders: with `LOAD_OUTPUT_LAYERS` off, existing project layers with the same name as an output layer (RESULT, DIFF, CORRECTION, ...) are no longer removed; with it on, they are still replaced [#331]
- Fixed: Autocorrectborders/AutoUpdateBorders: time, binary (blob) and NULL attribute values are converted to plain Python before they are passed to brdr, so the RESULT/DIFF export no longer fails or writes the text "NULL" or a Qt object; a NULL `brdr_metadata` value is treated as no metadata [#326]
- Fixed: FeatureAligner: `Save Geometry` writes `brdr_metadata` as JSON (it was a Python repr that AutoUpdateBorders could not read); without metadata, Save and Reset empty the field (NULL) instead of writing `{}` [#329]
- Fixed: AutoUpdateBorders: the log now shows how many features were affected by GRB changes (updated, to check, unchanged) and how many were not; when no feature changes it says "nothing to update" (this message was never shown before). The output layers are still created [#330]
- FeatureAligner: a local reference layer in another CRS than the thematic layer is reprojected on the fly to the thematic CRS (as the bulk tools do) instead of being refused; a reference layer without CRS is still refused [#328]
- Fixed: Docs: the dropdown menus of the top navigation bar of the documentation site open as a floating menu below the bar again, instead of showing a scrollbar inside the bar [#379]

# v1.1.0

- Upgrade to brdr release version 0.19.0
- Uses the current brdr export API (`AlignerResult.to_geojson`) instead of the deprecated `get_results_as_geojson`, which is removed in brdr 0.20
- Installation of brdr and its dependencies: progress dialog with cancel, time limits, clear restart message, no changes to the QGIS Python environment (user site on Windows, plugin `deps` folder on macOS/Linux) [#318 #321]
- brdrQ always uses its own brdr installation: package folders of other plugins (such as the qpip dependencies folder) are ignored when installing, an installation that depended on them is repaired at startup, and another brdr copy there is mentioned in the log
- Autocorrectborders/AutoUpdateBorders: new parameters `GENERATE_CORRECTION_LAYER` (optional review layer) and `LOAD_OUTPUT_LAYERS` (for Model Designer workflows)
- Thematic IDs are validated: empty or duplicate IDs stop the run with a clear message; reference features with an empty or duplicate ID are skipped with a warning
- A thematic layer without CRS or with a geographic CRS is refused with a clear message; a local reference layer in another CRS is reprojected (bulk tools)
- Predictions now include the maximum relevant distance; a negative relevant distance is refused
- Work folder: a relative path is placed in the project folder (or home folder); a warning is shown when a temporary folder is used; the log shows the output folder
- FeatureAligner: Save and Reset write geometry and brdrQ fields in one edit session; Reset can no longer empty a geometry
- FeatureAligner: a typed relevant distance snaps to the nearest calculated step
- Fixed: QGIS could crash (access violation) during Autocorrectborders, AutoUpdateBorders and FeatureAligner: brdr 0.18.0/0.18.1 shared geometries between its parallel threads (fixed in brdr 0.19.0)
- Autocorrectborders can optionally process features in batches, with progress updates and cancellation checks between batches; enable `PROCESS_IN_BATCHES` to use batches, or leave it off to process all features in one brdr call
- Fixed: the WKT output window failed to open on QGIS 4 (Qt6)
- QGIS 4: scoped Qt/QGIS enums throughout the plugin, so the pyqgis4-checker reports no warnings
- FeatureAligner: maximal relevant distance up to 100 m (was 25 m), with steps of 1 m above 50 m and a message from 25 m on that the calculation can take longer
- FeatureAligner: on-the-fly references (GRB, ADPF, cadastral parcels, BRK) are downloaded within the maximal relevant distance around the feature, so reference features further than 10 m away are no longer missing
- FeatureAligner: predictions are sorted on score (best first)
- FeatureAligner: align only a part of the selected feature by drawing a processing area on the map; outside this area the geometry stays unchanged
- Fixed: FeatureAligner `Save Geometry` failed on a layer with a `brdr_metadata` field (such as a `CORRECTION_` layer) when `Add brdr_metadata?` was off; the field is now emptied instead
- The available ADPF years are looked up in the background, without blocking QGIS
- Fixed: plugin failed to load on Python 3.11; error when a feature had no result in the correction layer; saved settings with an out-of-range option
- Cleanup: removed unused Bulk Aligner and help dialogs, debug output, and the application-wide event filter; toolbar and translator are removed on unload
- Docs: new Getting started, Concepts and Output attributes pages, every tool parameter explained with its choices and their effect, rewritten home and FeatureAligner pages, installation troubleshooting (EN + NL)

# v1.0.0

- Upgrade to brdr release version 0.17.3
- Fix for Adpf-versions [#310]
- Release to v1 (based on v0.21.0-stability period) 

# v0.21.0

- Upgrade to brdr release version 0.16.0
- FeatureAligner cleanup UI [#301 #303]
- FeatureALigner: fixed bugs with double triggers [#300 #302]
- FeatureAligner: improved loading features [#296]
- Added dutch (nl) version to docs

# v0.20.1

- Bugfix for closing brdrQ-plugin

# v0.20.0

- QGIS3/QGIS4 compatibility: Improved Qt5/Qt6 compatibility across plugin UI and tests (enum/API compatibility wrappers)
- FeatureAligner: switched feature list UI handling to table-based flow in tests and removed duplicate alignment triggers on feature selection
- FeatureAligner: improved save/reset behavior to avoid immediate re-alignment after save, so reset remains possible
- FeatureAligner: prediction table now hides empty-geometry predictions
- FeatureAligner: evaluation values are displayed without enum prefix
- FeatureAligner: `brdrq_state` row coloring now applies to the full record (entire row)
- Processing logging hardening: extra brdr logging is no longer pushed to the Processing feedback widget to avoid UI flooding/stack overflow
- Added file-based logging for advanced logs: when `LOG_INFO=True`, logs are written to `brdr_show_log_info.log` in `WORK_FOLDER`
- Renamed and updated processing parameter `SHOW_LOG_INFO` to `LOG_INFO`

# v0.19.0

- Upgrade to brdr release version 0.15.6 (performance improvement)
- Added Loader for Cadastral Parcels (be) [#274]
- update UI settings window for snapStrategy [#288]
- Added SnapStrategy PREFER_ENDS_AND_ANGLES when aligning lines and points [#275]

# v0.18.2

- FeatureAligner: bugfix when using local reference layer [#282]
- FeatureAligner: bugfix when using WFS/OGC Feature API as local reference layer [#283]

# v0.18.1

- Updated UI of FeatureAligner: cleaned + icons

# v0.18.0

- Updated icons for brdrQ [#248]
- Correction layer adapted to support LineStrings [#223]
- Added Loaders for BRK (nl) [#249]
- Added filter to exclude empty geometries from the diff-layers [#256]
- brdrQ-arameters saved in qgis-project [#242]
- Possibility to autosave brdr_metadata in original layer by adding brdr_metadata-field [#241]
- Several bugfixes for empty layers, CRS-incompatibility,... [#266]

# v0.17.5

- Upgrade to brdr release version 0.15.5
- Improvement of NetworkGeometryProcessor for better stable results

# v0.17.4

- Upgrade to brdr release version 0.15.4
- Added correction layer to GRB-Updater
- FeatureAligner: Fixed list-slider
- GRB-updater: fixed brdr_metadata
- Improved brdr-installation
- Results written to geopackage (writable) instead of GeoJson
- FeatureAligner: Removed thematic web-layers from layer-combobox

# v0.17.0-3

- Upgrade to brdr release version 0.15.3 (stable API)
- brdr_formula changed to linked (meta)data brdr_metadata: actuations & observations
- Added OSMLoader to brdrQ
- added qgis minimum version (3.36) for brdrQ
- Added extra parameters to AutoCorrectBorders when using Predictions
- Added choice/enum of Processors
- Updated links to Documentation/API
- Saved settings in profile for brdrQ parameters

# v0.16.0

- Added logic for automatic non-Windows install of 'brdr' [#206]
- Added brdrQState-filter functionality to Feature Aligner [#198]
- Make plugin compatible with other CRS than 31370 en 3812 [#201]
- Unique name to resulting layers (bulk), so they stay available in the TOC [#216]
- Bugfix: Using slider without Aligner [#209]
- Bugfix: features categorised as 'unchanged' still have a small change [#214]
- Bugfix: autocorrectborders/autocorrectborders - 'only selected features does not work' [#210]

# v0.15.1

- CRS support for featureAligner

# v0.15.0

- info - version: added extra information [#180]
- Added units to the plot of the FeatureAligner [#196]
- brdrq_state: Added extra category 'not_changed' [#195]
- Toolbar-buttons customizable by user [#194]
- UI main language to English
- Bugfix: brdrq_state not added to attributes in qgis 3.34 [#191]
- FeatureAligner - Help-button - link to documentation

# v0.14.1

- Updated info - version
- Bugfix for FeatureAligner to update brdrq_state
- Reactivated processing tool Autoupdateborders

# v0.14.0

- Upgrade to brdr version 0.14.0
- Module loader improved
- Added stability parameter (brdr_stability) to retrieve stable results [#168]
- Added correction layer as output to AutoCorrectBorders (workflow) [#151][#156]
- Bugfix for AdpF loader [#181]

# v0.13.0

- Upgrade to brdr version 0.13.0
- Improvement: brdrQ-resulting-layer: adding diff-information (area) to the resultlayer [#95]
- Improvement:  FeatureAligner - deactivate grouplayer after saving geometry [#176]
- Improvement: FeatureAligner - zoom to predictions [#175]
- Bugfix: aligning gives result that is not fully correct [#174]
- Bugfix: FeatureAligner-tool with a layer in edit-modus results in crash [#172]
- Bugfix: Issue with dataset when using RDs >5meter [#170]

# v0.12.2

- Bugfix for feature-to-feature aligner

# v0.12.0

- Upgrade to brdr version 0.12.0
- Adaption ENUM OD_STRATEGY
- update diffMetrics-functions
- Use op point and line processing by network-algorithm (faster)

# v0.11.1

- Added auto-reload mechanism of brdr when upgrading plugin

# v0.11.0

- Upgrade to brdr version 0.11.0
- Added parameter ODStrategy and threshold to the GRB-Updater [#152]
- bugfix: when using a selection (subset) of a layer the brdrQ-processing tools crashed [#158]
- bugfix: featurealigner - settings: local reference layer not saved [#155]
- Added support for lines and points as thematic and reference geometry (experimental - slow)
- Adding extra snapping parameters to the featurealigner - settings dialog for line-point alignment (experimental) [#105]

# v0.10.2

- documentation fix
- fix for ID when using local reference layer

# v0.10.1

- version fix

# v0.10.0

- Upgrade to brdr version 0.10.0
- UI adapted
- Added parameter to autoupdateboders: Prediction-strategy
- Updated docs
- Added test structure

# v0.9.14

- Upgrade to brdr version 0.9.0
- Removed unused parameters for partial snapping
- Fixed bug when brdr_formula cannot be resolved

# v0.9.13

- Upgrade to brdr version 0.8.1
- issue when closing plugin (bug) [#120]
- function _thematic_preparation() to brdrQ_utils (refactoring) [#114]
- unblock processing screen when open (enhancement) [#118]
- GRB Updater: added choice of GRB-type and working without brdr_formula (enhancement) [#117]
- GRB Updater, fixed a non-existing function (bug) [#115]


# v0.9.12

- selection handling enhancement in plugin [#86]
- selectTool for selecting feature(s) on map in the plugin [#111]
- Added buttons in toolbar for version and autoupdateborders to the toolbar/menu [#107]
- clearing list of features and predictions when choosing a new layer in combobox [#108]
- warning on spinbox-change fixed (bug)  [#109]

# v0.9.11

- Optimize and block the calculation of big features when using the feature-by-feature tool, to prevent crashing [#99]
- Show waiting-icon and progressbar when waiting/calculating when using the feature-by-feature tool [#89]
- Add settings-parameter to add brdr_formula to the results of the feature-by-feature tool [#88]
- Add a control-check that a manually chosen working-foldr is writeble, (and use temp-folder if so) [#84]
- Saving the settings of the feature-by-feature tool when closing and opening tool [#94]
- Adding extra snapping parameters to the settings (disabled because of slowness on bigger features) [#105]
- Adding a evaluation-status and prediction-score to the predicted features in the feature-by-feature tool [#90]

# v0.9.10

- Upgrade to brdr version 0.6.0
- fix for handling IDs[#97]
- fix on visualisation[#85]

# v0.9.9

- Upgrade to brdr version 0.5.0
- Conversion from scripts to plugin (new installation method)
- Added experimental tool to align individual features based on predictions
- Bugfixes on ID-handling in Autocorrectborders

# v0.9.8

- Upgrade to brdr version 0.4.0
- Cleanup of variables in the scripts  [#21]
- Refinement of the progressbar, ending when process is fully complete [#54]
- Added/revised error-messages for CRS & when choosing unsupported combinations of checkboxes [#55]
- Added possibility of adding the original attributes to the result (ADD_ATTRIBUTES - default True)
- Refactored saving of result-layer: memory-geojson-layer changed by saved geojson layer (WORKFOLDER introduced as
  optional input variable for saving the resulting geojsons)

# v0.9.7

- Upgrade to brdr version 0.3.0
- Move function "update_to_actual_version" to brdr-code (generic)  [#26]
- Adding 'fixed geometries' before executing tool on thematic and referencelayer [#41]
- logging error in the QGIS-python console (print) bug fixed_with new_brdr_version [#28]
- Make predicted results for multiple relevant distences unique [#42]
- Add logic that all geojson- (multi-)polygons are explicit multipolygons

# v0.9.5

- initial version based on pyQGIS
- added exclusion of circles
- more efficient merge/union-logical
- removed resulting group layer (to prevent crashing of QGIS) - extra research needed
- add logic for openbaar domein (od_strategy)
- intermediate layers added as an advanced parameter
- Native processes as child_algorithms
- Process NonThreaded to fix QGIS from crashing
- Added advanced parameter for processing input-multipolygons as single polygon
- rewriting to use Aligner (shapely-python)
- cleanup and added docs to Aligner
- Resulting output made available for further QGIS-modelling
- added enum - parameter to download actual GRB (adp-gbg-knw)
- added enum - parameter for od-strategy
- changes implemented for refactored brdr

# older change-logs (pre-v0.9.5)

- initial version based on pyQGIS
- added exclusion of circles
- more efficient merge/union-logical
- removed resulting group layer (to prevent crashing of QGIS) - extra research needed
- add logic for openbaar domein (od_strategy)
- intermediate layers added as an advanced parameter
- Native processes as child_algorithms
- Process NonThreaded to fix QGIS from crashing
- Added advanced parameter for processing input-multipolygons as single polygons
- rewriting to use Aligner (shapely-python)
- cleanup and added docs to Aligner
- resulting output made available for further QGIS-modelling
- added enum - parameter to download actual GRB (adp-gbg-knw)
- added enum - parameter for od-strategy
- refactoring of functions to brdr-functions
- possibility to use predictor-function in brdr

# v1.2.0

- Autocorrectborders and GRB Updater: the basic parameters come first in the dialog and the rest is under **Advanced Parameters**. **Use predictions** (Autocorrectborders) and **Metadata field** (GRB Updater) moved from advanced to basic; the advanced parameters are ordered by importance, and the debug and performance switches (`PROCESS_IN_BATCHES`, `SHOW_INTERMEDIATE_LAYERS`, `LOG_INFO`) come last. The log of every run lists the values used for the advanced parameters (`Advanced parameters used: ...`). Parameters are not hidden in the Simple UI level: a spike showed that a hidden parameter loses its stored value when a model step is edited in the Model Designer. Parameter names, option order and defaults are unchanged. Docs (EN + NL) list basic and advanced parameters per tool [#373]
- Autocorrectborders/GRB Updater: after a run (with `LOAD_OUTPUT_LAYERS` on, in QGIS) the message bar shows a **Review in FeatureAligner** button that opens the FeatureAligner on the selected RESULT feature (else the first `to_review`/`to_update` feature) of the thematic layer, with the reference of the run; when the FeatureAligner has no equivalent reference, the message says so instead of guessing. Not shown in models and headless runs; parameters and outputs are unchanged. Docs EN + NL [#375]

- Tool names: one naming scheme in the menu, the toolbar and the Processing Toolbox, brand names first and the purpose in a tooltip and the short description: **FeatureAligner**, **Autocorrectborders (bulk)**, **Copy geometries** and **GRB Updater (Flanders)** (before: "Feature Aligner (individual predictions)", "brdrQ - AutoCorrectBorders", "Copy geometries to original layer" and "GRB Updater (bulk)"). The Toolbox groups are called **Generic** and **Flanders (GRB)** like the menu, the provider is called **brdrQ**; the menu texts are now translatable. The parameters of Autocorrectborders, GRB Updater and Copy geometries get plain labels (no HTML headers, no ALL CAPS or raw names, for example `Relevant distance (m)`, `Review percentage (%)`, `Local reference layer (only if Reference is LOCREF)`); the explanation stays in the parameter help. Algorithm ids, group ids, parameter names, option order and defaults are unchanged (snapshot test). Docs (EN + NL) and the agent skill use the same names [#368]

- Settings: new brdrQ Settings window (menu `Vector` > `brdrQ` > `Settings...`, no toolbar button) with a General tab: **UI level** (Simple for new installations, Advanced for profiles that already have brdrQ settings; stored as `brdrq/ui_level`, used by later simple/advanced changes) and **Show Flanders (GRB) tools**, which hides or shows the GRB Updater in the menu, the toolbar and the Processing Toolbox without restarting QGIS (the algorithm is only hidden from the Toolbox, models keep working). New module `brdrq_config.py` with a change signal. Docs: new Settings page (EN + NL) [#370]

- Tooltips and help for the brdr concepts: the FeatureAligner (layer, features, predictions, slider, settings, save/reset), every field of its settings dialog and every parameter of Autocorrectborders, GRB Updater and Copy geometries now have a short explanation with a link target in the documentation (`concepts`); the help panel of the three Processing tools now describes what the tool does, the outputs (RESULT, DIFF, CORRECTION) and when to use predictions. The texts come from one glossary (`brdrq_help.py`) and have a Dutch translation. Parameter names, option order and defaults are unchanged [#367]

- Internal: the reference sources get stable keys (`grb:GBG`, `adpf:slot0`, `wfs:<id>`, ...) in a registry (`brdrq_reference_registry`); the index of every existing reference option in models and settings stays the same, new sources (older fiscal parcel years, saved WFS references, new brdr types) are only appended, a removed source gives a clear message instead of another source, and the FeatureAligner remembers its reference by key (the old label setting is migrated). No change in the tools [#369]

- AutoUpdateBorders: `brdr_metadata` that was saved to a file by an earlier version is read more broadly: JSON text that was encoded twice (the old GeoPackage export of brdr) and Python-style text (`{'a': 1}`) are converted and used as the earlier alignment; values that cannot be used (text cut off by a Shapefile text field, JSON that is no brdr metadata, metadata of a brdr version before 0.15.4) are ignored with a warning in the log, and the log says when the metadata field has no `last_version_date`, so every feature is checked against the current GRB. The date is in `brdr_observations`, not in `brdr_metadata`: choose `brdr_observations` as the metadata field to only check the changes since that date (docs corrected, EN + NL)
- Fixed: AutoUpdateBorders: the CORRECTION layer was not created (warning "problem generating correction layer: 'brdr_metadata'") when the RESULT has no `brdr_metadata` column, e.g. when no feature was evaluated with `brdr_observations` as metadata field
- Reference options: the fiscal parcels (ADPF) list now offers all available years, taken from brdr (`get_available_fiscal_parcel_years`) in a background task and remembered for offline use; the five most recent years keep their place in the list, older years are appended at the end so the indexes of all other options (stored in models and settings) do not change [#363]
- Autocorrectborders/AutoUpdateBorders: warnings of brdr (for example Z/M values that are dropped while loading, or geometries that are repaired) are now shown in the log as one aggregated warning per kind, with the number of messages and examples; before, they were only visible with `LOG_INFO` on (and then only in the extra log). FeatureAligner has no Processing log, so it is unchanged [#364]
- Upgrade to brdr release version 0.20.0 (the `result_time` in `brdr_metadata` now carries the UTC offset; see the brdr release notes for the other changes) [#334]
- Fixed: AutoUpdateBorders: when the `brdr_metadata` field of the thematic layer is a text field, the RESULT layer no longer gets a double-encoded JSON text (`"{\"a\": 1}"`) for the features that are not updated, which AutoUpdateBorders could not read back as metadata [#334]
- Fixed: AutoUpdateBorders: the CORRECTION layer lost `brdr_metadata` (NULL for every feature) when the thematic layer has a JSON-typed `brdr_metadata` field (GeoJSON/GeoPackage JSON column); the same for `Save Geometry` of the FeatureAligner [#334]
- Docs: explain (EN + NL) that a mixed-geometry result is split into one layer per geometry type and that only the highest-dimension layer is the Processing `RESULT` output, and that `LOAD_OUTPUT_LAYERS` off still writes (and can overwrite) the GeoPackages in the work folder [#350] [#351]
- Autocorrectborders/AutoUpdateBorders: new optional output layer `NOT_CHANGED_<suffix>` (advanced parameter `GENERATE_NOT_CHANGED_LAYER`, off by default) with the thematic features that did not change (`brdrq_state = not_changed`; for the GRB Updater also the features not affected by GRB changes), with their original attributes and geometry; the log shows the number of unchanged and changed features [#228]
- Menu and Processing Toolbox: the brdrQ menu now has the submenus **Generic** (FeatureAligner, Autocorrectborders, Copy geometries to original layer) and **Flanders (GRB)** (GRB Updater); the Processing Toolbox groups are renamed to *brdrQ - Generic* and *brdrQ - Flanders (GRB)*. Algorithm ids and parameters are unchanged, so existing models keep working [#239]
- Autocorrectborders/AutoUpdateBorders: the RESULT layer now has the columns `brdrq_state` and `brdrq_original_wkt` (appended after the existing columns), also with `GENERATE_CORRECTION_LAYER` off. RESULT and CORRECTION use the same state rules; with `PREDICTION_STRATEGY=ALL` each row gets its own state. `to_update` in RESULT means the result is not applied in CORRECTION (documented, EN + NL) [#212] [#215]
- Fixed: AutoUpdateBorders: the chosen GRB reference layer is added to the result group, as in Autocorrectborders (the actual GRB is downloaded a second time for the extent of the thematic data); not added with `LOAD_OUTPUT_LAYERS` off [#322]
- Copy geometries to original layer: new Processing algorithm (`brdrqcopygeometries`, usable in models) that copies the geometries of a CORRECTION layer back to the original thematic layer; matching on the thematic ID, only the selected `brdrq_state` values (default `auto_updated` and `manual_updated`) are copied, unmatched and duplicate IDs are reported; the changes stay in the edit buffer of the original layer (undoable) [#192]
- FeatureAligner: a WFS layer of your QGIS project can be saved in the Settings as a named reference option (`WFS - <name>`); it is stored in your QGIS profile, appears in the reference list after the built-in options and can be removed again. The features are read through the QGIS WFS layer (QGIS proxy and authentication keep working), only around the selected feature; an unreachable service gives a clear message [#268]
- Docs: "Use with an AI agent" page (EN + NL) and a brdrQ skill (`.claude/skills/brdrq-usage`) for agents such as Claude Code; the agent uses `brdr` in its own environment, never the QGIS Python [#348]
- Fixed: Autocorrectborders: with `ADD_ATTRIBUTES` the original columns in the RESULT and DIFF layers keep the field order of the thematic layer (they were sorted alphabetically); the brdr_* columns follow them [#211]
- Docs: installation troubleshooting for 'packages do not match the hashes' (EN + NL) [#333]
- Fixed: Autocorrectborders/AutoUpdateBorders: when the result contains several geometry types (e.g. polygons and lines), `OUTPUT_RESULT` was empty and the CORRECTION layer was not created; now the polygon (highest-dimension) result layer is used, a warning explains the split, and features with another result geometry type are marked to update in the CORRECTION layer [#327]
- Fixed: Autocorrectborders/AutoUpdateBorders: with `LOAD_OUTPUT_LAYERS` off, existing project layers with the same name as an output layer (RESULT, DIFF, CORRECTION, ...) are no longer removed; with it on, they are still replaced [#331]
- Fixed: Autocorrectborders/AutoUpdateBorders: time, binary (blob) and NULL attribute values are converted to plain Python before they are passed to brdr, so the RESULT/DIFF export no longer fails or writes the text "NULL" or a Qt object; a NULL `brdr_metadata` value is treated as no metadata [#326]
- Fixed: FeatureAligner: `Save Geometry` writes `brdr_metadata` as JSON (it was a Python repr that AutoUpdateBorders could not read); without metadata, Save and Reset empty the field (NULL) instead of writing `{}` [#329]
- Fixed: AutoUpdateBorders: the log now shows how many features were affected by GRB changes (updated, to check, unchanged) and how many were not; when no feature changes it says "nothing to update" (this message was never shown before). The output layers are still created [#330]
- FeatureAligner: a local reference layer in another CRS than the thematic layer is reprojected on the fly to the thematic CRS (as the bulk tools do) instead of being refused; a reference layer without CRS is still refused [#328]
- Fixed: Docs: the dropdown menus of the top navigation bar of the documentation site open as a floating menu below the bar again, instead of showing a scrollbar inside the bar [#379]

# v1.1.0

- Upgrade to brdr release version 0.19.0
- Uses the current brdr export API (`AlignerResult.to_geojson`) instead of the deprecated `get_results_as_geojson`, which is removed in brdr 0.20
- Installation of brdr and its dependencies: progress dialog with cancel, time limits, clear restart message, no changes to the QGIS Python environment (user site on Windows, plugin `deps` folder on macOS/Linux) [#318 #321]
- brdrQ always uses its own brdr installation: package folders of other plugins (such as the qpip dependencies folder) are ignored when installing, an installation that depended on them is repaired at startup, and another brdr copy there is mentioned in the log
- Autocorrectborders/AutoUpdateBorders: new parameters `GENERATE_CORRECTION_LAYER` (optional review layer) and `LOAD_OUTPUT_LAYERS` (for Model Designer workflows)
- Thematic IDs are validated: empty or duplicate IDs stop the run with a clear message; reference features with an empty or duplicate ID are skipped with a warning
- A thematic layer without CRS or with a geographic CRS is refused with a clear message; a local reference layer in another CRS is reprojected (bulk tools)
- Predictions now include the maximum relevant distance; a negative relevant distance is refused
- Work folder: a relative path is placed in the project folder (or home folder); a warning is shown when a temporary folder is used; the log shows the output folder
- FeatureAligner: Save and Reset write geometry and brdrQ fields in one edit session; Reset can no longer empty a geometry
- FeatureAligner: a typed relevant distance snaps to the nearest calculated step
- Fixed: QGIS could crash (access violation) during Autocorrectborders, AutoUpdateBorders and FeatureAligner: brdr 0.18.0/0.18.1 shared geometries between its parallel threads (fixed in brdr 0.19.0)
- Autocorrectborders can optionally process features in batches, with progress updates and cancellation checks between batches; enable `PROCESS_IN_BATCHES` to use batches, or leave it off to process all features in one brdr call
- Fixed: the WKT output window failed to open on QGIS 4 (Qt6)
- QGIS 4: scoped Qt/QGIS enums throughout the plugin, so the pyqgis4-checker reports no warnings
- FeatureAligner: maximal relevant distance up to 100 m (was 25 m), with steps of 1 m above 50 m and a message from 25 m on that the calculation can take longer
- FeatureAligner: on-the-fly references (GRB, ADPF, cadastral parcels, BRK) are downloaded within the maximal relevant distance around the feature, so reference features further than 10 m away are no longer missing
- FeatureAligner: predictions are sorted on score (best first)
- FeatureAligner: align only a part of the selected feature by drawing a processing area on the map; outside this area the geometry stays unchanged
- Fixed: FeatureAligner `Save Geometry` failed on a layer with a `brdr_metadata` field (such as a `CORRECTION_` layer) when `Add brdr_metadata?` was off; the field is now emptied instead
- The available ADPF years are looked up in the background, without blocking QGIS
- Fixed: plugin failed to load on Python 3.11; error when a feature had no result in the correction layer; saved settings with an out-of-range option
- Cleanup: removed unused Bulk Aligner and help dialogs, debug output, and the application-wide event filter; toolbar and translator are removed on unload
- Docs: new Getting started, Concepts and Output attributes pages, every tool parameter explained with its choices and their effect, rewritten home and FeatureAligner pages, installation troubleshooting (EN + NL)

# v1.0.0

- Upgrade to brdr release version 0.17.3
- Fix for Adpf-versions [#310]
- Release to v1 (based on v0.21.0-stability period) 

# v0.21.0

- Upgrade to brdr release version 0.16.0
- FeatureAligner cleanup UI [#301 #303]
- FeatureALigner: fixed bugs with double triggers [#300 #302]
- FeatureAligner: improved loading features [#296]
- Added dutch (nl) version to docs

# v0.20.1

- Bugfix for closing brdrQ-plugin

# v0.20.0

- QGIS3/QGIS4 compatibility: Improved Qt5/Qt6 compatibility across plugin UI and tests (enum/API compatibility wrappers)
- FeatureAligner: switched feature list UI handling to table-based flow in tests and removed duplicate alignment triggers on feature selection
- FeatureAligner: improved save/reset behavior to avoid immediate re-alignment after save, so reset remains possible
- FeatureAligner: prediction table now hides empty-geometry predictions
- FeatureAligner: evaluation values are displayed without enum prefix
- FeatureAligner: `brdrq_state` row coloring now applies to the full record (entire row)
- Processing logging hardening: extra brdr logging is no longer pushed to the Processing feedback widget to avoid UI flooding/stack overflow
- Added file-based logging for advanced logs: when `LOG_INFO=True`, logs are written to `brdr_show_log_info.log` in `WORK_FOLDER`
- Renamed and updated processing parameter `SHOW_LOG_INFO` to `LOG_INFO`

# v0.19.0

- Upgrade to brdr release version 0.15.6 (performance improvement)
- Added Loader for Cadastral Parcels (be) [#274]
- update UI settings window for snapStrategy [#288]
- Added SnapStrategy PREFER_ENDS_AND_ANGLES when aligning lines and points [#275]

# v0.18.2

- FeatureAligner: bugfix when using local reference layer [#282]
- FeatureAligner: bugfix when using WFS/OGC Feature API as local reference layer [#283]

# v0.18.1

- Updated UI of FeatureAligner: cleaned + icons

# v0.18.0

- Updated icons for brdrQ [#248]
- Correction layer adapted to support LineStrings [#223]
- Added Loaders for BRK (nl) [#249]
- Added filter to exclude empty geometries from the diff-layers [#256]
- brdrQ-arameters saved in qgis-project [#242]
- Possibility to autosave brdr_metadata in original layer by adding brdr_metadata-field [#241]
- Several bugfixes for empty layers, CRS-incompatibility,... [#266]

# v0.17.5

- Upgrade to brdr release version 0.15.5
- Improvement of NetworkGeometryProcessor for better stable results

# v0.17.4

- Upgrade to brdr release version 0.15.4
- Added correction layer to GRB-Updater
- FeatureAligner: Fixed list-slider
- GRB-updater: fixed brdr_metadata
- Improved brdr-installation
- Results written to geopackage (writable) instead of GeoJson
- FeatureAligner: Removed thematic web-layers from layer-combobox

# v0.17.0-3

- Upgrade to brdr release version 0.15.3 (stable API)
- brdr_formula changed to linked (meta)data brdr_metadata: actuations & observations
- Added OSMLoader to brdrQ
- added qgis minimum version (3.36) for brdrQ
- Added extra parameters to AutoCorrectBorders when using Predictions
- Added choice/enum of Processors
- Updated links to Documentation/API
- Saved settings in profile for brdrQ parameters

# v0.16.0

- Added logic for automatic non-Windows install of 'brdr' [#206]
- Added brdrQState-filter functionality to Feature Aligner [#198]
- Make plugin compatible with other CRS than 31370 en 3812 [#201]
- Unique name to resulting layers (bulk), so they stay available in the TOC [#216]
- Bugfix: Using slider without Aligner [#209]
- Bugfix: features categorised as 'unchanged' still have a small change [#214]
- Bugfix: autocorrectborders/autocorrectborders - 'only selected features does not work' [#210]

# v0.15.1

- CRS support for featureAligner

# v0.15.0

- info - version: added extra information [#180]
- Added units to the plot of the FeatureAligner [#196]
- brdrq_state: Added extra category 'not_changed' [#195]
- Toolbar-buttons customizable by user [#194]
- UI main language to English
- Bugfix: brdrq_state not added to attributes in qgis 3.34 [#191]
- FeatureAligner - Help-button - link to documentation

# v0.14.1

- Updated info - version
- Bugfix for FeatureAligner to update brdrq_state
- Reactivated processing tool Autoupdateborders

# v0.14.0

- Upgrade to brdr version 0.14.0
- Module loader improved
- Added stability parameter (brdr_stability) to retrieve stable results [#168]
- Added correction layer as output to AutoCorrectBorders (workflow) [#151][#156]
- Bugfix for AdpF loader [#181]

# v0.13.0

- Upgrade to brdr version 0.13.0
- Improvement: brdrQ-resulting-layer: adding diff-information (area) to the resultlayer [#95]
- Improvement:  FeatureAligner - deactivate grouplayer after saving geometry [#176]
- Improvement: FeatureAligner - zoom to predictions [#175]
- Bugfix: aligning gives result that is not fully correct [#174]
- Bugfix: FeatureAligner-tool with a layer in edit-modus results in crash [#172]
- Bugfix: Issue with dataset when using RDs >5meter [#170]

# v0.12.2

- Bugfix for feature-to-feature aligner

# v0.12.0

- Upgrade to brdr version 0.12.0
- Adaption ENUM OD_STRATEGY
- update diffMetrics-functions
- Use op point and line processing by network-algorithm (faster)

# v0.11.1

- Added auto-reload mechanism of brdr when upgrading plugin

# v0.11.0

- Upgrade to brdr version 0.11.0
- Added parameter ODStrategy and threshold to the GRB-Updater [#152]
- bugfix: when using a selection (subset) of a layer the brdrQ-processing tools crashed [#158]
- bugfix: featurealigner - settings: local reference layer not saved [#155]
- Added support for lines and points as thematic and reference geometry (experimental - slow)
- Adding extra snapping parameters to the featurealigner - settings dialog for line-point alignment (experimental) [#105]

# v0.10.2

- documentation fix
- fix for ID when using local reference layer

# v0.10.1

- version fix

# v0.10.0

- Upgrade to brdr version 0.10.0
- UI adapted
- Added parameter to autoupdateboders: Prediction-strategy
- Updated docs
- Added test structure

# v0.9.14

- Upgrade to brdr version 0.9.0
- Removed unused parameters for partial snapping
- Fixed bug when brdr_formula cannot be resolved

# v0.9.13

- Upgrade to brdr version 0.8.1
- issue when closing plugin (bug) [#120]
- function _thematic_preparation() to brdrQ_utils (refactoring) [#114]
- unblock processing screen when open (enhancement) [#118]
- GRB Updater: added choice of GRB-type and working without brdr_formula (enhancement) [#117]
- GRB Updater, fixed a non-existing function (bug) [#115]


# v0.9.12

- selection handling enhancement in plugin [#86]
- selectTool for selecting feature(s) on map in the plugin [#111]
- Added buttons in toolbar for version and autoupdateborders to the toolbar/menu [#107]
- clearing list of features and predictions when choosing a new layer in combobox [#108]
- warning on spinbox-change fixed (bug)  [#109]

# v0.9.11

- Optimize and block the calculation of big features when using the feature-by-feature tool, to prevent crashing [#99]
- Show waiting-icon and progressbar when waiting/calculating when using the feature-by-feature tool [#89]
- Add settings-parameter to add brdr_formula to the results of the feature-by-feature tool [#88]
- Add a control-check that a manually chosen working-foldr is writeble, (and use temp-folder if so) [#84]
- Saving the settings of the feature-by-feature tool when closing and opening tool [#94]
- Adding extra snapping parameters to the settings (disabled because of slowness on bigger features) [#105]
- Adding a evaluation-status and prediction-score to the predicted features in the feature-by-feature tool [#90]

# v0.9.10

- Upgrade to brdr version 0.6.0
- fix for handling IDs[#97]
- fix on visualisation[#85]

# v0.9.9

- Upgrade to brdr version 0.5.0
- Conversion from scripts to plugin (new installation method)
- Added experimental tool to align individual features based on predictions
- Bugfixes on ID-handling in Autocorrectborders

# v0.9.8

- Upgrade to brdr version 0.4.0
- Cleanup of variables in the scripts  [#21]
- Refinement of the progressbar, ending when process is fully complete [#54]
- Added/revised error-messages for CRS & when choosing unsupported combinations of checkboxes [#55]
- Added possibility of adding the original attributes to the result (ADD_ATTRIBUTES - default True)
- Refactored saving of result-layer: memory-geojson-layer changed by saved geojson layer (WORKFOLDER introduced as
  optional input variable for saving the resulting geojsons)

# v0.9.7

- Upgrade to brdr version 0.3.0
- Move function "update_to_actual_version" to brdr-code (generic)  [#26]
- Adding 'fixed geometries' before executing tool on thematic and referencelayer [#41]
- logging error in the QGIS-python console (print) bug fixed_with new_brdr_version [#28]
- Make predicted results for multiple relevant distences unique [#42]
- Add logic that all geojson- (multi-)polygons are explicit multipolygons

# v0.9.5

- initial version based on pyQGIS
- added exclusion of circles
- more efficient merge/union-logical
- removed resulting group layer (to prevent crashing of QGIS) - extra research needed
- add logic for openbaar domein (od_strategy)
- intermediate layers added as an advanced parameter
- Native processes as child_algorithms
- Process NonThreaded to fix QGIS from crashing
- Added advanced parameter for processing input-multipolygons as single polygon
- rewriting to use Aligner (shapely-python)
- cleanup and added docs to Aligner
- Resulting output made available for further QGIS-modelling
- added enum - parameter to download actual GRB (adp-gbg-knw)
- added enum - parameter for od-strategy
- changes implemented for refactored brdr

# older change-logs (pre-v0.9.5)

- initial version based on pyQGIS
- added exclusion of circles
- more efficient merge/union-logical
- removed resulting group layer (to prevent crashing of QGIS) - extra research needed
- add logic for openbaar domein (od_strategy)
- intermediate layers added as an advanced parameter
- Native processes as child_algorithms
- Process NonThreaded to fix QGIS from crashing
- Added advanced parameter for processing input-multipolygons as single polygons
- rewriting to use Aligner (shapely-python)
- cleanup and added docs to Aligner
- resulting output made available for further QGIS-modelling
- added enum - parameter to download actual GRB (adp-gbg-knw)
- added enum - parameter for od-strategy
- refactoring of functions to brdr-functions
- possibility to use predictor-function in brdr

# v1.2.0

- FeatureAligner: the Settings dialog follows the UI level of the brdrQ Settings: in **Simple** it only shows the reference and the maximal relevant distance (with the line "Showing basic settings. Change in brdrQ Settings."); **Advanced** also shows the OpenDomain and FullReference strategies, the processor, the snap strategy, the threshold and `brdr_metadata`. Hidden settings keep their stored values, the dialog updates when the level changes while the panel is open, and no setting keys changed. Docs EN + NL [#372]
- Settings: new brdrQ Settings window (menu `Vector` > `brdrQ` > `Settings...`, no toolbar button) with a General tab: **UI level** (Simple for new installations, Advanced for profiles that already have brdrQ settings; stored as `brdrq/ui_level`, used by later simple/advanced changes) and **Show Flanders (GRB) tools**, which hides or shows the GRB Updater in the menu, the toolbar and the Processing Toolbox without restarting QGIS (the algorithm is only hidden from the Toolbox, models keep working). New module `brdrq_config.py` with a change signal. Docs: new Settings page (EN + NL) [#370]

- Tooltips and help for the brdr concepts: the FeatureAligner (layer, features, predictions, slider, settings, save/reset), every field of its settings dialog and every parameter of Autocorrectborders, GRB Updater and Copy geometries now have a short explanation with a link target in the documentation (`concepts`); the help panel of the three Processing tools now describes what the tool does, the outputs (RESULT, DIFF, CORRECTION) and when to use predictions. The texts come from one glossary (`brdrq_help.py`) and have a Dutch translation. Parameter names, option order and defaults are unchanged [#367]

- Internal: the reference sources get stable keys (`grb:GBG`, `adpf:slot0`, `wfs:<id>`, ...) in a registry (`brdrq_reference_registry`); the index of every existing reference option in models and settings stays the same, new sources (older fiscal parcel years, saved WFS references, new brdr types) are only appended, a removed source gives a clear message instead of another source, and the FeatureAligner remembers its reference by key (the old label setting is migrated). No change in the tools [#369]

- AutoUpdateBorders: `brdr_metadata` that was saved to a file by an earlier version is read more broadly: JSON text that was encoded twice (the old GeoPackage export of brdr) and Python-style text (`{'a': 1}`) are converted and used as the earlier alignment; values that cannot be used (text cut off by a Shapefile text field, JSON that is no brdr metadata, metadata of a brdr version before 0.15.4) are ignored with a warning in the log, and the log says when the metadata field has no `last_version_date`, so every feature is checked against the current GRB. The date is in `brdr_observations`, not in `brdr_metadata`: choose `brdr_observations` as the metadata field to only check the changes since that date (docs corrected, EN + NL)
- Fixed: AutoUpdateBorders: the CORRECTION layer was not created (warning "problem generating correction layer: 'brdr_metadata'") when the RESULT has no `brdr_metadata` column, e.g. when no feature was evaluated with `brdr_observations` as metadata field
- Reference options: the fiscal parcels (ADPF) list now offers all available years, taken from brdr (`get_available_fiscal_parcel_years`) in a background task and remembered for offline use; the five most recent years keep their place in the list, older years are appended at the end so the indexes of all other options (stored in models and settings) do not change [#363]
- Autocorrectborders/AutoUpdateBorders: warnings of brdr (for example Z/M values that are dropped while loading, or geometries that are repaired) are now shown in the log as one aggregated warning per kind, with the number of messages and examples; before, they were only visible with `LOG_INFO` on (and then only in the extra log). FeatureAligner has no Processing log, so it is unchanged [#364]
- Upgrade to brdr release version 0.20.0 (the `result_time` in `brdr_metadata` now carries the UTC offset; see the brdr release notes for the other changes) [#334]
- Fixed: AutoUpdateBorders: when the `brdr_metadata` field of the thematic layer is a text field, the RESULT layer no longer gets a double-encoded JSON text (`"{\"a\": 1}"`) for the features that are not updated, which AutoUpdateBorders could not read back as metadata [#334]
- Fixed: AutoUpdateBorders: the CORRECTION layer lost `brdr_metadata` (NULL for every feature) when the thematic layer has a JSON-typed `brdr_metadata` field (GeoJSON/GeoPackage JSON column); the same for `Save Geometry` of the FeatureAligner [#334]
- Docs: explain (EN + NL) that a mixed-geometry result is split into one layer per geometry type and that only the highest-dimension layer is the Processing `RESULT` output, and that `LOAD_OUTPUT_LAYERS` off still writes (and can overwrite) the GeoPackages in the work folder [#350] [#351]
- Autocorrectborders/AutoUpdateBorders: new optional output layer `NOT_CHANGED_<suffix>` (advanced parameter `GENERATE_NOT_CHANGED_LAYER`, off by default) with the thematic features that did not change (`brdrq_state = not_changed`; for the GRB Updater also the features not affected by GRB changes), with their original attributes and geometry; the log shows the number of unchanged and changed features [#228]
- Menu and Processing Toolbox: the brdrQ menu now has the submenus **Generic** (FeatureAligner, Autocorrectborders, Copy geometries to original layer) and **Flanders (GRB)** (GRB Updater); the Processing Toolbox groups are renamed to *brdrQ - Generic* and *brdrQ - Flanders (GRB)*. Algorithm ids and parameters are unchanged, so existing models keep working [#239]
- Autocorrectborders/AutoUpdateBorders: the RESULT layer now has the columns `brdrq_state` and `brdrq_original_wkt` (appended after the existing columns), also with `GENERATE_CORRECTION_LAYER` off. RESULT and CORRECTION use the same state rules; with `PREDICTION_STRATEGY=ALL` each row gets its own state. `to_update` in RESULT means the result is not applied in CORRECTION (documented, EN + NL) [#212] [#215]
- Fixed: AutoUpdateBorders: the chosen GRB reference layer is added to the result group, as in Autocorrectborders (the actual GRB is downloaded a second time for the extent of the thematic data); not added with `LOAD_OUTPUT_LAYERS` off [#322]
- Copy geometries to original layer: new Processing algorithm (`brdrqcopygeometries`, usable in models) that copies the geometries of a CORRECTION layer back to the original thematic layer; matching on the thematic ID, only the selected `brdrq_state` values (default `auto_updated` and `manual_updated`) are copied, unmatched and duplicate IDs are reported; the changes stay in the edit buffer of the original layer (undoable) [#192]
- FeatureAligner: a WFS layer of your QGIS project can be saved in the Settings as a named reference option (`WFS - <name>`); it is stored in your QGIS profile, appears in the reference list after the built-in options and can be removed again. The features are read through the QGIS WFS layer (QGIS proxy and authentication keep working), only around the selected feature; an unreachable service gives a clear message [#268]
- Docs: "Use with an AI agent" page (EN + NL) and a brdrQ skill (`.claude/skills/brdrq-usage`) for agents such as Claude Code; the agent uses `brdr` in its own environment, never the QGIS Python [#348]
- Fixed: Autocorrectborders: with `ADD_ATTRIBUTES` the original columns in the RESULT and DIFF layers keep the field order of the thematic layer (they were sorted alphabetically); the brdr_* columns follow them [#211]
- Docs: installation troubleshooting for 'packages do not match the hashes' (EN + NL) [#333]
- Fixed: Autocorrectborders/AutoUpdateBorders: when the result contains several geometry types (e.g. polygons and lines), `OUTPUT_RESULT` was empty and the CORRECTION layer was not created; now the polygon (highest-dimension) result layer is used, a warning explains the split, and features with another result geometry type are marked to update in the CORRECTION layer [#327]
- Fixed: Autocorrectborders/AutoUpdateBorders: with `LOAD_OUTPUT_LAYERS` off, existing project layers with the same name as an output layer (RESULT, DIFF, CORRECTION, ...) are no longer removed; with it on, they are still replaced [#331]
- Fixed: Autocorrectborders/AutoUpdateBorders: time, binary (blob) and NULL attribute values are converted to plain Python before they are passed to brdr, so the RESULT/DIFF export no longer fails or writes the text "NULL" or a Qt object; a NULL `brdr_metadata` value is treated as no metadata [#326]
- Fixed: FeatureAligner: `Save Geometry` writes `brdr_metadata` as JSON (it was a Python repr that AutoUpdateBorders could not read); without metadata, Save and Reset empty the field (NULL) instead of writing `{}` [#329]
- Fixed: AutoUpdateBorders: the log now shows how many features were affected by GRB changes (updated, to check, unchanged) and how many were not; when no feature changes it says "nothing to update" (this message was never shown before). The output layers are still created [#330]
- FeatureAligner: a local reference layer in another CRS than the thematic layer is reprojected on the fly to the thematic CRS (as the bulk tools do) instead of being refused; a reference layer without CRS is still refused [#328]
- Fixed: Docs: the dropdown menus of the top navigation bar of the documentation site open as a floating menu below the bar again, instead of showing a scrollbar inside the bar [#379]

# v1.1.0

- Upgrade to brdr release version 0.19.0
- Uses the current brdr export API (`AlignerResult.to_geojson`) instead of the deprecated `get_results_as_geojson`, which is removed in brdr 0.20
- Installation of brdr and its dependencies: progress dialog with cancel, time limits, clear restart message, no changes to the QGIS Python environment (user site on Windows, plugin `deps` folder on macOS/Linux) [#318 #321]
- brdrQ always uses its own brdr installation: package folders of other plugins (such as the qpip dependencies folder) are ignored when installing, an installation that depended on them is repaired at startup, and another brdr copy there is mentioned in the log
- Autocorrectborders/AutoUpdateBorders: new parameters `GENERATE_CORRECTION_LAYER` (optional review layer) and `LOAD_OUTPUT_LAYERS` (for Model Designer workflows)
- Thematic IDs are validated: empty or duplicate IDs stop the run with a clear message; reference features with an empty or duplicate ID are skipped with a warning
- A thematic layer without CRS or with a geographic CRS is refused with a clear message; a local reference layer in another CRS is reprojected (bulk tools)
- Predictions now include the maximum relevant distance; a negative relevant distance is refused
- Work folder: a relative path is placed in the project folder (or home folder); a warning is shown when a temporary folder is used; the log shows the output folder
- FeatureAligner: Save and Reset write geometry and brdrQ fields in one edit session; Reset can no longer empty a geometry
- FeatureAligner: a typed relevant distance snaps to the nearest calculated step
- Fixed: QGIS could crash (access violation) during Autocorrectborders, AutoUpdateBorders and FeatureAligner: brdr 0.18.0/0.18.1 shared geometries between its parallel threads (fixed in brdr 0.19.0)
- Autocorrectborders can optionally process features in batches, with progress updates and cancellation checks between batches; enable `PROCESS_IN_BATCHES` to use batches, or leave it off to process all features in one brdr call
- Fixed: the WKT output window failed to open on QGIS 4 (Qt6)
- QGIS 4: scoped Qt/QGIS enums throughout the plugin, so the pyqgis4-checker reports no warnings
- FeatureAligner: maximal relevant distance up to 100 m (was 25 m), with steps of 1 m above 50 m and a message from 25 m on that the calculation can take longer
- FeatureAligner: on-the-fly references (GRB, ADPF, cadastral parcels, BRK) are downloaded within the maximal relevant distance around the feature, so reference features further than 10 m away are no longer missing
- FeatureAligner: predictions are sorted on score (best first)
- FeatureAligner: align only a part of the selected feature by drawing a processing area on the map; outside this area the geometry stays unchanged
- Fixed: FeatureAligner `Save Geometry` failed on a layer with a `brdr_metadata` field (such as a `CORRECTION_` layer) when `Add brdr_metadata?` was off; the field is now emptied instead
- The available ADPF years are looked up in the background, without blocking QGIS
- Fixed: plugin failed to load on Python 3.11; error when a feature had no result in the correction layer; saved settings with an out-of-range option
- Cleanup: removed unused Bulk Aligner and help dialogs, debug output, and the application-wide event filter; toolbar and translator are removed on unload
- Docs: new Getting started, Concepts and Output attributes pages, every tool parameter explained with its choices and their effect, rewritten home and FeatureAligner pages, installation troubleshooting (EN + NL)

# v1.0.0

- Upgrade to brdr release version 0.17.3
- Fix for Adpf-versions [#310]
- Release to v1 (based on v0.21.0-stability period) 

# v0.21.0

- Upgrade to brdr release version 0.16.0
- FeatureAligner cleanup UI [#301 #303]
- FeatureALigner: fixed bugs with double triggers [#300 #302]
- FeatureAligner: improved loading features [#296]
- Added dutch (nl) version to docs

# v0.20.1

- Bugfix for closing brdrQ-plugin

# v0.20.0

- QGIS3/QGIS4 compatibility: Improved Qt5/Qt6 compatibility across plugin UI and tests (enum/API compatibility wrappers)
- FeatureAligner: switched feature list UI handling to table-based flow in tests and removed duplicate alignment triggers on feature selection
- FeatureAligner: improved save/reset behavior to avoid immediate re-alignment after save, so reset remains possible
- FeatureAligner: prediction table now hides empty-geometry predictions
- FeatureAligner: evaluation values are displayed without enum prefix
- FeatureAligner: `brdrq_state` row coloring now applies to the full record (entire row)
- Processing logging hardening: extra brdr logging is no longer pushed to the Processing feedback widget to avoid UI flooding/stack overflow
- Added file-based logging for advanced logs: when `LOG_INFO=True`, logs are written to `brdr_show_log_info.log` in `WORK_FOLDER`
- Renamed and updated processing parameter `SHOW_LOG_INFO` to `LOG_INFO`

# v0.19.0

- Upgrade to brdr release version 0.15.6 (performance improvement)
- Added Loader for Cadastral Parcels (be) [#274]
- update UI settings window for snapStrategy [#288]
- Added SnapStrategy PREFER_ENDS_AND_ANGLES when aligning lines and points [#275]

# v0.18.2

- FeatureAligner: bugfix when using local reference layer [#282]
- FeatureAligner: bugfix when using WFS/OGC Feature API as local reference layer [#283]

# v0.18.1

- Updated UI of FeatureAligner: cleaned + icons

# v0.18.0

- Updated icons for brdrQ [#248]
- Correction layer adapted to support LineStrings [#223]
- Added Loaders for BRK (nl) [#249]
- Added filter to exclude empty geometries from the diff-layers [#256]
- brdrQ-arameters saved in qgis-project [#242]
- Possibility to autosave brdr_metadata in original layer by adding brdr_metadata-field [#241]
- Several bugfixes for empty layers, CRS-incompatibility,... [#266]

# v0.17.5

- Upgrade to brdr release version 0.15.5
- Improvement of NetworkGeometryProcessor for better stable results

# v0.17.4

- Upgrade to brdr release version 0.15.4
- Added correction layer to GRB-Updater
- FeatureAligner: Fixed list-slider
- GRB-updater: fixed brdr_metadata
- Improved brdr-installation
- Results written to geopackage (writable) instead of GeoJson
- FeatureAligner: Removed thematic web-layers from layer-combobox

# v0.17.0-3

- Upgrade to brdr release version 0.15.3 (stable API)
- brdr_formula changed to linked (meta)data brdr_metadata: actuations & observations
- Added OSMLoader to brdrQ
- added qgis minimum version (3.36) for brdrQ
- Added extra parameters to AutoCorrectBorders when using Predictions
- Added choice/enum of Processors
- Updated links to Documentation/API
- Saved settings in profile for brdrQ parameters

# v0.16.0

- Added logic for automatic non-Windows install of 'brdr' [#206]
- Added brdrQState-filter functionality to Feature Aligner [#198]
- Make plugin compatible with other CRS than 31370 en 3812 [#201]
- Unique name to resulting layers (bulk), so they stay available in the TOC [#216]
- Bugfix: Using slider without Aligner [#209]
- Bugfix: features categorised as 'unchanged' still have a small change [#214]
- Bugfix: autocorrectborders/autocorrectborders - 'only selected features does not work' [#210]

# v0.15.1

- CRS support for featureAligner

# v0.15.0

- info - version: added extra information [#180]
- Added units to the plot of the FeatureAligner [#196]
- brdrq_state: Added extra category 'not_changed' [#195]
- Toolbar-buttons customizable by user [#194]
- UI main language to English
- Bugfix: brdrq_state not added to attributes in qgis 3.34 [#191]
- FeatureAligner - Help-button - link to documentation

# v0.14.1

- Updated info - version
- Bugfix for FeatureAligner to update brdrq_state
- Reactivated processing tool Autoupdateborders

# v0.14.0

- Upgrade to brdr version 0.14.0
- Module loader improved
- Added stability parameter (brdr_stability) to retrieve stable results [#168]
- Added correction layer as output to AutoCorrectBorders (workflow) [#151][#156]
- Bugfix for AdpF loader [#181]

# v0.13.0

- Upgrade to brdr version 0.13.0
- Improvement: brdrQ-resulting-layer: adding diff-information (area) to the resultlayer [#95]
- Improvement:  FeatureAligner - deactivate grouplayer after saving geometry [#176]
- Improvement: FeatureAligner - zoom to predictions [#175]
- Bugfix: aligning gives result that is not fully correct [#174]
- Bugfix: FeatureAligner-tool with a layer in edit-modus results in crash [#172]
- Bugfix: Issue with dataset when using RDs >5meter [#170]

# v0.12.2

- Bugfix for feature-to-feature aligner

# v0.12.0

- Upgrade to brdr version 0.12.0
- Adaption ENUM OD_STRATEGY
- update diffMetrics-functions
- Use op point and line processing by network-algorithm (faster)

# v0.11.1

- Added auto-reload mechanism of brdr when upgrading plugin

# v0.11.0

- Upgrade to brdr version 0.11.0
- Added parameter ODStrategy and threshold to the GRB-Updater [#152]
- bugfix: when using a selection (subset) of a layer the brdrQ-processing tools crashed [#158]
- bugfix: featurealigner - settings: local reference layer not saved [#155]
- Added support for lines and points as thematic and reference geometry (experimental - slow)
- Adding extra snapping parameters to the featurealigner - settings dialog for line-point alignment (experimental) [#105]

# v0.10.2

- documentation fix
- fix for ID when using local reference layer

# v0.10.1

- version fix

# v0.10.0

- Upgrade to brdr version 0.10.0
- UI adapted
- Added parameter to autoupdateboders: Prediction-strategy
- Updated docs
- Added test structure

# v0.9.14

- Upgrade to brdr version 0.9.0
- Removed unused parameters for partial snapping
- Fixed bug when brdr_formula cannot be resolved

# v0.9.13

- Upgrade to brdr version 0.8.1
- issue when closing plugin (bug) [#120]
- function _thematic_preparation() to brdrQ_utils (refactoring) [#114]
- unblock processing screen when open (enhancement) [#118]
- GRB Updater: added choice of GRB-type and working without brdr_formula (enhancement) [#117]
- GRB Updater, fixed a non-existing function (bug) [#115]


# v0.9.12

- selection handling enhancement in plugin [#86]
- selectTool for selecting feature(s) on map in the plugin [#111]
- Added buttons in toolbar for version and autoupdateborders to the toolbar/menu [#107]
- clearing list of features and predictions when choosing a new layer in combobox [#108]
- warning on spinbox-change fixed (bug)  [#109]

# v0.9.11

- Optimize and block the calculation of big features when using the feature-by-feature tool, to prevent crashing [#99]
- Show waiting-icon and progressbar when waiting/calculating when using the feature-by-feature tool [#89]
- Add settings-parameter to add brdr_formula to the results of the feature-by-feature tool [#88]
- Add a control-check that a manually chosen working-foldr is writeble, (and use temp-folder if so) [#84]
- Saving the settings of the feature-by-feature tool when closing and opening tool [#94]
- Adding extra snapping parameters to the settings (disabled because of slowness on bigger features) [#105]
- Adding a evaluation-status and prediction-score to the predicted features in the feature-by-feature tool [#90]

# v0.9.10

- Upgrade to brdr version 0.6.0
- fix for handling IDs[#97]
- fix on visualisation[#85]

# v0.9.9

- Upgrade to brdr version 0.5.0
- Conversion from scripts to plugin (new installation method)
- Added experimental tool to align individual features based on predictions
- Bugfixes on ID-handling in Autocorrectborders

# v0.9.8

- Upgrade to brdr version 0.4.0
- Cleanup of variables in the scripts  [#21]
- Refinement of the progressbar, ending when process is fully complete [#54]
- Added/revised error-messages for CRS & when choosing unsupported combinations of checkboxes [#55]
- Added possibility of adding the original attributes to the result (ADD_ATTRIBUTES - default True)
- Refactored saving of result-layer: memory-geojson-layer changed by saved geojson layer (WORKFOLDER introduced as
  optional input variable for saving the resulting geojsons)

# v0.9.7

- Upgrade to brdr version 0.3.0
- Move function "update_to_actual_version" to brdr-code (generic)  [#26]
- Adding 'fixed geometries' before executing tool on thematic and referencelayer [#41]
- logging error in the QGIS-python console (print) bug fixed_with new_brdr_version [#28]
- Make predicted results for multiple relevant distences unique [#42]
- Add logic that all geojson- (multi-)polygons are explicit multipolygons

# v0.9.5

- initial version based on pyQGIS
- added exclusion of circles
- more efficient merge/union-logical
- removed resulting group layer (to prevent crashing of QGIS) - extra research needed
- add logic for openbaar domein (od_strategy)
- intermediate layers added as an advanced parameter
- Native processes as child_algorithms
- Process NonThreaded to fix QGIS from crashing
- Added advanced parameter for processing input-multipolygons as single polygon
- rewriting to use Aligner (shapely-python)
- cleanup and added docs to Aligner
- Resulting output made available for further QGIS-modelling
- added enum - parameter to download actual GRB (adp-gbg-knw)
- added enum - parameter for od-strategy
- changes implemented for refactored brdr

# older change-logs (pre-v0.9.5)

- initial version based on pyQGIS
- added exclusion of circles
- more efficient merge/union-logical
- removed resulting group layer (to prevent crashing of QGIS) - extra research needed
- add logic for openbaar domein (od_strategy)
- intermediate layers added as an advanced parameter
- Native processes as child_algorithms
- Process NonThreaded to fix QGIS from crashing
- Added advanced parameter for processing input-multipolygons as single polygons
- rewriting to use Aligner (shapely-python)
- cleanup and added docs to Aligner
- resulting output made available for further QGIS-modelling
- added enum - parameter to download actual GRB (adp-gbg-knw)
- added enum - parameter for od-strategy
- refactoring of functions to brdr-functions
- possibility to use predictor-function in brdr

