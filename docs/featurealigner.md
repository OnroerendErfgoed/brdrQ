---
title: "FeatureAligner"
lang: en
---

# FeatureAligner: align features one by one

FeatureAligner is a panel next to the map. You pick a feature, brdrQ calculates the possible results ("predictions") for it, and you choose the one you want to keep. Use it to:

* align a few features by hand, with full control over the result;
* handle the features that [Autocorrectborders](autocorrectborders.md) marked as `to_review` or `to_update` in its `CORRECTION_` layer.

New to brdrQ? Read [Concepts](concepts.qmd) first, especially [relevant distance](concepts.qmd#relevant-distance) and [predictions](concepts.qmd#predictions-and-evaluation).

::: {.callout-warning}
`Save Geometry` writes the chosen geometry **directly to your layer and saves it**. There is no separate "save edits" step and no undo. Work on a copy (for example the `CORRECTION_` layer of Autocorrectborders) if you want to keep the original data.
:::

## Video

{{< video src="./figures/brdrQ_featurealigner.mp4" muted width="600" height="400" title="BrdrQ FeatureAligner Demo" >}}

## Step by step

<img src="./figures/featurealigner.png" width="50%" />

1. Click **FeatureAligner** on the brdrQ toolbar (or `Vector` → `brdrQ`). The panel opens on the right.
2. Click **Settings** and choose the reference and the [alignment settings](#settings). Close the settings window.
3. Choose your **layer** in the upper list. It must have a projected CRS in meters and must **not** be in edit mode.
4. Choose the **feature(s)** to work on, in one of these ways:
   * pick a feature from the **Features** list (use the filter box to search);
   * click `Select feature(s) on map` and click one or more features on the map;
   * click `Select partial area on map` and draw a polygon (double-click or `Enter` to finish): all features that touch the polygon are listed, and the calculation is limited to that area. Click the button again to remove the partial area.
5. Click a feature in the list. brdrQ zooms to it, loads the reference around it and calculates the predictions. They appear in the **Prediction(s)** list, with the relevant distance of each prediction.
6. Look at the predictions on the map: click them in the list, or move the slider or the distance box to see the result for any distance.
   * `Visualize` shows the predictions side by side;
   * `Plot` shows a graph of the change (m²) against the relevant distance. Flat parts of the graph are the stable results, the predictions.
7. When you see the result you want, click **`Save Geometry`**. The geometry is written to your layer. If the layer has a `brdrq_state` field, it becomes `manual_updated`.
8. Changed your mind? Click **`Reset Geometry`** to put the original geometry back. If the layer has a `brdrq_state` field, it becomes `to_update`.

The **Log** box at the bottom shows what brdrQ is doing and why something did not work.

## Settings

<img src="./figures/featurealigner_settings.png" width="50%" />

| Setting | What it does |
| :--- | :--- |
| Reference layer | The reference source: `LOCREF` for a layer in your project (then fill in the local reference layer and its unique ID), or a source that is downloaded on the fly. See [Reference sources](concepts.qmd#reference-sources). |
| Maximal relevant distance (m) | The largest distance for which predictions are calculated. See [Relevant distance](concepts.qmd#relevant-distance). |
| Processing - algorithm | The [processor](concepts.qmd#processor). Keep `AlignerGeometryProcessor` unless you have a reason to change it. |
| OpenDomain Strategy | What happens with parts of the feature outside the reference. See [Open domain](concepts.qmd#open-domain). |
| Snap Strategy (for lines/points) | Whether lines and points may snap anywhere on the reference, or should prefer reference vertices. |
| FullReference Strategy | Whether predictions that consist of whole reference polygons get priority. See [Predictions](concepts.qmd#predictions-and-evaluation). |
| Threshold value (%) | Fallback rule for reference polygons that cannot be decided on distance alone (default 50 %). |
| Add brdr_metadata? | Also write `brdr_metadata` when you save a geometry, if the layer has that field. See [Metadata](concepts.qmd#metadata-brdr_metadata). |

The settings are remembered in your QGIS project and in your QGIS user profile, so they are filled in again the next time.

## Limits

FeatureAligner calculates every distance step for one feature while you wait, so it has some limits to stay fast:

| Situation | What happens |
| :--- | :--- |
| Feature larger than 0.1 km² (100 000 m²) | Predictions are calculated in steps of 50 cm instead of 10 cm. |
| Maximal relevant distance above 7.5 m | Steps of 20 cm; above 15 m, steps of 50 cm. |
| Feature larger than 1 km² (1 000 000 m²) | No calculation. Use [Autocorrectborders](autocorrectborders.md) for this feature. |
| Layer in edit mode | Save and Reset are refused. Stop editing first (saving or discarding your own edits). |
| Layer without CRS, or with a geographic CRS (degrees) | The layer is refused. Reproject it to a projected CRS in meters. |
| Local reference layer in another CRS than the thematic layer | The reference is refused. Put both layers in the same CRS. |

## Reset: what is the "original" geometry?

* If the layer has a `brdrq_original_wkt` field (every `CORRECTION_` layer has one), brdrQ stores the original geometry there the first time you save. Reset always goes back to that geometry, also in a later QGIS session.
* Without that field, Reset uses the geometry as it was when brdrQ calculated the predictions. That only works while the feature is still loaded in FeatureAligner. Add a text field `brdrq_original_wkt` to your layer if you want a reset that always works.

## Tips

* Start with a small maximal relevant distance (for example 3 m); increase it only when the right result is not among the predictions.
* The first prediction (0 m) is the original geometry. When you see only that one, the reference is too far away or the relevant distance is too small.
* For many features at once, use [Autocorrectborders](autocorrectborders.md) first and come back to FeatureAligner only for the features with `to_review` or `to_update`.
