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
`Save geometry` writes the chosen geometry **directly to your layer and saves it**. There is no separate "save edits" step and it cannot be undone with Ctrl+Z (use `Restore original` to go back). By default brdrQ asks for confirmation first. Work on a copy (for example the `CORRECTION_` layer of Autocorrectborders) if you want to keep the original data.
:::

## Video

{{< video src="./figures/brdrQ_featurealigner.mp4" muted width="600" height="400" title="BrdrQ FeatureAligner Demo" >}}

## Step by step

<img src="./figures/featurealigner.png" width="50%" />

1. Click **FeatureAligner** on the brdrQ toolbar (or `Vector` → `brdrQ`). The panel opens on the right. It is organised in five numbered steps, from top to bottom (the **Docs** button in the top right opens this page):
2. **1. Layer**: choose your **layer**. It must have a projected CRS in meters and must **not** be in edit mode.
3. **2. Feature(s)**: choose the feature(s) to work on, in one of these ways:
   * pick a feature from the **Features** list (use the filter box to search);
   * click `Select feature(s) on map` and click one or more features on the map.

   Then click a feature in the list. brdrQ zooms to it, loads the reference around it and calculates the predictions (the progress bar is in step 4).
4. **3. Reference & distance**: shows the **reference** the features are aligned to and the **maximal relevant distance**. Click the reference (or **Change...**) to open the [settings](#settings) and choose another reference or other alignment settings. Close the settings window to use them.
5. **4. Predictions**: the predictions of the selected feature appear in the list, with the relevant distance of each prediction. Look at them on the map: click them in the list, or move the slider or the distance box (**Relevant distance**) to see the result for any distance.
6. **5. Save**: when you see the result you want, click **`Save geometry`**. brdrQ asks "Save the geometry to layer '...'?" (tick **Do not ask again**, or use the [setting](settings.md), to skip this question). The geometry is then written to your layer and the message bar and status line say `Geometry saved to layer '...'`. If the layer has a `brdrq_state` field, it becomes `manual_updated`.
7. Changed your mind? Click **`Restore original`** (also in step 5) to put the original geometry back (no confirmation is asked). The original is taken from the field `brdrq_original_wkt` when the layer has it, otherwise it is the unchanged geometry of this session. If the layer has a `brdrq_state` field, it becomes `to_update`.

Below step 5 the panel shows a **status line** with the last message of brdrQ (for example how many features are listed, or why something did not work). An error is shown in red. Hover over the line to read the full message. Two sections under the status line are collapsed by default, to keep the panel short; click their title to open or close them (brdrQ remembers your choice in your QGIS profile):

* **More tools**: `Plot` shows a graph of the change (m²) against the relevant distance (flat parts of the graph are the stable results, the predictions), `Visualize` shows the predictions side by side, `WKT` shows the geometry of the selected prediction as text, and `Select partial area on map` limits the alignment to a part of the feature. While a partial area is active, the section opens by itself and its title says *(partial area active)*.
* **Log**: the technical messages of the last calculation, with more detail than the status line.

<!-- Partial area: hidden while PARTIAL_AREA_ENABLED = False in plugin/brdrq/brdrq_dockwidget_featurealigner.py.
Restore this section, and this bullet in step 4 of the step-by-step list, when the feature is switched on again:
   * click `Select partial area on map` and draw a polygon: only the part of the feature inside that polygon is aligned. See [Partial area](#partial-area).

## Partial area: align only part of a feature {#partial-area}

Sometimes only one side of a feature needs to follow the reference: for example the border with a street that was recently measured again, while the rest of the outline is correct and must stay as it is. With a **partial area** you tell brdrQ where it may change the geometry.

**How to use it**

1. Choose your layer and click **`Select partial area on map`**.
2. Draw a polygon on the map around the part that may change: click to add points. Finish with a **double-click** or **`Enter`** (at least 3 points).
3. The polygon stays visible on the map in green. All features of the layer that touch the polygon are listed in the **Features** list. When there is only one, it is selected at once.
4. Click a feature in the list. The predictions are calculated as usual, but only for the part of the feature inside the partial area.
5. Save or reset the geometry as usual.

**What happens to the feature**

* The part of the feature **inside** the partial area is aligned to the reference.
* The part **outside** the partial area is kept unchanged and is merged back with the aligned part. The result is one geometry, which you save as usual.
* brdrQ looks at the reference around the partial area (within the relevant distance), so the aligned part connects to the reference just outside the polygon.
* A feature that does not touch the partial area cannot be calculated: the log shows *"Selected feature does not intersect the partial processing area."*

**Removing the partial area**

While a partial area is active, the button reads **`Reset partial area`**. Click it to remove the partial area: the next calculation uses the whole feature again. The partial area is also removed when you choose another layer or close the FeatureAligner.

**Tips**

* Draw the polygon a little wider than the border you want to change, but keep away from the borders that must stay unchanged.
* A partial area is useful for large features (for example long roads or big parcels): only the part you are working on is calculated.
* The partial area applies to every feature you calculate while it is active. Remove it when you want to align whole features again.

-->

## Open a feature from a bulk run {#review-from-bulk}
After [Autocorrectborders](autocorrectborders.md#review-in-featurealigner) or the [GRB Updater](autoupdateborders.md#review-in-featurealigner), the **Review in FeatureAligner** button in the message bar opens the dock on the feature to check, with the reference of that run.

## Settings {#settings}

<img src="./figures/featurealigner_settings.png" width="50%" />

Click **Settings** in the panel. The settings are remembered in your QGIS project and in your QGIS user profile. A change applies to the next calculation: click the feature again to recalculate.

#### Simple and Advanced {#settings-levels}
What the window shows depends on the **UI level** of the [brdrQ Settings](settings.md):

| Setting | Simple | Advanced |
| :--- | :---: | :---: |
| Reference layer, Local reference layer and its ID | shown | shown |
| Maximal relevant distance (m) | shown | shown |
| OpenDomain Strategy, FullReference Strategy, Processing - algorithm, Snap Strategy, Threshold value (%), Add brdr_metadata | hidden | shown |

In *Simple* the window ends with the line "Showing basic settings. Change in brdrQ Settings." A hidden setting keeps its stored value (or its default when you never set it), so changing the level never changes your results. If you change the level while the panel is open, the settings window follows at once. The panel itself (slider, predictions, Save and Reset) is the same at both levels.

### Reference layer, Local reference layer and its ID
What the features are aligned to. See [Reference sources](concepts.qmd#reference-sources) and the [Reference choices of Autocorrectborders](autocorrectborders.md#reference).

| Choice | What happens |
| :--- | :--- |
| `LOCREF` | A layer in your project. Fill in the local reference layer and its unique ID. A layer in another CRS is reprojected on the fly to the CRS of the thematic layer. |
| an on-the-fly source (GRB, ADPF, cadastral parcels, BRK, OSM) | The reference around the selected feature is downloaded each time you calculate a feature. Needs an internet connection. |

#### Your own WFS references {#wfs-references}
You can save a WFS service as a reference option of its own:

1. Add the WFS layer to your QGIS project (**Layer > Add Layer > Add WFS Layer**). Use a QGIS authentication configuration if the service needs a login: brdrQ reads the features through the QGIS layer, so the QGIS proxy and authentication settings keep working.
2. Open the brdrQ Settings, tab **Reference sources** (the **Reference sources...** button next to the reference list in the FeatureAligner **Settings** opens it). At **WFS layer** choose the layer (only WFS layers of the project are listed) and at **WFS unique ID** its unique ID field. Give it a name at **WFS reference name** and click **Save as reference**.
3. The option `WFS - <name>` appears in the reference list, after the built-in options (it is listed under **My WFS layers** and can be switched off there). Select it in the FeatureAligner **Settings** and click **OK**. It stays available after you restart QGIS (it is stored in your QGIS user profile, not in the project).

Only the features around the selected feature are read from the service. The layer can be removed from the project afterwards: the saved entry keeps its own connection. If the service cannot be reached (or the login is wrong) brdrQ shows a message instead of calculating; the waiting time is the QGIS network timeout (**Settings > Options > Network**).

To remove an entry: select it under **My WFS layers** on the **Reference sources** tab and click **Remove selected WFS reference**. The WFS references are only available in the FeatureAligner, not in the Processing tools.

### Maximal relevant distance (m)
Default 5 m, at most 100 m. The largest distance for which predictions are calculated: brdrQ calculates every distance from 0 up to this value, and you can look at the result for each of them with the slider.

| Choice | Effect |
| :--- | :--- |
| small (1–3 m) | Fast; steps of 10 cm; only small corrections. |
| medium (3–7.5 m) | Steps of 10 cm; covers most data. |
| large (> 7.5 m) | Large corrections are possible, but the steps become 20 cm (above 7.5 m), 50 cm (above 15 m) or 1 m (above 50 m), and the calculation takes longer. From 25 m on, brdrQ shows a message that the calculation can take longer: up to tens of seconds for a feature with many reference features around it. |

See also [Limits](#limits).

### Processing - algorithm
The [processor](autocorrectborders.md#processor): `AlignerGeometryProcessor` (general choice, reset to this value at every start), `NetworkGeometryProcessor` (follow a line network) or `SnapGeometryProcessor` (snap vertices only).

### OpenDomain Strategy
Default `SNAP_ALL_SIDE`. What happens with the parts of the feature outside the reference polygons: `EXCLUDE` removes them, `AS_IS` keeps them as drawn, `SNAP_INNER_SIDE` keeps them but only moves borders inwards, `SNAP_ALL_SIDE` keeps them and moves borders inwards and outwards. See [Open Domain Strategy](autocorrectborders.md#open-domain-strategy).

### Snap Strategy (for lines/points)
Default `PREFER_VERTICES`. Where on the reference a vertex of a line or point may land: `ONLY_VERTICES`, `PREFER_VERTICES`, `PREFER_ENDS_AND_ANGLES` or `NO_PREFERENCE`. See [Snap Strategy](autocorrectborders.md#snap-strategy). Has no effect on polygons with the default processor.

### FullReference Strategy
Default `PREFER_FULL_REFERENCE`. Which predictions are listed, and in which order. The **Prediction(s)** list shows at most 4 predictions:

| Choice | Effect in FeatureAligner |
| :--- | :--- |
| `ONLY_FULL_REFERENCE` | Only predictions that consist of whole reference polygons are listed. |
| `PREFER_FULL_REFERENCE` (default) | All predictions are listed; full-reference predictions get a higher score. |
| `NO_FULL_REFERENCE` | All predictions, no preference. |

### Threshold value (%)
Default 50. The fallback rule for reference polygons that cannot be decided on distance alone: such a polygon is included when at least this percentage of it is covered by the feature. Lower = results tend to be larger, higher = smaller. See [Threshold overlap percentage](autocorrectborders.md#threshold-overlap-percentage).

### Add brdr_metadata?
Default off. Whether the calculated results carry `brdr_metadata` (see [Metadata](concepts.qmd#metadata-brdr_metadata)).

| Choice | Effect |
| :--- | :--- |
| on | When you save a geometry in a layer with a `brdr_metadata` field (every `CORRECTION_` layer has one), the metadata of the saved result is written to it. Switch it on when you want to update the data later with the [GRB Updater](autoupdateborders.md). |
| off | Slightly faster. When the layer has a `brdr_metadata` field, `Save geometry` empties it, because the old value no longer describes the new geometry. |

## Limits {#limits}

FeatureAligner calculates every distance step for one feature while you wait, so it has some limits to stay fast:

| Situation | What happens |
| :--- | :--- |
| Feature larger than 0.1 km² (100 000 m²) | Predictions are calculated in steps of 50 cm instead of 10 cm. |
| Maximal relevant distance above 7.5 m | Steps of 20 cm; above 15 m, steps of 50 cm; above 50 m, steps of 1 m. |
| Maximal relevant distance of 25 m or more | A message that the calculation can take longer. |
| Feature larger than 1 km² (1 000 000 m²) | No calculation. Use [Autocorrectborders](autocorrectborders.md) for this feature. |
| Layer in edit mode | Save and Reset are refused. Stop editing first (saving or discarding your own edits). |
| Layer without CRS, or with a geographic CRS (degrees) | The layer is refused. Reproject it to a projected CRS in meters. |
| Local reference layer without a CRS | The reference is refused. Define the CRS of the reference layer. |

## Reset: what is the "original" geometry?

* If the layer has a `brdrq_original_wkt` field (every `CORRECTION_` layer has one), brdrQ stores the original geometry there the first time you save. Reset always goes back to that geometry, also in a later QGIS session.
* Without that field, Reset uses the geometry as it was when brdrQ calculated the predictions. That only works while the feature is still loaded in FeatureAligner. Add a text field `brdrq_original_wkt` to your layer if you want a reset that always works.

## Tips

* Start with a small maximal relevant distance (for example 3 m); increase it only when the right result is not among the predictions.
* The first prediction (0 m) is the original geometry. When you see only that one, the reference is too far away or the relevant distance is too small.
* For many features at once, use [Autocorrectborders](autocorrectborders.md) first and come back to FeatureAligner only for the features with `to_review` or `to_update`.

## Fields that FeatureAligner writes

When you save or reset a geometry, FeatureAligner only changes the geometry and, when your layer has them, these fields: `brdrq_state` (`manual_updated` after Save, `to_update` after Reset), `brdrq_original_wkt` and `brdr_metadata`. See [Output attributes](output-attributes.qmd#workflow-fields).
