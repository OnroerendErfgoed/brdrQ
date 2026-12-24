---
name: brdrq-usage
description: Use when the user works in QGIS with the brdrQ plugin (the QGIS front end of the `brdr` library) or asks an agent to align, correct or update borders of a QGIS layer -- tools FeatureAligner, Autocorrectborders, GRB Updater (AutoUpdateBorders), `processing.run("brdrqprovider:...")`, layers named RESULT_/DIFF_/CORRECTION_, fields `brdr_*` / `brdrq_state`. Helps pick between brdrQ (QGIS GUI/Processing) and `brdr` (Python library / MCP server), pick the right brdrQ tool, bring agent results back into QGIS as layers, respect the CRS rule, and read the output attributes. Trigger on "brdrQ", "Autocorrectborders", "FeatureAligner", "GRB Updater", "brdrq_state", or "align this QGIS layer".
---

# Using `brdrQ` (QGIS plugin for `brdr`)

brdrQ moves the borders of a thematic layer (polygons, lines, points) onto a
reference layer inside QGIS, where the difference is only a drawing
inaccuracy (within the "relevant distance"). It is a front end for the
`brdr` library. This skill is decision-oriented and based on the brdrQ docs
(<https://onroerenderfgoed.github.io/brdrQ/>); for library questions use the
`brdr-usage` skill, for the MCP tools the `brdr-mcp-ops` skill. Both come
with the brdr Claude Code plugin
(<https://onroerenderfgoed.github.io/brdr/claude-code.html>, or the repo
<https://github.com/OnroerendErfgoed/brdr> if that page is not live yet).

## The non-negotiable basics

1. **Never install packages into the QGIS Python** (no `pip install` into
   QGIS's interpreter, the user site or the plugin `deps` folder). brdrQ
   manages its own `brdr` installation. An agent uses `brdr` / the `brdr`
   MCP server in its own environment, e.g. `uvx --from "brdr[mcp]" brdr-mcp`
   (this is what the brdr plugin configures), never the QGIS Python.
2. **Projected CRS in meters.** The thematic layer must have a projected CRS
   in meters (e.g. EPSG:31370 Lambert72, EPSG:3812 Lambert 2008, EPSG:28992
   RD New). A layer without CRS or in degrees (EPSG:4326) is refused by
   brdrQ. `brdr` does not reproject, so for agent work pass the CRS the
   coordinates are really in. The *QGIS project* CRS should be projected
   too: `relevant_distance` is in meters.
3. **Unique, filled-in ID** per thematic feature (`Thematic ID`). Empty or
   duplicate IDs stop a bulk run.
4. The bulk tools never change the input layer; FeatureAligner's
   `Save geometry` writes directly to the layer (it asks for confirmation by default), with no undo. Work on a
   copy (e.g. the `CORRECTION_` layer).
5. Test on a few features first (`Selected features only`).

## brdrQ or `brdr`?

| Situation | Use |
|---|---|
| The user wants to click, review, see results on the map | brdrQ (toolbar / `Vector` -> `brdrQ`) |
| Data is in a QGIS project and results must end up as layers/review workflow (`CORRECTION_`, `brdrq_state`) | brdrQ |
| Repeatable QGIS workflow, Model Designer, batch | brdrQ Processing algorithms (`brdrqprovider:...`) |
| Few geometries in the conversation, a quick check, or files on disk, no QGIS needed | `brdr` MCP tools (`brdr-mcp-ops`) |
| Scripts/pipelines outside QGIS, custom processors, parquet/gpkg export | `brdr` Python / CLI (`brdr-usage`) |

An agent cannot click in the brdrQ dock widgets (FeatureAligner is
interactive). It can run the Processing algorithms, or do the alignment with
`brdr` itself and hand the result to QGIS (below).

## Which brdrQ tool

| Goal | Tool | Notes |
|---|---|---|
| Align a whole layer in one run | **Autocorrectborders (bulk)** (`brdrqprovider:brdrqautocorrectborders`) | New layers `RESULT_`, `DIFF_` (+ `DIFF_PLUS_`, `DIFF_MIN_`), optional `CORRECTION_` (default on), optional `NOT_CHANGED_` (`GENERATE_NOT_CHANGED_LAYER`, default off) |
| Look at one feature, compare predictions, choose | **FeatureAligner** (dock widget) | Interactive; `Save geometry` writes into the layer, `Restore original` restores |
| Update data aligned to an older GRB to the current GRB (Flanders only) | **GRB Updater (Flanders)** (`brdrqprovider:brdrqautoupdateborders`) | Needs the earlier alignment in `METADATA_FIELD`: `brdr_metadata` (default; no date, so every feature is checked) or `brdr_observations` (has `last_version_date`: only features near GRB changes since then are re-aligned); an empty field re-aligns all features; optional `NOT_CHANGED_` layer with the unchanged features (`GENERATE_NOT_CHANGED_LAYER`) |

Typical combination: Autocorrectborders on the whole layer, then
FeatureAligner for the `to_review` / `to_update` features, then **Copy geometries**
(`brdrqprovider:brdrqcopygeometries`) to bring the accepted geometries back to the original layer.

Names in QGIS: menu `Vector` > `brdrQ` > `Generic` (FeatureAligner, Autocorrectborders (bulk),
Copy geometries) and `Flanders (GRB)` (GRB Updater (Flanders)); the same group names in the
Processing Toolbox under the provider *brdrQ*. The algorithm ids above and the parameter names
(`ENUM_REFERENCE`, `RELEVANT_DISTANCE`, ...) never change with the display names; the parameter
labels are plain text (`Relevant distance (m)`, `Use predictions`, ...).

Choices that matter (details in the tool pages):

- **Reference**: `LOCREF` (a layer in the project; best for large areas and
  repeatable runs) or an on-the-fly source (GRB, ADPF, OSM, Belgian
  cadastral parcels, Dutch BRK). ADPF offers every available year (the 5
  most recent first, older years at the end of the list). On-the-fly downloads are limited to
  550 km²; a local reference in another CRS is reprojected.
- **Relevant distance** (m): start low (0.5-2 m careful data, 2-5 m older
  reference/aerial photos, 5-10 m rough) and increase if too much stays
  unchanged. Use predictions (`Use predictions = PREDICTIONS`) for difficult
  features: slower, but picks the most stable result.
- Parameter names and enum order are stable (stored in models); for a
  script see the `processing.run` example at the bottom of each tool page
  in `docs/`. Read the real parameter list, do not guess names.

## Bringing agent results into QGIS

The `brdr` MCP tools return GeoJSON in the message (`result`,
`result_diff_plus`, `result_diff_min`). To get them into QGIS:

1. Write the `result` FeatureCollection to a `.geojson` file, keeping the
   `brdr_*` attributes (use `attributes=true`; set `metadata=true` if the
   GRB Updater should be able to use the result later).
2. Add it in QGIS (drag the file in, `Layer` -> `Add Layer` -> `Add Vector
   Layer`, or `iface.addVectorLayer(path, name, "ogr")` in the Python
   console).
3. **Check the layer CRS** (Layer Properties -> Information) and set it to
   the CRS the agent worked in (e.g. EPSG:31370) if QGIS did not detect it;
   do not "reproject" a layer that has the wrong CRS assigned.
4. Join back to the original data on `brdr_id` (= the thematic ID).
5. Prefer a new file/layer over overwriting the user's layer; for review
   use the brdrQ `CORRECTION_` workflow when possible.

Only report features you actually saw: a response with `geojson._truncated`
was capped (raise `max_features` or narrow `thematic_ids`).

## Reading the output attributes

`brdr_*` fields come from the library, `brdrq_*` fields are added by brdrQ
(full reference: `docs/output-attributes.qmd`).

| Field | Meaning |
|---|---|
| `brdr_id` | Value of the thematic ID; join key to the original layer |
| `brdr_remark` | List of remarks, `[]` = none. Filter `"brdr_remark" <> '[]'` for special cases |
| `brdr_sym_diff_area_index(_perc)` | Total change (added + removed), in m² / % of the original; sort on it |
| `brdr_diff_area_index(_perc)`, `brdr_diff_length_index(_perc)` | Area / length difference; length is the main measure for lines |
| `brdr_relevant_distance` | Distance of this result (with predictions often below the maximum) |
| `brdr_stability` | True = result does not change with a small change of distance |
| `brdr_full_actual` | True = result consists of whole reference polygons |
| `brdr_prediction_score` | 0-100 trust of the prediction; `-1` = no prediction, original returned |
| `brdr_prediction_count` | Number of predictions; 1 = unique |
| `brdr_evaluation` | `equality_*` / `prediction_unique*` confident; `to_check_*` needs a person; `not_evaluated` is normal without predictions |
| `brdr_metadata`, `brdr_observations` | Traceability (JSON); **keep both**, the GRB Updater needs them (`brdr_observations` holds the GRB date) |
| `brdrq_state` (CORRECTION layer) | `not_changed`, `auto_updated`: done; `to_review`: confirm (change above `REVIEW_PERCENTAGE`, default 10 %, or a line/point result); `to_update`: no usable result (empty/unstable), original kept; `manual_updated`: set by FeatureAligner |
| `brdrq_original_wkt` | Original geometry, used by `Restore original` |

Work list: `"brdrq_state" IN ('to_review','to_update')`. Never silently trust
a `to_check_*` result in an automated flow.

## Common first-run problems

| Symptom | Check |
|---|---|
| Tools disabled / brdr missing | Plugin asks for a QGIS restart after installing brdr; see `docs/qa.qmd#installation-problems`. Do not fix it by pip-installing into the QGIS Python |
| Layer refused | No CRS, or geographic CRS: reproject to a projected CRS in meters first |
| Run stops on IDs | Empty or duplicate thematic IDs |
| Nothing changes | Relevant distance too small, or reference does not cover the features |
| Results look shifted | Wrong CRS assigned to an imported agent result |
| GRB sources fail | Only EPSG:31370 / EPSG:3812; on-the-fly area limit 550 km² |

## Deeper material (link, don't duplicate)

- Docs: <https://onroerenderfgoed.github.io/brdrQ/> (getting started, concepts, tool pages, output attributes); sources in `docs/` (EN) and `docs/nl/` (NL)
- Agent setup: "Use with an AI agent" in `docs/ai-agent.qmd`
