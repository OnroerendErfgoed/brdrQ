---
title: "GRB Updater (Flanders)"
lang: en
---

# GRB Updater (AutoUpdateBorders): bring GRB-aligned data up to date

*Flanders only.* The GRB (the large-scale reference map of Flanders) changes all the time. Data that was aligned to the GRB some years ago no longer fits the current GRB. The GRB Updater aligns that data again to the **current** GRB.

New to brdrQ? Read [Concepts](concepts.qmd) first.

<img src="./figures/autoupdateborders.png" width="50%" />

## Description

`AutoUpdateBorders` is a QGIS-processing Script to auto-update geometries that are aligned to an old GRB-referencelayer (Flanders)
to a newer GRB-referencelayer. It makes predictions to find the resulting aligned geometry. If multiple predictions are
found the user can choose to return ALL predictions, the BEST prediction, or the ORIGINAL geometry (for further
analysis).

Because **AutoUpdateBorders** is exposed as a QGIS Processing algorithm, it is also available for use in the QGIS
Model Designer.

## Quick Start

1. Use a thematic layer that was already aligned to an older GRB reference situation.
2. Choose the correct GRB reference type for the update.
3. Use `PREDICTION_STRATEGY=BEST` for a production-oriented update, or `ALL` when you first want to inspect all candidates.
4. Decide whether your workflow uses the direct `brdrQ_RESULT_`/`brdrQ_DIFF_` output, or the optional `CORRECTION_` review layer.
5. In Model Designer, set `LOAD_OUTPUT_LAYERS=False` when this algorithm is only an intermediate step.

## How it works

1. brdrQ reads the GRB version date (`last_version_date`) of every feature from the [brdr_metadata field](#brdr_metadata-field). The date is in `brdr_observations`, not in `brdr_metadata`.
2. It asks the GRB service which GRB features of the chosen type changed **since the oldest of those dates**, and keeps only the features within the relevant distance of such a change. Without usable dates, every feature is processed.
3. For those features, it calculates the result at the relevant distance. A feature whose result is identical to its current geometry gets `brdr_evaluation = no_change`.
4. For the other features, it calculates and evaluates predictions for every distance from 0 to the relevant distance (steps of 10 cm), and compares them with the earlier alignment stored in `brdr_metadata`. A result that covers the same GRB features as before (`equality_...`) is the most trustworthy.

## Parameter Guide

The tool window shows the **basic parameters** first; all other parameters are in the collapsed **Advanced Parameters** part (click it to expand). Several parameters work as in Autocorrectborders; the explanation below focuses on what they mean for an update.

| Level | Parameters |
|---|---|
| **Basic** (always visible) | Thematic layer, Thematic ID (unique), Reference (GRB), Relevant distance (m), Metadata field |
| **Advanced** | Prediction strategy, Full reference strategy, Processor, Open domain strategy, Snap strategy, Threshold overlap (%), Review percentage (%), Generate CORRECTION layer, Generate NOT_CHANGED layer, Load created layers in QGIS project, Work folder |
| **Expert** (last; debug) | Write extra brdr log |

The [UI level](settings.md) does not hide parameters in this tool: every parameter stays available in the dialog, in models and in `processing.run`, so a saved model never loses a value. A parameter that you do not pass keeps the value you used last (or the default), and the log of every run lists the values that were used for the advanced and expert parameters (`Advanced parameters used: ...`).

### Thematic layer
The layer with features that were aligned to the GRB before. Polygons, lines or points, in a projected CRS in meters (Belgian Lambert 72 or 2008). Tick `Selected features only` to update only the selected features. Your input layer is never changed.

### Thematic ID (unique)
A field with a unique, filled-in value for every feature. The tool stops and lists empty or duplicate values. Use the same ID as in your production data, so you can bring the update back to it.

### Reference (GRB)
The GRB layer your data follows. The list is read from the GRB service.

| Choice | When to use |
| :--- | :--- |
| `ADP` (administrative parcels) | Data drawn on parcels: parcel-based zones, permits, ownership, … The most used choice. |
| `GBG` (buildings) | Data drawn on buildings. |
| `KNW` (engineering structures) | Data drawn on bridges, tunnels, walls, … |
| `WBN` (road surface), `WGO` (road division), other types | Data drawn on these GRB layers. |

**Impact:** choose the type your data was aligned to. A wrong type finds other changes and pulls your borders to other objects.

### Relevant distance (m)
Default 3 m. Two roles:

* **Which features are checked**: only features within this distance of a GRB change are processed.
* **How far borders may move**: the maximum distance of the predictions (all distances from 0 up to this value are calculated, in steps of 10 cm).

| Choice | Effect |
| :--- | :--- |
| small (1–2 m) | Only small GRB corrections are followed; fewer features are checked; faster. |
| medium (2–5 m) | Typical GRB updates (re-measured parcel borders) are followed. Good start. |
| large (> 5 m) | Large GRB changes are followed too (new parcel splits, re-drawn buildings), but more alternatives and more to review. |

### Prediction strategy
What to write when a feature has more than one prediction.

| Choice | What happens | When to use |
| :--- | :--- | :--- |
| `BEST` (default) | One result per feature: the prediction with the highest score. | Production. |
| `ALL` | Every prediction becomes a row (several rows per `brdr_id`). No `CORRECTION_` layer. | Analysis of difficult cases. |
| `ORIGINAL` | When there is more than one prediction, the current geometry is kept (`to_check_original`). | When you only want certain updates applied automatically. |

### Full reference strategy
How much weight a prediction gets that consists entirely of whole GRB polygons (for example exactly three complete parcels).

| Choice | What happens | When to use |
| :--- | :--- | :--- |
| `ONLY_FULL_REFERENCE` | Only full-reference predictions are kept; otherwise the current geometry is kept. | Data that must consist of whole parcels. |
| `PREFER_FULL_REFERENCE` | Full-reference predictions get +50 on their score and usually win. | Data that usually follows whole parcels. |
| `NO_FULL_REFERENCE` (default) | No preference; stability and the comparison with the earlier alignment count. | Data that cuts through parcels. |

### Processor, Open domain strategy, Snap strategy, Threshold overlap (%)

::: {.callout-warning}
In this version these four settings are shown, but **not used** by the GRB Updater: the update always uses the brdr defaults (`AlignerGeometryProcessor`, `SNAP_ALL_SIDE`, `PREFER_VERTICES`, 50 %). If your data was aligned with other settings, the update can also change features where the GRB did not change.
:::

### Metadata field {#brdr_metadata-field}
- **What it is**: the field with the earlier alignment that brdrQ wrote when the data was aligned before: by an earlier run of AutoUpdateBorders (which always writes `brdr_metadata` and `brdr_observations`), or by Autocorrectborders with `Add METADATA to output` switched on. Both fields say which GRB features the feature covered. Only `brdr_observations` also has the **date** of the GRB version the feature was aligned to (`last_version_date`); `brdr_metadata` has no date.
- **Why it matters**: with a date, the GRB Updater only re-aligns the features near GRB changes made **since** that date. All other features are kept as they are, which is faster and avoids needless changes. The stored GRB features are also used to recognise an update that covers the same parcels as before (`equality_by_id`), which can be accepted with confidence.

| Choice | What happens |
| :--- | :--- |
| `brdr_observations` | Only features near GRB changes since their date are processed; results are compared with the earlier alignment. |
| `brdr_metadata` (default) | Results are compared with the earlier alignment, but there is no date: **every** feature is checked against the current GRB. The log says so, and points to `brdr_observations` when your layer has that field. |
| empty, a missing field, or features without a usable date | **Every** feature is re-aligned to the current GRB, without comparison. That still works, but takes longer and may also change features where the GRB did not change. |

**Metadata from earlier files.** brdrQ also reads `brdr_metadata` that was saved to a file: JSON text that was encoded twice (older GeoPackage exports) and Python-style text (`{'a': 1}`) are converted. A value that cannot be used is ignored, with a warning in the log: text that is no JSON (for example cut off at 254 characters by a Shapefile text field; a Shapefile also shortens the field name to `brdr_metad`), JSON that is no brdr metadata, or metadata of a brdr version before 0.15.4. The feature is then aligned without an earlier alignment.

### Work folder
Folder for the output files and log of each run: `<work folder>/brdrqautoupdateborders/<date-time>/`. Default `brdrQ`. A relative path is placed in the folder of your QGIS project (or your home folder when the project is not saved). When the folder cannot be written to, a temporary folder is used, with a warning. See [Output location](concepts.qmd#output-location).

### Review percentage (%)
Default 10. In the `CORRECTION_` layer, an update that changes a feature more than this percentage (`brdr_sym_diff_area_index_perc`) gets `to_review` instead of `auto_updated`. Lower = more to review, higher = more accepted automatically. It does not change the geometry.

### Generate CORRECTION layer (review workflow)
Default on. Creates the `CORRECTION_` layer: a copy of your layer with the update applied and the fields `brdrq_state`, `brdrq_original_wkt`, `brdr_evaluation`, `brdr_metadata` and the change percentage. Switch it off when you only use `brdrQ_RESULT_` and `brdrQ_DIFF_`. Not created with `Prediction Strategy = ALL`.

### Load created layers in QGIS project
Default on. Switch it off in Model Designer when the outputs go to a next step and should not appear in the layer panel.

### Review in FeatureAligner
With **Load created layers in QGIS project** on, the message bar offers a **Review in FeatureAligner** button after the run, with the GRB layer of the run as reference. It works as described for [Autocorrectborders](autocorrectborders.md#review-in-featurealigner).

### Write extra brdr log
Default off. Writes the detailed brdr log to a file in the work folder, to find out why a feature was (not) updated. With this setting off, warnings of brdr (for example Z/M values that were dropped) are still shown in the log tab, summarised as one warning per kind.

## Recommended Presets
- **Stable Production Update**: `PREDICTION_STRATEGY=BEST`, `FULL_REFERENCE_STRATEGY=PREFER_FULL_REFERENCE`, `Relevant Distance=3-5`.
- **Strict Legal/Boundary QA**: `FULL_REFERENCE_STRATEGY=ONLY_FULL_REFERENCE`, lower `REVIEW_PERCENTAGE`, conservative distance.
- **Ambiguity Analysis**: `PREDICTION_STRATEGY=ALL`, higher distance, `LOG_INFO=True`.
- **Safe Fallback**: `PREDICTION_STRATEGY=ORIGINAL` when preserving source geometry is preferred over uncertain shifts.
- **Direct Output Only**: `GENERATE_CORRECTION_LAYER=False` when downstream processing consumes only `brdrQ_RESULT_` and `brdrQ_DIFF_`.
- **Model Designer intermediate step**: `LOAD_OUTPUT_LAYERS=False` so downstream model steps can use the outputs without filling the QGIS layer tree with intermediate layers.


### Output Parameters

With `LOAD_OUTPUT_LAYERS=True`, the script generates a group in the QGIS layer tree. Layer names get a suffix with this pattern: `_<reference>_<timestamp>`.

With `LOAD_OUTPUT_LAYERS=False`, the same outputs are created and returned to QGIS Processing, but they are not automatically loaded into the project. This is useful when AutoUpdateBorders is an intermediate step in Model Designer.

With `LOAD_OUTPUT_LAYERS=False` the output files are still written to (and can overwrite files in) the work folder, see [Files stay on disk](concepts.qmd#output-files-on-disk). When the result contains several geometry types, it is split into one layer per type; the `RESULT` output is the layer with the highest dimension, see [Mixed geometry types in the result](concepts.qmd#mixed-geometry-result).

The main output layers are:

* `<GRB type>_...` (for example `ADP_...`): the actual GRB reference layer for the area of your data (downloaded a second time for display). Only added with `LOAD_OUTPUT_LAYERS=True`.
* `brdrQ_RESULT_...`: resulting geometries after update.
* `brdrQ_DIFF_...`: differences (+ and -) between original and resulting geometry.
* `brdrQ_DIFF_PLUS_...`: differences (+) between original and resulting geometry.
* `brdrQ_DIFF_MIN_...`: differences (-) between original and resulting geometry.
* optional `CORRECTION_...`: workflow layer copied from the thematic layer, with updated geometries and `brdrq_state` for review.
* optional `NOT_CHANGED_...`: the features that did not change, see below.

AutoUpdateBorders **always** adds the fields `brdr_metadata` and `brdr_observations` to its results (there is no option to switch them off). `brdr_observations` records the GRB version date each feature was aligned to, so the next run can use it as [brdr_metadata field](#brdr_metadata-field) and only update the features where the GRB has changed since. Keep these fields when you copy the results into your own data. See [Metadata](concepts.qmd#metadata-brdr_metadata).

The `brdrQ_RESULT_` and `brdrQ_DIFF_` layers are the primary tool output. You can use them directly without using the `CORRECTION_` layer.

The `CORRECTION_` layer is only generated when `GENERATE_CORRECTION_LAYER=True` and the output represents one selected result per feature. Use `PREDICTION_STRATEGY=ALL` for ambiguity analysis. In that mode no `CORRECTION_` layer is generated because the output contains all candidate predictions rather than one reviewable update proposal per feature.

### NOT_CHANGED layer (optional)

With `GENERATE_NOT_CHANGED_LAYER=True` (advanced parameter, off by default) the tool adds a layer `NOT_CHANGED_...` with the features of your thematic layer that did not change according to the actual GRB. These are the features with `brdrq_state = not_changed`, plus the features that are not affected by GRB changes (`brdr_evaluation = not_evaluated`). The features keep their **original** attributes and geometry, so you can use the layer to see which parts of your data are still up to date. If nothing changed in the GRB, all input features are in this layer. The log shows how many features are unchanged and how many changed. With `LOAD_OUTPUT_LAYERS=False` the layer is returned as output `OUTPUT_NOT_CHANGED` but not loaded in the project. With the option off, the outputs are the same as before.

## Workflow Choices

For direct processing, use `brdrQ_RESULT_...` as the updated geometry layer and the `brdrQ_DIFF_...` layers for QA, reporting, or filtering. Disable `GENERATE_CORRECTION_LAYER` when the extra review layer would not be used. In Model Designer, also set `LOAD_OUTPUT_LAYERS=False` when the next model step consumes the output and the layers should not appear in the project.

For review in QGIS, enable the `CORRECTION_` layer and use `brdrq_state` to decide what needs human attention. The values have the same workflow meaning as in Autocorrectborders: `auto_updated` was applied automatically, `to_review` needs review, `to_update` still needs manual handling, and `manual_updated` is set by FeatureAligner after saving a selected prediction.

## Example of Usage

Here is an example of how to use the script in Python:

```python

import processing

# The list parameters take the position (index) of the option; print the
# lists with processing.algorithmHelp("brdrqprovider:brdrqautoupdateborders").
# The GRB types are read from the GRB service, so check ENUM_REFERENCE there.
output = processing.run(
    "brdrqprovider:brdrqautoupdateborders",
    {
        "INPUT_THEMATIC": "themelayer",
        "COMBOBOX_ID_THEME": "theme_identifier",
        "ENUM_REFERENCE": 0,                  # GRB type, e.g. ADP (administrative parcels)
        "METADATA_FIELD": "brdr_metadata",    # empty: all features are re-aligned
        "RELEVANT_DISTANCE": 5,               # meters
        "WORK_FOLDER": "D:/gis/brdrq_output", # use a full path in scripts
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






## Output fields

The fields in the output layers are explained on a separate page: [Output attributes](output-attributes.qmd). For the GRB Updater, the fields in [Comparison with the earlier alignment](output-attributes.qmd#comparison-with-metadata) are especially useful: they tell you whether a feature still covers the same GRB features as before.
