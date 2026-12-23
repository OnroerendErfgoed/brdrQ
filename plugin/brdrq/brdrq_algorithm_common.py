import json
import re
import threading
import time
from collections import Counter
from pathlib import Path

from brdr.aligner import Aligner, AlignerResult
from brdr.configs import AlignerConfig, ProcessorConfig
from brdr.constants import (
    EVALUATION_FIELD_NAME,
    ID_THEME_FIELD_NAME,
    LAST_VERSION_DATE,
    OBSERVATION_FIELD_NAME,
)
from brdr.enums import Evaluation, PredictionStrategy
from qgis.core import (
    QgsProcessing,
    QgsProcessingFeatureSourceDefinition,
    QgsProcessingOutputVectorLayer,
    QgsProcessingParameterBoolean,
    QgsProcessingParameterDefinition,
    QgsProcessingParameterEnum,
    QgsProcessingParameterFeatureSource,
    QgsProcessingParameterField,
    QgsProcessingParameterFile,
    QgsProcessingParameterNumber,
    QgsProject,
)


class _SafeLogFeedback:
    """
    Guard logging into QGIS Processing feedback so verbose third-party logs
    cannot flood the rich-text widget and destabilize the dialog.
    """

    def __init__(self, feedback, max_messages=250, min_interval_seconds=0.01):
        self._feedback = feedback
        self._max_messages = max_messages
        self._min_interval_seconds = min_interval_seconds
        self._message_count = 0
        self._last_emit = 0.0
        self._suppressed_notice_sent = False
        self._lock = threading.Lock()

    def pushInfo(self, text):
        now = time.monotonic()
        with self._lock:
            self._message_count += 1

            if self._message_count > self._max_messages:
                if not self._suppressed_notice_sent:
                    self._suppressed_notice_sent = True
                    self._feedback.pushInfo(
                        f"Extra log output suppressed after {self._max_messages} messages."
                    )
                return

            if (now - self._last_emit) < self._min_interval_seconds:
                return

            self._last_emit = now
            self._feedback.pushInfo(str(text))


class _FileLogFeedback:
    """
    Feedback adapter that writes verbose brdr logs to a file in the workfolder,
    avoiding flooding the Processing dialog text widget.
    """

    def __init__(self, workfolder, filename="brdr_show_log_info.log"):
        self._lock = threading.Lock()
        folder = Path(workfolder) if workfolder else Path(".")
        folder.mkdir(parents=True, exist_ok=True)
        self.log_path = folder / filename

    def pushInfo(self, text):
        line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} | {str(text)}\n"
        with self._lock:
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(line)


def is_null_value(value):
    """True for None and for QGIS NULL attribute values (QVariant NULL)."""
    if value is None:
        return True
    is_null = getattr(value, "isNull", None)
    if callable(is_null):
        try:
            return bool(is_null())
        except TypeError:
            return False
    return False


class IdChecker:
    """Collects empty and duplicate identifiers while features are read."""

    def __init__(self, fieldname, max_examples=10):
        self.fieldname = fieldname
        self.max_examples = max_examples
        self._seen = set()
        self.duplicates = []
        self.null_count = 0

    def add(self, value):
        """Register an id; returns False when the id is empty or already seen."""
        if is_null_value(value) or str(value).strip() == "":
            self.null_count += 1
            return False
        if value in self._seen:
            if value not in self.duplicates:
                self.duplicates.append(value)
            return False
        self._seen.add(value)
        return True

    def problems(self):
        messages = []
        if self.null_count:
            messages.append(f"{self.null_count} feature(s) have an empty value")
        if self.duplicates:
            examples = ", ".join(str(v) for v in self.duplicates[: self.max_examples])
            if len(self.duplicates) > self.max_examples:
                examples += ", ..."
            messages.append(
                f"{len(self.duplicates)} value(s) are used more than once ({examples})"
            )
        return messages

    def raise_if_invalid(self, layer_description="thematic layer"):
        from qgis.core import QgsProcessingException

        messages = self.problems()
        if messages:
            raise QgsProcessingException(
                f"The ID field '{self.fieldname}' of the {layer_description} must "
                f"contain a unique, non-empty value for every feature: "
                + "; ".join(messages)
                + ". Choose another ID field (for example the fid) or fix the data."
            )


def get_log_feedback(show_log_info, feedback, workfolder=None):
    if not show_log_info:
        return None
    if workfolder:
        return _FileLogFeedback(workfolder=workfolder)
    return _SafeLogFeedback(feedback)


# Kinds of brdr warnings that are summarised for the user [#364]: (key, regex of
# the message, summary of the kind). brdr sends warnings and info messages to the
# feedback object through the same method (`pushInfo`), so a warning can only be
# recognised by its text.
BRDR_WARNING_KINDS = (
    (
        "zm_dropped",
        re.compile(r"\bvalues dropped during\b"),
        "brdr dropped Z/M values (brdr works in 2D)",
    ),
    (
        "repaired",
        re.compile(r"^Feature .* during .*: repaired "),
        "brdr repaired invalid geometries",
    ),
    (
        "invalid_geometry",
        re.compile(r"^Invalid geometry for feature"),
        "brdr could not read some geometries",
    ),
    (
        "processing_error",
        re.compile(r"^error for thematic id"),
        "brdr could not process some features",
    ),
    (
        "no_predictions",
        re.compile(r"^(No predictions for thematic element|Number of computed diffs)"),
        "brdr could not compute predictions for some features",
    ),
)


def classify_brdr_warning(text):
    """The key of the warning kind of a brdr message, or None for other messages."""
    for key, pattern, _summary in BRDR_WARNING_KINDS:
        if pattern.search(text):
            return key
    return None


class BrdrWarningCollector:
    """
    Feedback object for brdr that collects its warnings (e.g. Z/M values dropped
    while loading) so they can be shown as one aggregated warning per kind [#364].

    Other messages are forwarded to `sink` (the optional extra brdr log of the
    `LOG_INFO` parameter) and are dropped without a sink; warnings are forwarded
    to the sink as well, so that log stays complete.
    """

    def __init__(self, sink=None, max_examples=3):
        self._sink = sink
        self._max_examples = max_examples
        self._lock = threading.Lock()
        self._counts = {}
        self._examples = {}

    def pushInfo(self, text):
        text = str(text)
        key = classify_brdr_warning(text)
        if key is not None:
            self._add(key, text)
        if self._sink is not None:
            self._sink.pushInfo(text)

    def pushWarning(self, text):
        text = str(text)
        self._add(classify_brdr_warning(text) or "other", text)
        if self._sink is not None:
            self._sink.pushInfo(text)

    def _add(self, key, text):
        with self._lock:
            self._counts[key] = self._counts.get(key, 0) + 1
            examples = self._examples.setdefault(key, [])
            if text not in examples and len(examples) < self._max_examples:
                examples.append(text)

    def summary_messages(self):
        """One message per kind of warning, with the number of warnings."""
        summaries = {key: summary for key, _p, summary in BRDR_WARNING_KINDS}
        summaries["other"] = "brdr reported warnings"
        with self._lock:
            kinds = list(self._counts)
            counts = dict(self._counts)
            examples = {key: list(values) for key, values in self._examples.items()}
        messages = []
        for key in sorted(kinds, key=lambda k: list(summaries).index(k)):
            n = counts[key]
            shown = " | ".join(examples[key])
            more = n - len(examples[key])
            suffix = f" (+{more} more)" if more > 0 else ""
            messages.append(f"{summaries[key]}: {n} message(s). {shown}{suffix}")
        return messages

    def emit(self, feedback):
        """Push the aggregated warnings to a Processing feedback, once."""
        messages = self.summary_messages()
        with self._lock:
            self._counts.clear()
            self._examples.clear()
        for message in messages:
            feedback.pushWarning(message)
        return messages


def build_processor(
    processor_enum,
    od_strategy,
    snap_strategy,
    multi_as_single_modus,
    correction_distance,
    threshold_overlap_percentage,
    get_processor_by_id_fn,
):
    processor_config = ProcessorConfig()
    processor_config.od_strategy = od_strategy
    processor_config.snap_strategy = snap_strategy
    processor_config.multi_as_single_modus = multi_as_single_modus
    processor_config.correction_distance = correction_distance
    processor_config.threshold_overlap_percentage = threshold_overlap_percentage
    return get_processor_by_id_fn(
        processor_id=processor_enum.value, config=processor_config
    )


# Passed as AlignerConfig.max_workers. None: brdr chooses itself and computes
# the relevant distances of a feature in parallel threads. -1: sequential.
# brdr 0.18.0/0.18.1 shared geometries between those threads, which crashed
# QGIS (access violation in compare_to_reference); fixed in brdr 0.19.0.
# Set to -1 to fall back to sequential processing.
BRDR_MAX_WORKERS = None

# Bulk runs (Autocorrectborders): True processes the thematic features in
# batches, one brdr call per batch. Between the calls the progress bar is
# updated, which keeps QGIS responsive and lets the user cancel. False makes
# one brdr call for all features (as brdrQ 1.0.0): no progress until the end,
# no cancel, but no per-call overhead and the widest use of brdr's threads.
PROCESS_IN_BATCHES = False
# Features per brdr call when PROCESS_IN_BATCHES is True.
BATCH_SIZE_PREDICTIONS = 5
BATCH_SIZE_SINGLE = 50


def run_in_batches(
    run_batch, thematic_ids, feedback, batch_size, process_in_batches=None
):
    """
    Run an aligner call (`run_batch(ids)` returning an AlignerResult) per batch
    of thematic ids and merge the results. Reports progress and stops when the
    user cancels. With PROCESS_IN_BATCHES off: one call, `run_batch(None)`.

    Only the batch's own ids are kept from each result: brdr's evaluate()
    also returns every other loaded feature (original geometry, marked
    NOT_EVALUATED), which would overwrite the results of earlier batches.
    """
    from qgis.core import QgsProcessingException

    if process_in_batches is None:
        process_in_batches = PROCESS_IN_BATCHES
    if not process_in_batches:
        # One call for all features; thematic_ids=None is brdr's "all".
        return run_batch(None)

    ids = list(thematic_ids)
    total = len(ids)
    merged = {}
    for start in range(0, total, batch_size):
        if feedback is not None and feedback.isCanceled():
            raise QgsProcessingException("Processing cancelled by the user.")
        batch = ids[start:start + batch_size]
        batch_results = run_batch(batch).results
        merged.update(
            {tid: batch_results[tid] for tid in batch if tid in batch_results}
        )
        if feedback is not None and total:
            feedback.setProgress(100.0 * (start + len(batch)) / total)
    return AlignerResult(merged)


# Result geometries that brdrQ turns into layers. The first four are always
# exported; the intermediate ones only when the processor provided them.
MAIN_RESULT_GEOMETRIES = (
    "result",
    "result_diff",
    "result_diff_plus",
    "result_diff_min",
)
INTERMEDIATE_RESULT_GEOMETRIES = (
    "result_relevant_intersection",
    "result_relevant_diff",
)


def results_to_geojson(
    aligner_result,
    aligner,
    result_type,
    add_metadata=False,
    add_original_attributes=False,
):
    """
    One GeoJSON FeatureCollection per result geometry, with brdr's
    `AlignerResult.to_geojson` (brdr caches the export, so asking for several
    geometries costs one export).

    Returns {} when there are no results. Intermediate geometries are only
    included when they have features.
    """
    def export(geometry):
        return aligner_result.to_geojson(
            aligner,
            result_type=result_type,
            geometry=geometry,
            include_metadata=add_metadata,
            add_original_attributes=add_original_attributes,
        )

    if not aligner_result.results:
        return {}
    fcs = {name: export(name) for name in MAIN_RESULT_GEOMETRIES}
    if not fcs["result"].get("features"):
        return {}
    for name in INTERMEDIATE_RESULT_GEOMETRIES:
        fc = export(name)
        if fc.get("features"):
            fcs[name] = fc
    return fcs


def build_aligner(
    feedback,
    crs,
    processor,
    log_metadata,
    add_observations,
):
    aligner_config = AlignerConfig()
    aligner_config.log_metadata = log_metadata
    aligner_config.add_observations = add_observations
    aligner_config.max_workers = BRDR_MAX_WORKERS
    return Aligner(
        feedback=feedback,
        crs=crs,
        processor=processor,
        config=aligner_config,
    )


def prediction_distances(max_distance, step_cm=10):
    """Relevant distances (m) from 0 up to and including max_distance."""
    max_cm = int(round(float(max_distance) * 100))
    distances = [cm / 100 for cm in range(0, max_cm + 1, step_cm)]
    if not distances or distances[-1] < max_cm / 100:
        distances.append(max_cm / 100)
    return distances


def validate_relevant_distance(relevant_distance):
    from qgis.core import QgsProcessingException

    if relevant_distance is None or float(relevant_distance) < 0:
        raise QgsProcessingException(
            "Please provide a RELEVANT DISTANCE of 0 meter or more."
        )


def get_prediction_strategy_options(prediction_strategy):
    if prediction_strategy == PredictionStrategy.BEST:
        return 1, True
    if prediction_strategy == PredictionStrategy.ALL:
        return -1, False
    if prediction_strategy == PredictionStrategy.ORIGINAL:
        return 1, False
    raise Exception("Unknown PREDICTION_STRATEGY")


def resolve_thematic_layer_and_crs(
    algorithm,
    default_theme_layer,
    parameters,
    input_thematic,
    context,
):
    if isinstance(default_theme_layer, QgsProcessingFeatureSourceDefinition):
        layer_thematic = default_theme_layer
        crs = (
            QgsProject.instance()
            .mapLayer(default_theme_layer.toVariant()["source"]["val"])
            .sourceCrs()
            .authid()
        )
    else:
        layer_thematic = algorithm.parameterAsVectorLayer(
            parameters, input_thematic, context
        )
        crs = layer_thematic.sourceCrs().authid()
    return layer_thematic, crs


class SettingSpec:
    """
    One algorithm setting, described once:
    attr: attribute on the algorithm instance (e.g. 'default_relevant_distance')
    param: processing parameter name (e.g. 'RELEVANT_DISTANCE')
    key: key under which the value is saved in the project/QGIS settings
    default: built-in default value
    cast: optional function applied to a saved value when it is read
    global_only: saved only in the QGIS user settings, not in the project
    """

    __slots__ = ("attr", "param", "key", "default", "cast", "global_only")

    def __init__(self, attr, param, key, default, cast=None, global_only=False):
        self.attr = attr
        self.param = param
        self.key = key
        self.default = default
        self.cast = cast
        self.global_only = global_only


def load_settings(instance, prefix, specs, read_setting_fn):
    """Set built-in defaults, then overwrite them with saved settings."""
    instance.params_default_dict = {spec.param: spec.default for spec in specs}
    for spec in specs:
        value = read_setting_fn(
            prefix,
            spec.key,
            spec.default,
            scope="global" if spec.global_only else "auto",
        )
        if spec.cast is not None and value is not None:
            try:
                value = spec.cast(value)
            except (TypeError, ValueError):
                value = spec.default
        setattr(instance, spec.attr, value)


def save_settings(instance, prefix, specs, write_setting_fn):
    for spec in specs:
        write_setting_fn(
            prefix,
            spec.key,
            getattr(instance, spec.attr),
            scope="global" if spec.global_only else "both",
        )


def describe_advanced_values(algorithm, specs):
    """The values a run uses for the advanced and expert parameters, as text.

    Those parameters sit under "Advanced Parameters", so a user may never have
    looked at them; the run log lists what was actually used (the value passed
    in, else the saved or built-in default). Enums show their option name.
    """
    parts = []
    for spec in specs:
        definition = algorithm.parameterDefinition(spec.param)
        if definition is None or not (
            definition.flags() & QgsProcessingParameterDefinition.Flag.FlagAdvanced
        ):
            continue
        value = getattr(algorithm, spec.attr)
        if isinstance(definition, QgsProcessingParameterEnum):
            try:
                value = definition.options()[int(value)]
            except (TypeError, ValueError, IndexError):
                pass
        parts.append(f"{spec.param}={value}")
    return ", ".join(parts)


def assign_parameters(instance, parameters, specs):
    """Copy the values of a run's parameters onto the instance attributes."""
    for spec in specs:
        if spec.param in parameters:
            setattr(instance, spec.attr, parameters[spec.param])






def sanitize_enum_defaults(instance, enum_spec):
    """
    Reset saved enum indices that no longer fit their option list (e.g. after
    an update that changed the options) to the built-in default.
    enum_spec: iterable of tuples (attribute_name, default_key, options)
    """
    for attr_name, default_key, options in enum_spec:
        value = getattr(instance, attr_name)
        try:
            index = int(value)
        except (TypeError, ValueError):
            index = -1
        if not 0 <= index < len(options):
            index = instance.params_default_dict[default_key]
        setattr(instance, attr_name, index)






# Parameter levels (issue #373). BASIC parameters are shown in the main part of
# the dialog. ADVANCED parameters are flagged advanced, so QGIS collapses them
# under "Advanced Parameters". EXPERT parameters are advanced too, but declared
# last (debug / performance switches).
#
# They are never flagged hidden, not even in the Simple UI level: a hidden
# parameter is not part of the Model Designer step dialog, so editing a model
# step there would drop the stored value of every hidden parameter (spike of
# #373, see the pull request).
LEVEL_BASIC = "basic"
LEVEL_ADVANCED = "advanced"
LEVEL_EXPERT = "expert"
PARAMETER_LEVELS = (LEVEL_BASIC, LEVEL_ADVANCED, LEVEL_EXPERT)


def _add_parameter(algorithm, parameter, advanced=False, level=None):
    """Add a parameter. ``level`` wins over the older ``advanced`` flag."""
    if level is None:
        level = LEVEL_ADVANCED if advanced else LEVEL_BASIC
    if level not in PARAMETER_LEVELS:
        raise ValueError(f"Unknown parameter level: {level!r}")
    flags = parameter.flags()
    if level != LEVEL_BASIC:
        flags = flags | QgsProcessingParameterDefinition.Flag.FlagAdvanced
    parameter.setFlags(flags)
    algorithm.addParameter(parameter)


def add_feature_source_parameter(
    algorithm,
    name,
    description,
    geometry_types,
    default_value,
    optional=False,
    advanced=False,
    level=None,
):
    parameter = QgsProcessingParameterFeatureSource(
        name,
        description,
        geometry_types,
        defaultValue=default_value,
        optional=optional,
    )
    _add_parameter(algorithm, parameter, advanced=advanced, level=level)


def add_field_parameter(
    algorithm,
    name,
    description,
    default_value,
    parent_layer_parameter_name,
    optional=False,
    advanced=False,
    level=None,
):
    parameter = QgsProcessingParameterField(
        name,
        description,
        defaultValue=default_value,
        parentLayerParameterName=parent_layer_parameter_name,
        optional=optional,
    )
    _add_parameter(algorithm, parameter, advanced=advanced, level=level)


def reference_widget_wrapper_metadata():
    """Parameter metadata that selects the dialog widget of the reference choice (it shows
    only the sources enabled in the brdrQ Settings). Processing imports the module when a
    dialog is built, so headless use never loads `processing.gui`."""
    return {
        "widget_wrapper": {
            "class": f"{__package__}.brdrq_reference_widget.ReferenceEnumWidgetWrapper"
        }
    }


def add_enum_parameter(
    algorithm,
    name,
    description,
    options,
    default_value,
    advanced=False,
    level=None,
    metadata=None,
):
    parameter = QgsProcessingParameterEnum(
        name,
        description,
        options=options,
        defaultValue=default_value,
    )
    if metadata:
        parameter.setMetadata(metadata)
    _add_parameter(algorithm, parameter, advanced=advanced, level=level)


def add_number_parameter(
    algorithm,
    name,
    description,
    number_type,
    default_value,
    optional=False,
    min_value=None,
    max_value=None,
    advanced=False,
    level=None,
):
    kwargs = {
        "type": number_type,
        "defaultValue": default_value,
        "optional": optional,
    }
    if min_value is not None:
        kwargs["minValue"] = min_value
    if max_value is not None:
        kwargs["maxValue"] = max_value
    parameter = QgsProcessingParameterNumber(name, description, **kwargs)
    _add_parameter(algorithm, parameter, advanced=advanced, level=level)


def add_file_parameter(
    algorithm,
    name,
    description,
    behavior,
    default_value,
    optional=True,
    advanced=False,
    level=None,
):
    parameter = QgsProcessingParameterFile(
        name,
        description,
        behavior=behavior,
        defaultValue=default_value,
        optional=optional,
    )
    _add_parameter(algorithm, parameter, advanced=advanced, level=level)


def add_boolean_parameter(
    algorithm,
    name,
    description,
    default_value,
    advanced=False,
    level=None,
    help_text=None,
):
    # A boolean is shown as a checkbox, whose text does not render HTML: keep
    # the description plain and put the explanation in the tooltip.
    parameter = QgsProcessingParameterBoolean(
        name,
        description,
        defaultValue=default_value,
    )
    if help_text:
        parameter.setHelp(help_text)
    _add_parameter(algorithm, parameter, advanced=advanced, level=level)


def add_standard_result_outputs(
    algorithm,
    layer_result,
    layer_result_diff,
    layer_result_diff_plus,
    layer_result_diff_min,
    layer_correction,
    layer_not_changed=None,
):
    algorithm.addOutput(
        QgsProcessingOutputVectorLayer(
            "OUTPUT_RESULT",
            layer_result,
            QgsProcessing.SourceType.TypeVectorAnyGeometry,
        )
    )
    algorithm.addOutput(
        QgsProcessingOutputVectorLayer(
            "OUTPUT_RESULT_DIFF",
            layer_result_diff,
            QgsProcessing.SourceType.TypeVectorAnyGeometry,
        )
    )
    algorithm.addOutput(
        QgsProcessingOutputVectorLayer(
            "OUTPUT_RESULT_DIFF_PLUS",
            layer_result_diff_plus,
            QgsProcessing.SourceType.TypeVectorAnyGeometry,
        )
    )
    algorithm.addOutput(
        QgsProcessingOutputVectorLayer(
            "OUTPUT_RESULT_DIFF_MIN",
            layer_result_diff_min,
            QgsProcessing.SourceType.TypeVectorAnyGeometry,
        )
    )
    algorithm.addOutput(
        QgsProcessingOutputVectorLayer(
            "OUTPUT_CORRECTION",
            layer_correction,
            QgsProcessing.SourceType.TypeVectorAnyGeometry,
        )
    )
    if layer_not_changed:
        algorithm.addOutput(
            QgsProcessingOutputVectorLayer(
                "OUTPUT_NOT_CHANGED",
                layer_not_changed,
                QgsProcessing.SourceType.TypeVectorAnyGeometry,
            )
        )


def processing_output_value(layer, load_output_layers):
    if layer is None or load_output_layers:
        return layer
    if hasattr(layer, "source"):
        return layer.source()
    return layer


def summarize_update_result(featurecollection, id_fieldname=ID_THEME_FIELD_NAME):
    """Count the features of a GRB update result by what happened to them.

    ``featurecollection`` is the GeoJSON ``result`` collection that brdr's
    ``update_featurecollection_to_actual_grb`` returns. brdr (0.19, 0.20) always
    returns every thematic feature, also when nothing changed, so the
    counts come from the evaluation field:

    - ``not_affected``: no GRB change near the feature (``not_evaluated``);
    - ``no_change``: near a GRB change, but the alignment stays the same
      (``no_change``);
    - ``updated``: aligned to the actual GRB without a manual check;
    - ``to_check``: aligned or kept, but a manual check is advised
      (``to_check_*``).

    A feature with several predictions (prediction strategy ALL) is counted
    once, with its most significant evaluation.
    Returns a dict with these counts plus ``total`` and ``affected``
    (``no_change + updated + to_check``).
    """
    rank = {"not_affected": 0, "no_change": 1, "updated": 2, "to_check": 3}
    status_by_id = {}
    features = (featurecollection or {}).get("features") or []
    for index, feature in enumerate(features):
        properties = feature.get("properties") or {}
        key = properties.get(id_fieldname)
        if key is None:
            key = ("__index__", index)
        try:
            evaluation = Evaluation(properties.get(EVALUATION_FIELD_NAME))
        except ValueError:
            evaluation = None
        if evaluation == Evaluation.NOT_EVALUATED:
            status = "not_affected"
        elif evaluation == Evaluation.NO_CHANGE:
            status = "no_change"
        elif evaluation is None or evaluation.value.startswith("to_check"):
            status = "to_check"
        else:
            status = "updated"
        previous = status_by_id.get(key)
        if previous is None or rank[status] > rank[previous]:
            status_by_id[key] = status
    summary = {status: 0 for status in rank}
    for status in status_by_id.values():
        summary[status] += 1
    summary["total"] = len(status_by_id)
    summary["affected"] = (
        summary["no_change"] + summary["updated"] + summary["to_check"]
    )
    return summary


def update_summary_messages(summary):
    """Log lines for a summary of ``summarize_update_result``."""
    messages = [
        f"Features: {summary['total']} in total, "
        f"{summary['affected']} affected by GRB changes, "
        f"{summary['not_affected']} not affected."
    ]
    if summary["affected"]:
        messages.append(
            f"Affected features: {summary['updated']} updated, "
            f"{summary['to_check']} to check, "
            f"{summary['no_change']} unchanged."
        )
    if summary["updated"] == 0 and summary["to_check"] == 0:
        messages.append(
            "No changes found in the GRB reference data for the features in "
            "this period: nothing to update. The output layers contain the "
            "unchanged features."
        )
    return messages


def _has_last_version_date(value):
    """True if a brdr metadata/observation value (dict or JSON text) has a
    non-empty ``last_version_date``."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return False
    return isinstance(value, dict) and bool(value.get(LAST_VERSION_DATE))


def metadata_field_messages(aligner, field_name, statuses, layer_field_names=()):
    """Log lines about the earlier alignment in the ``field_name`` of the
    thematic data: [(level, text)] with level ``"info"`` or ``"warning"``.

    brdr ignores a value it cannot read without saying so, so the GRB Updater
    would silently align without the earlier alignment. ``statuses`` holds the
    ``read_metadata_value`` status of every feature; ``aligner`` has the
    thematic data loaded (the values that brdr will get).
    """
    features = list(aligner.thematic_data.features.values())
    total = len(features)
    counts = Counter(statuses)
    usable = with_date = 0
    check_usable = True
    descriptor = getattr(aligner, "descriptor", None)
    for feature in features:
        properties = feature.properties or {}
        if _has_last_version_date(properties.get(field_name)):
            with_date += 1
        if not check_usable:
            continue
        try:
            base = descriptor.get_base_observation(
                feature_properties=properties, metadata_field=field_name
            )
        except Exception:  # another brdr API: report only what is certain
            check_usable = False
            continue
        if base is not None:
            usable += 1

    messages = []
    if counts["repaired"]:
        messages.append((
            "info",
            f"{field_name}: {counts['repaired']} value(s) were JSON text "
            "encoded more than once or Python text; converted to JSON.",
        ))
    if counts["invalid"]:
        messages.append((
            "warning",
            f"{field_name}: {counts['invalid']} value(s) are not valid brdr "
            "metadata (no JSON, or cut off, e.g. by a Shapefile text field of "
            "254 characters). They are ignored.",
        ))
    filled = counts["ok"] + counts["repaired"]
    if check_usable and filled > usable:
        messages.append((
            "warning",
            f"{field_name}: {filled - usable} value(s) cannot be used as an "
            "earlier alignment (e.g. metadata of a brdr version before 0.15.4, "
            "or JSON that is no brdr metadata). They are ignored.",
        ))
    if check_usable and total and usable == 0:
        messages.append((
            "info" if not (counts["invalid"] or filled) else "warning",
            f"{field_name}: no earlier alignment found; the predictions are "
            "made without it.",
        ))
    if total and with_date < total and (usable or filled):
        text = (
            f"{field_name} has no {LAST_VERSION_DATE} for {total - with_date} "
            f"of {total} features, so all features are checked against the "
            "current GRB (not only those near GRB changes since their last "
            "alignment)."
        )
        if (
            OBSERVATION_FIELD_NAME in layer_field_names
            and field_name != OBSERVATION_FIELD_NAME
        ):
            text += (
                f" The field {OBSERVATION_FIELD_NAME} of your layer has it: "
                "choose it as the metadata field to use it."
            )
        messages.append(("info", text))
    return messages


def load_grb_reference_layer(
    aligner,
    grb_type,
    layer_name,
    group,
    workfolder,
    add_to_project=True,
    loader_class=None,
    partition=1000,
):
    """Download the actual GRB for the extent of the thematic data of `aligner`
    and write it as reference layer (style ``reference``, visible).

    brdr's GRB updater does not return the reference data it used, so the GRB
    is downloaded a second time, limited to the thematic extent (the loader
    only requests the extent of the thematic data plus its reference buffer) [#322].
    With `add_to_project=False` nothing is added to the QGIS project.
    `loader_class` defaults to brdr's GRBActualLoader (injectable for tests).
    """
    from .brdrq_utils import featurecollection_to_layer

    if loader_class is None:
        from brdr.be.grb.loader import GRBActualLoader as loader_class
    aligner.load_reference_data(
        loader_class(grb_type=grb_type, partition=partition, aligner=aligner)
    )
    return featurecollection_to_layer(
        layer_name,
        aligner.reference_data.to_geojson_dict(),
        "reference",
        True,
        group,
        workfolder,
        add_to_project=add_to_project,
    )
