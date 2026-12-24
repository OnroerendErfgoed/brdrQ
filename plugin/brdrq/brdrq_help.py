"""Glossary of brdr concepts for tooltips and Processing help.

One place with a short explanation per concept and the anchor in the documentation
(``docs/concepts.qmd`` or ``docs/output-attributes.qmd``). It is used for:

- the Processing parameters of the bulk tools (``apply_parameter_help``),
- the ``shortHelpString`` of the algorithms (``concept_links_html``),
- the tooltips of the FeatureAligner dock and its settings dialog
  (``apply_tooltips``).

Keep the English anchors stable: they are linked from the UI. Texts are plain English and
translated with ``QCoreApplication.translate`` (context ``BrdrqHelp``), at the moment they
are requested.
"""

from qgis.PyQt.QtCore import QCoreApplication

DOCS_BASE_URL = "https://onroerenderfgoed.github.io/brdrQ/"
TRANSLATION_CONTEXT = "BrdrqHelp"

# concept key -> (short text, docs target "<page>.html#<anchor>" or None when there is no
# page that explains it)
GLOSSARY = {
    "thematic_layer": (
        "The layer with the features you want to align. Every feature needs a unique ID.",
        "concepts.html#thematic-and-reference-layer",
    ),
    "thematic_id": (
        "Field with a unique value for every feature of the thematic layer. "
        "The results are linked to the original features with this ID.",
        "concepts.html#thematic-and-reference-layer",
    ),
    "reference": (
        "The data to align to: a downloaded reference source (GRB, OSM, ...) or a layer "
        "of your own project (LOCREF).",
        "concepts.html#reference-sources",
    ),
    "reference_sources": (
        "Tick the reference sources that should be offered in the reference list of the "
        "FeatureAligner and Autocorrectborders. A source that is switched off is only "
        "hidden: models and scripts that use it keep working.",
        "concepts.html#reference-sources",
    ),
    "reference_sources_manage": (
        "Open the brdrQ Settings (tab Reference sources) to choose which sources are "
        "offered and to save WFS layers as references.",
        "concepts.html#reference-sources",
    ),
    "reference_layer": (
        "Only used with LOCREF: the layer in your project to align to.",
        "concepts.html#reference-sources",
    ),
    "reference_id": (
        "Only used with LOCREF: field with a unique value for every feature of the "
        "reference layer.",
        "concepts.html#reference-sources",
    ),
    "relevant_distance": (
        "The largest distance (in meters) over which a border may be moved. Differences "
        "within this distance are seen as drawing inaccuracy and are moved onto the "
        "reference; larger differences are kept.",
        "concepts.html#relevant-distance",
    ),
    "max_relevant_distance": (
        "The largest relevant distance (in meters) that is calculated and that you can "
        "choose with the slider. A larger distance can repair larger inaccuracies, but "
        "can also pull a border to the wrong reference border.",
        "concepts.html#relevant-distance",
    ),
    "predictions": (
        "Calculate the result for a range of relevant distances (0 up to the relevant "
        "distance) and keep the stable results. Gives better results for difficult "
        "features, but takes longer.",
        "concepts.html#predictions-and-evaluation",
    ),
    "prediction_strategy": (
        "Which predictions end up in the output: all of them, only the best one, or the "
        "original geometry when there is doubt. Only used with predictions.",
        "concepts.html#predictions-and-evaluation",
    ),
    "full_reference_strategy": (
        "How much preference is given to predictions that consist of whole reference "
        "polygons (a clean result): only those, prefer them, or no preference.",
        "concepts.html#predictions-and-evaluation",
    ),
    "open_domain": (
        "What happens with the parts of a feature that are not covered by any reference "
        "polygon (for example a street or a river): remove them, keep them as they are, "
        "or snap their borders to the reference.",
        "concepts.html#open-domain",
    ),
    "processor": (
        "The calculation method. Leave it on the default (AlignerGeometryProcessor) "
        "unless you have a specific reason to choose another one.",
        "concepts.html#processor",
    ),
    "snap_strategy": (
        "Used by the snap processor: whether a border may snap anywhere on a reference "
        "border or should prefer the reference vertices.",
        "concepts.html#processor",
    ),
    "threshold_overlap": (
        "Fallback rule (in %): when it cannot be decided from the distances whether a "
        "reference polygon belongs to your feature, it is included when at least this "
        "percentage of it is covered by your feature.",
        "concepts.html#processor",
    ),
    "review_percentage": (
        "Results that changed more than this percentage of the original area get the "
        "state to_review in the CORRECTION layer, so you can check them.",
        "concepts.html#results-and-workflow-status",
    ),
    "work_folder": (
        "Folder where the output GeoPackages are written. Leave empty to use the "
        "default folder.",
        "concepts.html#output-location",
    ),
    "output_layers": (
        "RESULT is the aligned layer, DIFF shows what changed (DIFF_PLUS added, "
        "DIFF_MIN removed), CORRECTION is a copy of your layer with the workflow state "
        "(brdrq_state) to review and copy back.",
        "output-attributes.html#fields-per-layer",
    ),
    "correction_layer": (
        "A copy of the thematic layer with the field brdrq_state for review workflows. "
        "Disable it when you only need RESULT and DIFF.",
        "concepts.html#results-and-workflow-status",
    ),
    "load_output_layers": (
        "Add the created layers to the project. Disable it when the tool is a step in a "
        "model; the outputs are still returned to the model. The files are still written "
        "to the work folder.",
        "concepts.html#output-files-on-disk",
    ),
    "not_changed_layer": (
        "An extra layer with the features that did not change (brdrq_state = "
        "not_changed), with their original attributes and geometry.",
        "concepts.html#results-and-workflow-status",
    ),
    "metadata": (
        "Add the field brdr_metadata (the settings and the result of the alignment as "
        "JSON) to the output, so the alignment can be traced and compared later.",
        "concepts.html#metadata-brdr_metadata",
    ),
    "metadata_field": (
        "Field of the thematic layer that holds brdr_metadata of an earlier alignment "
        "(brdr_observations: only the changes since that date are checked).",
        "concepts.html#metadata-brdr_metadata",
    ),
    "attributes": (
        "Add the brdr_* fields (area, change, stability, evaluation, ...) to the output.",
        "output-attributes.html#fields-per-layer",
    ),
    "process_in_batches": (
        "Process the features in batches, with progress between batches and a possible "
        "cancel. Disable it to process everything in one call.",
        "concepts.html#predictions-and-evaluation",
    ),
    "intermediate_layers": (
        "Show intermediate processing results, when the chosen processor provides them. "
        "Useful to understand a result, slower for large layers.",
        "concepts.html#processor",
    ),
    "log_info": (
        "Write the extra log messages of brdr to the log.",
        "concepts.html#results-and-workflow-status",
    ),
    "state_fields": (
        "brdrq_state is the workflow status of a feature in the CORRECTION layer "
        "(for example auto_updated, to_review, not_changed, manual_updated).",
        "concepts.html#results-and-workflow-status",
    ),
    "copy_original": (
        "The layer whose geometries are replaced. The changes are made in its edit "
        "buffer: review and save, or undo with Ctrl+Z.",
        "concepts.html#results-and-workflow-status",
    ),
    "copy_correction": (
        "The CORRECTION layer made by a brdrQ tool, with the aligned geometries and the "
        "field brdrq_state.",
        "concepts.html#results-and-workflow-status",
    ),
    "copy_states": (
        "Only features with one of these brdrq_state values are copied. All other "
        "features of the original layer stay unchanged.",
        "concepts.html#results-and-workflow-status",
    ),
    # brdrQ Settings, tab Reference sources: user WFS references
    "wfs_layer": (
        "A WFS layer of the project that you want to use as a reference. Add one via "
        "Layer > Add Layer > Add WFS Layer.",
        "concepts.html#reference-sources",
    ),
    "wfs_id": (
        "Field with a unique value for every feature of the WFS layer.",
        "concepts.html#reference-sources",
    ),
    "wfs_name": (
        "Name under which the WFS layer appears in the list of reference sources.",
        "concepts.html#reference-sources",
    ),
    "wfs_save": (
        "Save the chosen WFS layer as a reference source, so you can choose it in the "
        "list of references.",
        "concepts.html#reference-sources",
    ),
    "wfs_remove": (
        "Remove the saved WFS reference that is selected in the list above.",
        "concepts.html#reference-sources",
    ),
    "settings_ok": ("Use these settings for the FeatureAligner.", None),
    "settings_cancel": ("Close the window without changing the settings.", None),
    # FeatureAligner dock
    "dock_layer": (
        "The thematic layer with the features to align.",
        "concepts.html#thematic-and-reference-layer",
    ),
    "dock_features": (
        "List of the features of the layer. Choose one to calculate its predictions.",
        "concepts.html#predictions-and-evaluation",
    ),
    "dock_predictions": (
        "Predictions for the selected feature: results that stay the same over a range "
        "of relevant distances. Choose one to preview it on the map.",
        "concepts.html#predictions-and-evaluation",
    ),
    "dock_slider": (
        "Relevant distance (in meters) used for the preview of the selected feature. "
        "Move it to see how the result changes.",
        "concepts.html#relevant-distance",
    ),
    "dock_reference": (
        "The reference source the features are aligned to. Click to change it in the "
        "settings; the maximal relevant distance limits how far borders may move.",
        "concepts.html#reference-sources",
    ),
    "dock_settings": (
        "Choose the reference source and the alignment settings (relevant distance, "
        "strategies, processor).",
        "concepts.html#reference-sources",
    ),
    "dock_save": (
        "Write the previewed geometry to this feature. This changes your layer: the "
        "change is saved directly to the data source and cannot be undone with Ctrl+Z. "
        "Use Restore original to go back.",
        "concepts.html#results-and-workflow-status",
    ),
    "dock_reset": (
        "Put back the original geometry of this feature and set its state to to_update. "
        "Works for features of this layer; the original is kept in the field "
        "brdrq_original_wkt.",
        "concepts.html#results-and-workflow-status",
    ),
    "dock_state_filter": (
        "Show only the features with a given workflow state (brdrq_state) of a CORRECTION "
        "layer, for example the ones to review.",
        "concepts.html#results-and-workflow-status",
    ),
}

# Processing parameter name -> concept key
PARAMETER_CONCEPTS = {
    "INPUT_THEMATIC": "thematic_layer",
    "COMBOBOX_ID_THEME": "thematic_id",
    "ENUM_REFERENCE": "reference",
    "INPUT_REFERENCE": "reference_layer",
    "COMBOBOX_ID_REFERENCE": "reference_id",
    "RELEVANT_DISTANCE": "relevant_distance",
    "PREDICTIONS": "predictions",
    "PREDICTION_STRATEGY": "prediction_strategy",
    "FULL_REFERENCE_STRATEGY": "full_reference_strategy",
    "ENUM_PROCESSOR": "processor",
    "ENUM_OD_STRATEGY": "open_domain",
    "ENUM_SNAP_STRATEGY": "snap_strategy",
    "THRESHOLD_OVERLAP_PERCENTAGE": "threshold_overlap",
    "METADATA_FIELD": "metadata_field",
    "WORK_FOLDER": "work_folder",
    "REVIEW_PERCENTAGE": "review_percentage",
    "PROCESS_IN_BATCHES": "process_in_batches",
    "GENERATE_CORRECTION_LAYER": "correction_layer",
    "LOAD_OUTPUT_LAYERS": "load_output_layers",
    "ADD_METADATA": "metadata",
    "ADD_ATTRIBUTES": "attributes",
    "SHOW_INTERMEDIATE_LAYERS": "intermediate_layers",
    "LOG_INFO": "log_info",
    "GENERATE_NOT_CHANGED_LAYER": "not_changed_layer",
    "INPUT_ORIGINAL": "copy_original",
    "ID_FIELD": "thematic_id",
    "INPUT_CORRECTION": "copy_correction",
    "STATES": "copy_states",
}

# FeatureAligner settings dialog: widget object name -> concept key
SETTINGS_DIALOG_CONCEPTS = {
    "comboBox_referencelayer": "reference",
    "mMapLayerComboBox_reference": "reference_layer",
    "mFieldComboBox_reference": "reference_id",
    "comboBox_odstrategy": "open_domain",
    "spinBox_max_relevant_distance": "max_relevant_distance",
    "comboBox_fullstrategy": "full_reference_strategy",
    "comboBox_processor": "processor",
    "comboBox_snapstrategy": "snap_strategy",
    "spinBox_threshold": "threshold_overlap",
    "checkBox_metadata": "metadata",
    "pushButton_manage_references": "reference_sources_manage",
}

# FeatureAligner dock: widget attribute name -> concept key (only the widgets that are
# explained with a concept; other tooltips stay in the .ui file)
DOCK_CONCEPTS = {
    "mMapLayerComboBox": "dock_layer",
    "tableFeatures": "dock_features",
    "tablePredictions": "dock_predictions",
    "horizontalSlider": "dock_slider",
    "doubleSpinBox": "dock_slider",
    "pushButton_settings": "dock_settings",
    "label_referencelayer": "dock_reference",
    "pushButton_save": "dock_save",
    "pushButton_reset": "dock_reset",
    "comboBox_selectfeatures": "dock_state_filter",
}


def tr(text):
    return QCoreApplication.translate(TRANSLATION_CONTEXT, text)


def concept_keys():
    return tuple(GLOSSARY)


def concept_text(key):
    """Translated short text of a concept."""
    return tr(GLOSSARY[key][0])


def docs_target(key):
    """Docs target of a concept: ``<page>.html#<anchor>``."""
    return GLOSSARY[key][1]


def docs_url(key):
    target = docs_target(key)
    return DOCS_BASE_URL + target if target else None


def _link_html(url, label=None):
    return "<a href='{0}'>{1}</a>".format(url, label or tr("More in the documentation"))


def help_html(key):
    """Help text of a concept with a link to the documentation (for ``setHelp``)."""
    url = docs_url(key)
    if url is None:
        return concept_text(key)
    return "{0}<br>{1}".format(concept_text(key), _link_html(url))


def tooltip_html(key):
    """Rich-text tooltip of a concept. Qt only renders rich text when it starts with a tag."""
    target = docs_target(key)
    if target is None:
        return "<p style='white-space:normal'>{0}</p>".format(concept_text(key))
    return "<p style='white-space:normal'>{0}<br><i>{1}: {2}</i></p>".format(
        concept_text(key), tr("More in the documentation"), target
    )


def concept_links_html(keys):
    """``<ul>`` with links to the documentation, for the ``shortHelpString``."""
    items = []
    for key in keys:
        items.append("<li>{0}</li>".format(_link_html(docs_url(key), _concept_title(key))))
    return "<ul>{0}</ul>".format("".join(items))


def _concept_title(key):
    return tr(CONCEPT_TITLES.get(key, key))


CONCEPT_TITLES = {
    "relevant_distance": "Relevant distance",
    "reference": "Reference sources",
    "open_domain": "Open domain",
    "processor": "Processor",
    "predictions": "Predictions and evaluation",
    "output_layers": "Output layers and fields",
    "state_fields": "Results and workflow status",
    "metadata": "Metadata (brdr_metadata)",
}


def apply_parameter_help(algorithm):
    """Set a help text on every parameter of ``algorithm`` that has a glossary concept.

    A help text that was set already (the explanation of the boolean parameters) is kept
    and gets the link to the documentation added.
    """
    for parameter in algorithm.parameterDefinitions():
        key = PARAMETER_CONCEPTS.get(parameter.name())
        if key is None:
            continue
        existing = parameter.help()
        if existing:
            parameter.setHelp(
                "{0}<br>{1}".format(existing, _link_html(docs_url(key)))
            )
        else:
            parameter.setHelp(help_html(key))


def apply_tooltips(owner, mapping, only_empty=True):
    """Set the tooltip of the widgets ``owner.<name>`` that are listed in ``mapping``.

    Returns the names of the widgets that were set. With ``only_empty`` a tooltip that
    exists already (from the .ui file) is not replaced.
    """
    done = []
    for name, key in mapping.items():
        widget = getattr(owner, name, None)
        if widget is None:
            continue
        if only_empty and widget.toolTip():
            continue
        widget.setToolTip(tooltip_html(key))
        done.append(name)
    return done
