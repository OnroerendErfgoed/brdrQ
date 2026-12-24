---
title: "Autocorrectborders (bulk)"
lang: en
---

# Autocorrectborders: align a whole layer

New to brdrQ? Follow [Getting started](getting-started.qmd) for a first run, and read [Concepts](concepts.qmd) for the meaning of relevant distance, reference sources, predictions and `brdrq_state`.


## Video

{{< video src="./figures/brdrQ_autocorrectborders_bulk.mp4" muted width="600" height="400" title="BrdrQ Autocorrectborders Demo" >}}


## Description

<img src="./figures/autocorrectborders.png" width="50%" />

The processing algorithm, named **Autocorrectborders**, is developed to automatically adjust thematic boundaries to
reference boundaries. It searches for relevant overlap between thematic boundaries and reference boundaries, and creates
a resulting boundary based on the relevant overlapping areas.

Because **Autocorrectborders** is exposed as a QGIS Processing algorithm, it is also available for use in the QGIS
Model Designer.

## Quick Start

1. Choose the thematic layer and a unique thematic ID.
2. Choose a reference source: `LOCREF` for a local reference layer, or an on-the-fly reference source.
3. Start conservatively with a limited `RELEVANT_DISTANCE`, for example `2-5` meters.
4. Decide how you want to use the output: use `RESULT_` and `DIFF_` directly, or enable the optional `CORRECTION_` review layer.
5. In Model Designer, set `LOAD_OUTPUT_LAYERS=False` when the algorithm is an intermediate step and you do not want the created layers loaded into the QGIS layer tree.
6. When you use the `CORRECTION_` workflow, open uncertain features in FeatureAligner and save a selected prediction where needed.

## Parameter Guide

The tool window shows the **basic parameters** first; all other parameters are in the collapsed **Advanced Parameters** part (click it to expand). The defaults of the advanced parameters are a good start. Every parameter lists its **choices** and what each choice **means for your result**.

| Level | Parameters |
|---|---|
| **Basic** (always visible) | Thematic layer, Thematic ID (unique), Reference, Local reference layer, Local reference ID (unique), Relevant distance (m), Use predictions |
| **Advanced** | Prediction strategy, Full reference strategy, Processor, Open domain strategy, Snap strategy, Threshold overlap (%), Review percentage (%), Generate CORRECTION layer, Generate NOT_CHANGED layer, Add metadata to output, Add attributes to output, Load created layers in QGIS project, Work folder |
| **Expert** (last; debug and performance) | Process features in batches, Show intermediate results, Write extra brdr log |

The [UI level](settings.md) does not hide parameters in this tool: every parameter stays available in the dialog, in models and in `processing.run`, so a saved model never loses a value. A parameter that you do not pass keeps the value you used last (or the default), and the log of every run lists the values that were used for the advanced and expert parameters (`Advanced parameters used: ...`).

### Thematic layer
The layer with the features you want to align (polygons, lines or points).

* **Selected features only**: when features are selected, tick `Selected features only` to align only those. Use it to test settings on a few features before you run the whole layer.
* **CRS**: the layer must be in a projected CRS in meters (for example Belgian Lambert 72 or 2008). A layer without CRS or in degrees is refused: reproject it first. The result is calculated and written in the CRS of this layer.
* **Your input layer is never changed.** All results go to new layers.

### Thematic ID (unique)
A field with a unique, filled-in value for every feature, for example a parcel number or `fid`.

* Every output row is linked to its input feature through this value (field `brdr_id`).
* When the field has empty or duplicate values, the tool stops and lists them. Choose another field, or make one with the field calculator (for example with the expression `$id`).

### Reference
What your borders are aligned to. See [Reference sources](concepts.qmd#reference-sources).

| Choice | What happens | When to use |
| :--- | :--- | :--- |
| `LOCREF` (default) | A layer in your project is used as reference. Fill in `Local reference layer` and `Local reference ID`. | Your own reference, any country, very large areas, or when you work offline. |
| `BE - GRB - ...` (e.g. ADP administrative parcels, GBG buildings, KNW engineering structures, WBN road surface) | The current GRB of that type is downloaded around your features. | Flanders: align to the large-scale reference map. |
| `BE - ADPF` (per year) | The fiscal administrative parcels (situation of 1 January of that year) are downloaded. | Flanders: align to the parcel situation of a specific year. |
| `BE - Cadastral Parcels`, other `BE - ...` | Belgian cadastral parcels for all of Belgium. | Outside Flanders, or when you need the cadastral situation. |
| `NL - ...` (BRK) | Dutch cadastral parcels. | The Netherlands. |
| `OSM - ...` | OpenStreetMap features of the chosen type. | When no official reference exists; mind the variable quality of OSM. |

* Downloads are limited to 550 km² of thematic area. For larger areas, download the reference yourself and use `LOCREF`.
* The list of on-the-fly sources is partly read from online services, so it can change over time.

### Local reference layer and local reference ID (unique)
Only used with `LOCREF`; ignored otherwise.

* **Local reference layer**: any polygon, line or point layer. A layer in another CRS is reprojected to the CRS of the thematic layer.
* **Local reference ID**: a unique field of the reference layer (for example `CAPAKEY`). The ID is used in `brdr_observations` and `brdr_metadata` to record which reference features a result covers. Reference features with an empty or duplicate ID are skipped, with a warning.

### Relevant distance (m)
The largest distance over which a border may move. Default 3 m. See [Relevant distance](concepts.qmd#relevant-distance).

| Choice | What happens | When to use |
| :--- | :--- | :--- |
| 0 | Nothing moves; brdrQ only describes the original geometry. | Only to analyse (e.g. with metadata). |
| small (0.5–2 m) | Only small deviations are corrected; the shape stays as drawn. | Data that was drawn on the same (or an older version of the) reference. |
| medium (2–5 m) | Typical deviations of digitised data are corrected. | Most datasets. |
| large (5–20 m and more) | Large deviations are corrected, but whole reference polygons can be added or dropped. | Roughly drawn data (e.g. zoning plans drawn on a small-scale map). Check the results carefully. |

**Impact:**

* Too small: borders that are further from the reference than this distance stay where they are; the result is a mix of aligned and non-aligned borders.
* Too large: small, intentional details (an indentation, a narrow strip) disappear because they fall within the distance. The calculation also takes longer.
* With `PREDICTIONS`, this is the **maximum**: every distance from 0 up to and including this value is calculated in steps of 10 cm, and the best stable result is chosen. The chosen distance is written to `brdr_relevant_distance`.

### Use predictions
Whether brdrQ calculates one result, or searches for the best result over a range of distances. See [Predictions and evaluation](concepts.qmd#predictions-and-evaluation).

| Choice | What happens | When to use |
| :--- | :--- | :--- |
| `NO_PREDICTIONS` (default) | One calculation, at exactly the relevant distance. `brdr_evaluation` is `not_evaluated`. | A quick first look, very large layers, or when you know the right distance. |
| `PREDICTIONS` | Every distance from 0 to the relevant distance is calculated (steps of 10 cm). The stable results are the predictions; they are evaluated and scored, and one or more are written to the output. | Best quality. Recommended for production, and when the deviation differs from feature to feature. |

**Impact:** `PREDICTIONS` takes much longer (for a relevant distance of 3 m, 31 calculations per feature instead of 1), but every feature gets its own best distance, plus the fields `brdr_prediction_score`, `brdr_prediction_count` and `brdr_evaluation` to judge the result.

### Prediction strategy
Only used with `PREDICTIONS`. What to write when a feature has more than one prediction.

| Choice | What happens | When to use |
| :--- | :--- | :--- |
| `BEST` (default) | One result per feature: the prediction with the highest `brdr_prediction_score`. When there were alternatives, `brdr_evaluation` starts with `to_check_`. | Production: one result per feature, with a `CORRECTION_` layer. |
| `ALL` | Every prediction becomes a row: a feature can have several rows with the same `brdr_id`, each with its own `brdr_relevant_distance`. No `CORRECTION_` layer is made. | Analysis: compare the alternatives, or choose yourself with a filter. |
| `ORIGINAL` | When there is more than one prediction, the **original** geometry is kept (`brdr_evaluation = to_check_original`); a feature with exactly one prediction gets that prediction. | When a wrong automatic choice is worse than no change: you decide yourself (e.g. in FeatureAligner) for the doubtful features. |

### Full reference strategy
Only used with `PREDICTIONS`. How much weight a "full reference" prediction gets: a prediction that consists entirely of whole reference polygons (for example exactly three complete parcels).

| Choice | What happens | When to use |
| :--- | :--- | :--- |
| `ONLY_FULL_REFERENCE` | Only full-reference predictions are kept. A feature without one gets no prediction (`to_check_no_prediction`, original kept). | Data that must consist of whole reference polygons, e.g. a set of complete parcels. |
| `PREFER_FULL_REFERENCE` | Full-reference predictions get +50 on their score, so they win when they exist; other predictions remain possible. | Data that *usually* follows whole reference polygons. |
| `NO_FULL_REFERENCE` (default) | No preference; only stability counts. | Data that cuts through reference polygons, e.g. zones, buffers, natural areas. |

### Processor {#processor}
The calculation method. See [Processor](concepts.qmd#processor).

| Choice | What happens | When to use |
| :--- | :--- | :--- |
| `AlignerGeometryProcessor` (default) | Picks the right method per geometry type: polygons follow the reference polygons (with the open-domain strategy); lines and points snap to the reference. | Start with this one; it suits almost every case. |
| `NetworkGeometryProcessor` | Treats the reference as a network of lines and lets your borders follow the shortest path along it. | Line data (or polygon borders) that should follow a line network, e.g. road axes or watercourses. |
| `SnapGeometryProcessor` | Moves vertices to the nearest reference vertex or border within the relevant distance, without looking at reference polygons. | Simple snapping, when the shape must stay as drawn and only the vertices should land on the reference. |

### Open domain strategy {#open-domain-strategy}
What happens with the parts of a feature that are not covered by any reference polygon (the open domain, for example a street or a river between parcels). See [Open domain](concepts.qmd#open-domain).

| Choice | What happens | When to use |
| :--- | :--- | :--- |
| `EXCLUDE` | Open-domain parts are removed from the result. | Data that only covers reference polygons, e.g. parcels, when streets must not be included. |
| `AS_IS` | Open-domain parts are kept exactly as drawn. | When the open domain was drawn correctly and must not change. |
| `SNAP_INNER_SIDE` | Open-domain parts are kept, but their borders are only moved towards the inner side of your feature: the feature can lose open domain, but does not grow into it. | Zones that include part of a street; the street side is not defined by the reference. |
| `SNAP_ALL_SIDE` (default) | Open-domain parts are kept, and their borders are moved to the reference on both the inner and the outer side: the feature can lose or gain open domain. | The general choice. |

**Impact:** with polygon reference data, this choice can change the area of a result considerably. With a line or point reference it has little effect.

### Snap strategy {#snap-strategy}
For lines and points (and for snapping by the processors): where on the reference a vertex may land.

| Choice | What happens | When to use |
| :--- | :--- | :--- |
| `ONLY_VERTICES` | Only to reference vertices, never to a point halfway a reference border. | Points that must be exactly on a reference vertex (e.g. boundary points). |
| `PREFER_VERTICES` (default) | Preferably to a reference vertex; to the nearest point on a reference border if there is no vertex nearby. | The general choice. |
| `PREFER_ENDS_AND_ANGLES` | First the end points of reference lines, then sharp corners, then other vertices. | Lines whose ends and corners matter, e.g. network segments. |
| `NO_PREFERENCE` | To the nearest point on the reference, vertex or not. | Smooth lines; the shortest move. |

### Threshold overlap (%) {#threshold-overlap-percentage}
A fallback rule. Default 50. Normally brdrQ decides from the relevant distance whether a reference polygon belongs to your feature. When that is not possible (the polygon is neither clearly inside nor clearly outside), this percentage decides: the reference polygon is included when at least this percentage of it is covered by your feature.

| Choice | Effect |
| :--- | :--- |
| low (e.g. 20) | Doubtful reference polygons are included sooner: results tend to be larger. |
| 50 (default) | Included when at least half is covered. |
| high (e.g. 80) | Only included when (almost) completely covered: results tend to be smaller. |

### Work folder
Folder for the output files and log of each run: `<work folder>/brdrqautocorrectborders/<date-time>/`. Default `brdrQ`. See [Output location](concepts.qmd#output-location).

* Every run gets its own subfolder, so earlier results are never overwritten.
* A relative path is placed in the folder of your QGIS project (or your home folder when the project is not saved). Use a full path to choose another place.
* When the folder cannot be written to, a temporary folder is used, with a warning; that folder is removed when QGIS closes. **Save the layers** you want to keep.

### Review percentage (%)
Default 10. Used for the `CORRECTION_` layer: a feature whose result differs more than this percentage from the original (`brdr_sym_diff_area_index_perc`) gets `brdrq_state = to_review` instead of `auto_updated`.

| Choice | Effect |
| :--- | :--- |
| low (e.g. 2–5) | More features to review; small changes are also checked. |
| 10 (default) | Only clearly visible changes are reviewed. |
| high (e.g. 25–50) | Fewer features to review; more is accepted automatically. |

It does not change the calculated geometry; only the workflow status.

### Process features in batches (`PROCESS_IN_BATCHES`)
Default off. When enabled, splits the thematic features into smaller groups and runs one brdr calculation per group.

* **On**: processes 50 features per batch without predictions, or 5 features per batch with predictions. Progress is updated between batches, and cancellation is checked before starting each next batch. This can keep QGIS responsive during large runs.
* **Off (default)**: processes all features in one brdr call. This avoids per-batch overhead, but progress and cancellation are unavailable until that call finishes.

The batch size is fixed by brdrQ. The selected option does not change the calculated result.

### Generate CORRECTION layer (review workflow)
Default on. Creates the `CORRECTION_` layer: a copy of your layer with the result as geometry and the fields `brdrq_state`, `brdrq_original_wkt`, `brdr_evaluation`, `brdr_metadata` and the change percentage. See [Review with the CORRECTION layer](#workflow-review-with-the-correction-layer).

* **On**: you get a work layer to review and correct the result, for example with FeatureAligner.
* **Off**: only `RESULT_` and `DIFF_` layers; useful when another process uses the result.
* Not created with `Prediction Strategy = ALL` (more than one row per feature).

### Load created layers in QGIS project
Default on. Adds the created layers to the layer panel, in a group.

* **On**: normal interactive use.
* **Off**: the layers are made and returned to Processing (e.g. to the next step in a model), but not added to the project.

### Review in FeatureAligner
With **Load created layers in QGIS project** on, the message bar shows a **Review in FeatureAligner** button after the run (only in QGIS with the brdrQ plugin loaded; not in models or `processing.run`). It opens the FeatureAligner on one feature of your thematic layer with the reference of this run:

* Which feature: the feature you selected in the `RESULT_` layer, else the first feature with `brdrq_state = to_review`, then `to_update`, else the first feature.
* Which reference: the same source as in the run (for `LOCREF` also the local layer and ID). If the FeatureAligner has no equivalent (the source is not available any more, or the local reference layer is gone), the message says so and the FeatureAligner keeps its own reference.
* The FeatureAligner works on the thematic layer, so that layer must be in the project (not in an edit session, projected CRS).

### Add metadata to output
Default off. Adds `brdr_metadata` (and `brdr_observations`) to `RESULT_`, `DIFF_` and the `CORRECTION_` layer. See [Traceability](output-attributes.qmd#traceability).

* **On**: every result records when and how it was made, and on which version of the reference. Switch it on when the result goes into production data that you want to update later with the [GRB Updater](autoupdateborders.md).
* **Off**: smaller output, slightly faster.

### Add attributes to output
Default off. Copies the attributes of your input layer to `RESULT_` and `DIFF_` layers.

* **On**: the result layers are directly usable, without a join.
* **Off**: only the `brdr_` fields; join on `brdr_id` when you need your own attributes. (The `CORRECTION_` layer always has your attributes, as it is a copy of your layer.)

### Show intermediate results (if the processor provides them)
Default off. Adds layers that show *why* the result looks like it does:

* `RLVNT_ISECT_...`: the relevant intersections, the parts of reference polygons that were included;
* `RLVNT_DIFF_...`: the relevant differences, the parts of your feature that were excluded.

Useful to understand a surprising result; not needed for production. Not every processor provides them.

### Write extra brdr log
Default off. Writes the detailed log of the brdr library to a file in the work folder (the log tab shows where).

* **On**: when a result is unexpected or something fails, and you want to know why (or to send to support).
* **Off**: normal use; the log tab only shows the main steps.

With this setting off, warnings of brdr (for example Z/M values that were dropped, or geometries that were repaired) are still shown in the log tab, summarised as one warning per kind.

## Recommended Presets
- **Fast Scan**: `PREDICTIONS=NO_PREDICTIONS`, `Relevant Distance=2-4`, `REVIEW_PERCENTAGE=10`.
- **Balanced Production**: `PREDICTIONS=PREDICTIONS`, `Prediction Strategy=BEST`, `Full Reference Strategy=PREFER_FULL_REFERENCE`, `Relevant Distance=3-5`.
- **Strict QA**: lower `REVIEW_PERCENTAGE` (`5-8`), conservative `Relevant Distance`, stricter full-reference mode.
- **Exploration**: `PREDICTIONS=PREDICTIONS`, `Prediction Strategy=ALL`, `SHOW_INTERMEDIATE_LAYERS=True`, `LOG_INFO=True`.
- **Direct Output Only**: `GENERATE_CORRECTION_LAYER=False` when your process consumes only `RESULT_` and `DIFF_` layers.
- **Model Designer intermediate step**: `LOAD_OUTPUT_LAYERS=False` so downstream model steps can use the outputs without filling the QGIS layer tree with intermediate layers.

## Output Parameters

With `LOAD_OUTPUT_LAYERS=True`, the script generates a group in the QGIS layer tree. Layer names get a suffix with this pattern: `_DIST_<relevant_distance>_<reference>_<timestamp>`. With `PREDICTIONS=PREDICTIONS`, `_PREDICTIONS` is appended.

With `LOAD_OUTPUT_LAYERS=False`, the same outputs are created and returned to QGIS Processing, but they are not automatically loaded into the project. This is useful when Autocorrectborders is an intermediate step in Model Designer.

With `LOAD_OUTPUT_LAYERS=False` the output files are still written to (and can overwrite files in) the work folder, see [Files stay on disk](concepts.qmd#output-files-on-disk). When the result contains several geometry types, it is split into one layer per type; the `RESULT` output is the layer with the highest dimension, see [Mixed geometry types in the result](concepts.qmd#mixed-geometry-result).

The main output layers are:

* `RESULT_DIST_...`: resulting geometries after alignment.
* `DIFF_DIST_...`: differences (+ and -) between original and resulting geometry.
* `DIFF_MIN_DIST_...`: differences (-) between original and resulting geometry.
* `DIFF_PLUS_DIST_...`: differences (+) between original and resulting geometry.
* optional `RLVNT_DIFF_DIST_...`: relevant differences (parts to exclude), used when processing the resulting geometry.
* optional `RLVNT_ISECT_DIST_...`: relevant intersection (parts to include), used when processing the resulting geometry.
* optional `CORRECTION_DIST_...`: workflow layer copied from the thematic layer, with updated geometries and `brdrq_state` for review.

The `RESULT_` and `DIFF_` layers are the primary tool output. You can use them directly in your own workflow without doing anything with the `CORRECTION_` layer.

The `CORRECTION_` layer is only generated when `GENERATE_CORRECTION_LAYER=True` and the output represents one selected result per feature. When `PREDICTIONS=PREDICTIONS` is combined with `Prediction Strategy=ALL`, no `CORRECTION_` layer is generated because that setting is meant to analyze all candidate predictions.

### NOT_CHANGED layer (optional)

With `GENERATE_NOT_CHANGED_LAYER=True` (advanced parameter, off by default) the tool adds a layer `NOT_CHANGED_...` with the features of your thematic layer whose `brdrq_state` is `not_changed`, with their **original** attributes and geometry. The log shows how many features are unchanged and how many changed. With `LOAD_OUTPUT_LAYERS=False` the layer is returned as output `OUTPUT_NOT_CHANGED` but not loaded in the project. With the option off, the outputs are the same as before.

<img src="./figures/output.png" width="100%" />

## Workflow: Direct RESULT/DIFF Usage

Use this workflow when your process only needs the calculated geometry and the differences from the original input:

1. Run Autocorrectborders.
2. Use `RESULT_DIST_...` as the aligned geometry output.
3. Use `DIFF_DIST_...`, `DIFF_PLUS_DIST_...`, and `DIFF_MIN_DIST_...` for QA, reporting, or filtering.
4. Disable `GENERATE_CORRECTION_LAYER` when the extra review layer would only create noise in your project.
5. In Model Designer, also set `LOAD_OUTPUT_LAYERS=False` when the next model step consumes the output and the layers should not appear in the project.

This is often the cleanest option for ETL, model builder, batch processing, or users who already have their own QA process.

## Workflow: Review With the CORRECTION Layer

Use this workflow when you want brdrQ to prepare a QGIS work layer for human review.

The `CORRECTION_DIST_...` layer contains a copy of the thematic layer, enriched with brdr/brdrQ fields. The original input layer is not modified.

`brdrq_state` is a brdrQ workflow status. It is not a quality score or evaluation score from the underlying brdr algorithm. Use this status to decide which features were handled automatically and which still need human attention.

| `brdrq_state` | Meaning | Typical action |
| :--- | :--- | :--- |
| `not_changed` | The feature is considered unchanged. This happens, for example, when brdr returns `no_change` or when the symmetrical difference is very small. | No action needed, except for optional sampling QA. |
| `auto_updated` | Autocorrectborders found a usable result and automatically wrote the calculated geometry into the `CORRECTION_` layer. | Review by sample or according to your QA procedure. |
| `to_review` | A result or proposal exists, but brdrQ marks the feature for review. This can happen because of multiple candidates for the same ID, a change percentage above `REVIEW_PERCENTAGE`, or a stable result that should not be accepted without review. | Open the feature in FeatureAligner and decide whether the proposed geometry is correct. |
| `to_update` | No automatically applicable result could be determined. The original geometry remains visible in the `CORRECTION_` layer and difference values are set to `-1`. | Handle the feature manually in FeatureAligner or QGIS. Use predictions as a starting point where available. |
| `manual_updated` | A user selected and saved a proposed geometry in FeatureAligner with `Save geometry`. This status is not assigned by Autocorrectborders itself. | Treat as manually reviewed and updated. |
| `none` | Technical initial value before brdrQ assigns a workflow status. | Should normally not remain as final output. Check processing logs if it does. |

`brdr_evaluation` is different from `brdrq_state`. It comes from the brdr evaluation phase and describes how brdr categorizes a prediction. brdrQ then translates that evaluation into a practical workflow status in `brdrq_state`.

Possible values include:

| `brdr_evaluation` | Interpretation |
| :--- | :--- |
| `no_change` | brdr evaluates that the geometry does not need to change. |
| `prediction_unique`, `prediction_unique_full` | A unique candidate prediction was found; `full` indicates full reference overlap. |
| `equality_by_id`, `equality_by_full_reference`, `equality_by_id_and_full_reference` | brdr finds equality by ID, full reference overlap, or both. |
| `to_check_prediction_full`, `to_check_prediction_multi`, `to_check_prediction_multi_full` | Candidate predictions exist, but human review is needed. |
| `to_check_original`, `to_check_no_prediction` | The original geometry or the absence of a prediction needs review. |
| `not_evaluated` | No full evaluation phase was run, or no usable evaluation value is available. |

If you only see `not_evaluated`, that is usually expected when `PREDICTIONS=NO_PREDICTIONS`. Autocorrectborders then performs one quick calculation for the configured `RELEVANT_DISTANCE` and does not run the full evaluation and selection of all candidate predictions. Choose `PREDICTIONS=PREDICTIONS` if you need the brdr evaluations of candidate predictions.

## Use Outside QGIS, For Example FME

Autocorrectborders is a QGIS Processing algorithm around the Python library `brdr`. For FME, ETL pipelines, or other software, the recommended integration is to call `brdr` directly, for example from an FME PythonCaller or a custom transformer.

This avoids an unnecessary dependency on QGIS and brdrQ in automated data flows. The bulk logic of Autocorrectborders can be reproduced by calling `brdr` with the same conceptual parameters: thematic geometry, reference geometry, relevant distance, prediction settings, open-domain strategy, snap strategy, and evaluation strategy. brdrQ remains the ready-to-use QGIS interface and QGIS workflow for that functionality.

There is no separate brdrQ API that FME needs to call. If an API-based integration is required, it is best implemented as a lightweight service around `brdr` itself.

## Example of Usage

You can run Autocorrectborders from the QGIS Python console or a script. Parameters you leave out get their default value.

The list parameters (`ENUM_...`, `PREDICTIONS`, `..._STRATEGY`) take the **position** (index, starting at 0) of the option in the list. Print the current lists with:

```python
processing.algorithmHelp("brdrqprovider:brdrqautocorrectborders")
```

::: {.callout-warning}
The list of reference sources is partly read from online services (GRB collections, ADPF years, Dutch BRK collections), so the index of an on-the-fly reference can change between brdrQ versions or over time. Index `0` is always `LOCREF`. For scripts that must keep working, use `LOCREF` with a reference layer you prepared yourself, or check the index with `processing.algorithmHelp` first.
:::

```python
import processing

params = {
    "INPUT_THEMATIC": "themelayer",          # layer name, layer id or path
    "COMBOBOX_ID_THEME": "theme_identifier", # unique ID field
    "ENUM_REFERENCE": 0,                     # 0 = LOCREF (local reference layer)
    "INPUT_REFERENCE": "referencelayer",
    "COMBOBOX_ID_REFERENCE": "CAPAKEY",      # unique ID field of the reference
    "RELEVANT_DISTANCE": 2,                  # meters
    "PREDICTIONS": 0,                        # 0 = NO_PREDICTIONS, 1 = PREDICTIONS
    "PREDICTION_STRATEGY": 1,                # 0 = ALL, 1 = BEST, 2 = ORIGINAL
    "FULL_REFERENCE_STRATEGY": 2,            # 0 = ONLY_, 1 = PREFER_, 2 = NO_FULL_REFERENCE
    "ENUM_PROCESSOR": 0,                     # 0 = AlignerGeometryProcessor
    "ENUM_OD_STRATEGY": 3,                   # 0 = EXCLUDE, 1 = AS_IS, 2 = SNAP_INNER_SIDE, 3 = SNAP_ALL_SIDE
    "ENUM_SNAP_STRATEGY": 1,                 # see processing.algorithmHelp
    "THRESHOLD_OVERLAP_PERCENTAGE": 50,
    "REVIEW_PERCENTAGE": 10,
    "WORK_FOLDER": "D:/gis/brdrq_output",    # use a full path in scripts
    "PROCESS_IN_BATCHES": False,              # opt in to processing in batches
    "GENERATE_CORRECTION_LAYER": True,
    "LOAD_OUTPUT_LAYERS": True,
    "ADD_METADATA": True,
    "ADD_ATTRIBUTES": True,
    "SHOW_INTERMEDIATE_LAYERS": False,
    "LOG_INFO": False,
}

result = processing.run("brdrqprovider:brdrqautocorrectborders", params)
```

## TIPS

- Set PREDICTIONS for the best results. This will analyse the full range of
  RELEVANT_DISTANCES (FULL SCAN), and returns the best stable results. A side-effect is that the processing-time is much
  slower. By default this parameter is set to False to have quicker results (QUICK SCAN), missing the better results.

- Analyse your thematic dataset and try to gain insight into the 'deviation' (precision and accuracy from the reference
  layer):
    - Where does the thematic data come from?
    - when was it created,
    - on what reference limits was it drawn at the time,
    - Which drawing rules have been applied (e.g. accuracy of 0.5m)
    - ...

This allows you to gain insight into the 'deviation' and which RELEVANT_DISTANCE value can best be applied.

- The thematic layer must be in a projected CRS with units in meter. The result is calculated in that CRS; a local
  reference layer in another CRS is reprojected automatically.
- Thematic boundaries consisting of 1 or a few reference polygons are processed by the script in a few seconds. If the
  thematic boundaries cover a very large area (~1000 and reference polygons), it may take several minutes for the OUTPUT
  to be calculated. It's best to let QGIS finish this processing before proceeding
- In practice, we notice that large thematic demarcations are sometimes drawn more roughly (less precisely or
  inaccurately), so that a high RELEVANT DISTANCE is required to shift them to the reference file. For large areas that
  are drawn 'roughly', it is best to use a high RELEVANT_DISTANCE (e.g. >10 meters) and:
    - OD-strategy EXCLUDE: if you want to completely exclude all public domain
    - OD-strategy AS_IS: if you want to include all the covered public domain AS IS in the result
    - OD strategy SNAP_INNER_SIDE: if you want to keep the public domain within the demarcation, but move the edges to
      the inner side of the thematic polygon
    - OD strategy SNAP_ALL_SIDE: if you want to keep the public domain within the demarcation, but move the edges to
      the inner & outer side of the thematic polygon


## Output fields

The fields in the output layers (`brdr_area`, `brdr_stability`, `brdr_prediction_score`, `brdr_evaluation`, `brdrq_state`, …) are explained on a separate page: [Output attributes](output-attributes.qmd). It lists every field, when you get it, and what you can do with it.
