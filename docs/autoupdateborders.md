---
title: "GRB Updater"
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

## Parameter Guide

### Thematic Layer
- **Definition**: Input geometry layer to be temporally updated.
- **Why use it**: Defines which existing aligned features will be migrated to newer GRB geometry.
- **Choices**: Projected CRS layer with stable geometry.
- **Impact**: Bad source quality propagates into update uncertainty.

### Thematic ID
- **Definition**: Unique feature key.
- **Why use it**: Maintains stable lineage over update cycles.
- **Choices**: Unique text/numeric field.
- **Impact**: Non-unique IDs reduce traceability and review clarity.

### Reference Layer
- **Definition**: GRB source selection (ADP, GBG, KNW).
- **Why use it**: Picks the target dataset type for update.
- **Choices**: Match source to domain object type.
- **Impact**: Wrong reference type leads to semantically wrong updates.

### Relevant Distance (meters)
- **Definition**: Maximum search shift for update candidates.
- **Why use it**: Limits update aggressiveness.
- **Choices**: 3-5 typical; higher for rough legacy datasets.
- **Impact**: Higher distance finds more candidates but increases ambiguity.

### Prediction Strategy
- **Definition**: Policy when multiple candidate updates exist.
- **Why use it**: Controls determinism vs analysis.
- **Choices**: BEST, ALL, ORIGINAL.
- **Impact**: BEST is production default; ALL increases review scope; ORIGINAL is safe fallback.

### Full Reference Strategy
- **Definition**: Preference strength for full-reference-overlap candidates.
- **Why use it**: Enforces stricter topological confidence.
- **Choices**: `ONLY_FULL_REFERENCE`, `PREFER_FULL_REFERENCE`, `NO_FULL_REFERENCE`.
- **Impact**: Stricter settings reduce risky updates but may hide alternatives.

### Open Domain Strategy
- **Definition**: Open Domain behavior outside reference coverage.
- **Why use it**: Aligns result with policy on non-covered areas.
- **Choices**: `EXCLUDE`, `ASIS`, `SNAP_INNER_SIDE`, `SNAP_ALL_SIDE`.
- **Impact**: Changes boundary inclusion/exclusion semantics.

### Snap Strategy
- **Definition**: Snap strictness to reference vertices.
- **Why use it**: Controls structural fit in line/point situations.
- **Choices**: `NO_PREFERENCE`, `PREFER_VERTICES`, `PREFER_ENDS_AND_ANGLES`, `ONLY_VERTICES`.
- **Impact**: Stricter settings improve vertex correctness but reduce flexibility.

### Processor
- **Definition**: Processing backend selector.
- **Why use it**: Runtime/performance optimization.
- **Choices**: `AlignerGeometryProcessor`, `NetworkGeometryProcessor`, `SnapGeometryProcessor`.
- **Impact**: Better defaults reduce runtime variance.

### Threshold overlap percentage (%)
- **Definition**: Fallback overlap threshold for edge-case relevance.
- **Why use it**: Stabilizes ambiguous relevance decisions.
- **Choices**: 0-100.
- **Impact**: Higher threshold = stricter acceptance.

### REVIEW_PERCENTAGE
- **Definition**: Change threshold for review categorization.
- **Why use it**: Tunes QA load.
- **Choices**: Lower for strict control, higher for throughput.
- **Impact**: Directly changes number of records to review.

### Generate CORRECTION Review/Workflow Layer
- **Definition**: Controls whether brdrQ creates an additional `CORRECTION_` layer with `brdrq_state`.
- **Why use it**: The layer supports manual follow-up after an update run.
- **Choices**: True when you want a review/work layer; False when `brdrQ_RESULT_` and `brdrQ_DIFF_` are sufficient.
- **Impact**: Disabling this keeps update runs cleaner. It does not change the calculated result or difference layers.

### Load created layers in QGIS project
- **Definition**: Controls whether brdrQ adds the created `brdrQ_RESULT_`, `brdrQ_DIFF_`, and optional `CORRECTION_` layers to the QGIS project/layer tree.
- **Why use it**: Keeps interactive update runs convenient, while allowing clean Processing Model Designer workflows.
- **Choices**: True for normal QGIS use; False when another model step consumes the outputs and you do not want intermediate layers in the layer panel.
- **Impact**: Disabling this does not prevent the outputs from being created or returned to Processing. It only skips automatic loading into the QGIS project.

### Work Folder
- **Definition**: Folder for the output files and log of each run: `<work folder>/brdrqautoupdateborders/<date-time>/`.
- **Why use it**: Every run gets its own folder, so earlier results are never overwritten.
- **Choices**: Default `brdrQ`. A relative path is placed in the folder of your QGIS project (or your home folder when the project is not saved). Use a full path to choose another place.
- **Impact**: When the folder cannot be written to, a temporary folder is used, with a warning. See [Output location](concepts.qmd#output-location).

### brdr_metadata field
- **Definition**: Field with the `brdr_metadata` that brdrQ wrote when the data was aligned earlier (with `Add brdr_metadata` switched on). It contains the date of the GRB version the feature was aligned to.
- **Why use it**: With this date, the GRB Updater only re-aligns the features near GRB changes made **since** that date. All other features are kept as they are, which is faster and avoids needless changes.
- **Choices**: The field name (default `brdr_metadata`), or empty.
- **Impact**: When the field is empty, missing, or a feature has no usable date, **every** feature is re-aligned to the current GRB. That still works, but takes longer and may also change features where the GRB did not change.

### Write extra logging (from brdr-log)
- **Definition**: Extended log output.
- **Why use it**: Diagnostics and troubleshooting.
- **Choices**: False/True.
- **Impact**: Better debugging, more log volume.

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

The main output layers are:

* `brdrQ_RESULT_...`: resulting geometries after update.
* `brdrQ_DIFF_...`: differences (+ and -) between original and resulting geometry.
* `brdrQ_DIFF_PLUS_...`: differences (+) between original and resulting geometry.
* `brdrQ_DIFF_MIN_...`: differences (-) between original and resulting geometry.
* optional `CORRECTION_...`: workflow layer copied from the thematic layer, with updated geometries and `brdrq_state` for review.

The `brdrQ_RESULT_` and `brdrQ_DIFF_` layers are the primary tool output. You can use them directly without using the `CORRECTION_` layer.

The `CORRECTION_` layer is only generated when `GENERATE_CORRECTION_LAYER=True` and the output represents one selected result per feature. Use `PREDICTION_STRATEGY=ALL` for ambiguity analysis. In that mode no `CORRECTION_` layer is generated because the output contains all candidate predictions rather than one reviewable update proposal per feature.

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






