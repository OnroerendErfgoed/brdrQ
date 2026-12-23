---
title: "Copy geometries"
lang: en
---

# Copy geometries: bring accepted geometries back to your original layer

The bulk tools never change your input layer: they make new layers. This Processing algorithm takes the geometries you accepted in the `CORRECTION_` layer and writes them back into your **original** layer.

## How it works

1. Run Autocorrectborders or the GRB Updater with the `CORRECTION_` layer, and handle the features that need review (for example in the FeatureAligner).
2. Run **Copy geometries** (menu `Vector` → `brdrQ` → `Generic`, or Processing Toolbox, provider *brdrQ*, group *Generic*; also usable in the Model Designer).
3. Review the changes in the original layer. They are in its **edit buffer**: save the layer edits to keep them, or undo them with Ctrl+Z. Nothing is committed by the tool.

## Parameters

| Parameter | Meaning |
| :--- | :--- |
| `INPUT_ORIGINAL` | The original thematic layer that receives the geometries. |
| `ID_FIELD` | The thematic ID field. It must exist, with the same name, in both layers (the `CORRECTION_` layer is a copy of your layer, so it does). |
| `INPUT_CORRECTION` | The `CORRECTION_` layer (needs the field `brdrq_state`). |
| `STATES` | Which `brdrq_state` values are copied. Default: `auto_updated` and `manual_updated`. Features with another state stay unchanged. |

## Rules

* Features are matched on the thematic ID. IDs that are duplicated in either layer, or empty, are skipped and reported in the log, as are IDs of the `CORRECTION_` layer that are not found in the original layer.
* If the CRS of the `CORRECTION_` layer differs from the original layer, the geometries are reprojected.
* The geometry type must be the same in both layers. A single-part result is converted to multi-part (and a one-part multi-geometry to single) to fit the original layer.
* Only the geometry is copied; attributes of the original layer are not changed.
