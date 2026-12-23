import ast
import contextlib
import json
import logging
import os
import re
import uuid
from enum import Enum
from pathlib import Path

from brdr.be.grb.enums import GRBType
from brdr.constants import (
    SYMMETRICAL_AREA_CHANGE,
    SYMMETRICAL_AREA_PERCENTAGE_CHANGE,
    METADATA_FIELD_NAME,
    STABILITY,
    ID_THEME_FIELD_NAME,
    EVALUATION_FIELD_NAME,
)
from brdr.nl.enums import BRKType
from brdr.processor import (
    AlignerGeometryProcessor,
    DieussaertGeometryProcessor,
    NetworkGeometryProcessor,
    SnapGeometryProcessor,
    TopologyProcessor,
    AnchorGeometryProcessor,
    DirectedNetworkGeometryProcessor,
    DirectedAnchorGeometryProcessor,
)
from brdr.utils import (
    write_featurecollection_to_geopackage,
)
from qgis.PyQt.QtCore import QByteArray, QDate, QDateTime, QTime, QVariant
from qgis.PyQt.QtGui import QColor, QPainter
from qgis.core import Qgis, QgsMessageLog
from qgis.core import (
    QgsCategorizedSymbolRenderer,
    QgsRendererCategory,
)
from qgis.core import QgsCoordinateTransform, QgsCoordinateReferenceSystem
from qgis.core import (
    QgsLineSymbol,
    QgsMarkerSymbol,
)
from qgis.core import QgsProcessingException
from qgis.core import QgsProcessingFeatureSourceDefinition, QgsProperty
from qgis.core import QgsRasterLayer
from qgis.core import QgsRectangle
from qgis.core import NULL
from qgis.core import QgsSettings
from qgis.core import QgsVectorFileWriter, QgsProject, QgsVectorLayer
from qgis.core import QgsWkbTypes
from qgis.gui import QgsMapTool
from qgis.gui import QgsRubberBand

import datetime
from decimal import Decimal
from math import ceil

from brdr.enums import (
    OpenDomainStrategy,
    SnapStrategy,
    PredictionStrategy,
    FullReferenceStrategy,
    ProcessorID,
    Evaluation,
)
from brdr.typings import ProcessResult

from qgis.PyQt.QtCore import pyqtSignal
from qgis import processing
from qgis.core import QgsField, QgsFeatureRequest, QgsProcessing
from qgis.core import QgsProcessingParameterFolderDestination
from qgis.core import QgsGeometry
from qgis.core import (
    QgsSimpleLineSymbolLayer,
    QgsSymbol,
    QgsFillSymbol,
    QgsSingleSymbolRenderer,
    QgsMapLayer,
    QgsLayerTreeNode,
    QgsLayerTreeGroup,
)
from qgis.core import QgsStyle
from qgis.utils import iface
from shapely import from_wkb, to_wkb
from . import brdrq_config as config
from . import brdrq_reference_registry as reference_registry
from .brdrq_reference_registry import ReferenceSourceError
from .qt_compat import (
    is_return_or_enter_key,
    map_mouse_event_pos,
    map_mouse_event_xy,
    qgs_field_type_double,
    qgs_field_type_string,
)

GPKG_FILENAME = "brdrq.gpkg"


class _QgisBrdrLogHandler(logging.Handler):
    """Forward brdr warnings to QGIS instead of a possibly closed console stream."""

    def emit(self, record):
        try:
            level = (
                Qgis.MessageLevel.Critical
                if record.levelno >= logging.ERROR
                else Qgis.MessageLevel.Warning
            )
            QgsMessageLog.logMessage(self.format(record), "brdr", level)
        except Exception:
            self.handleError(record)


def _configure_brdr_logging():
    brdr_logger = logging.getLogger("BRDR")
    if any(getattr(handler, "_brdrq_qgis_handler", False) for handler in brdr_logger.handlers):
        return

    # brdr installs a StreamHandler(sys.stdout) at import time. In QGIS that
    # stream can be closed, producing logging errors from worker threads.
    for handler in list(brdr_logger.handlers):
        if isinstance(handler, logging.StreamHandler):
            brdr_logger.removeHandler(handler)
            handler.close()

    qgis_handler = _QgisBrdrLogHandler()
    qgis_handler._brdrq_qgis_handler = True
    qgis_handler.setLevel(logging.WARNING)
    qgis_handler.setFormatter(logging.Formatter("%(message)s"))
    brdr_logger.addHandler(qgis_handler)
    brdr_logger.setLevel(logging.WARNING)
    brdr_logger.propagate = False


_configure_brdr_logging()


class Processor(str, Enum):
    """
    Enum for processors that can be used in brdrQ. Values based on the IDs in brdr.
    """

    AlignerGeometryProcessor = "2024:aligner2024a"
    DieussaertGeometryProcessor = "2024:dieussaert2024a"
    SnapGeometryProcessor = "2024:snap2024a"
    NetworkGeometryProcessor = "2024:network2024a"
    TOPOLOGY = "2024:topology2024a"
    AnchorGeometryProcessor = "2026:anchor2026a"
    DirectedNetworkGeometryProcessor = "2026:directed_network2026a"
    DirectedAnchorGeometryProcessor = "2026:directed_codexanchor2026a"


class OsmType(dict, Enum):
    """
    Enum for defining the state of a (processed) feature
    """

    osm_buildings = {"building": True}
    osm_landuse = {"landuse": True}
    osm_streets = {"highway": True}


SPLITTER = ":"
PREFIX_LOCAL_LAYER = (
    "LOCREF"  # prefix for the TOC layername, when a local layer is used
)
LOCAL_REFERENCE_LAYER = (
    PREFIX_LOCAL_LAYER +
    SPLITTER +
    " define LOCAL REF LAYER and UNIQUE ID in the next 2 fields"
)

DICT_REFERENCE_OPTIONS = dict()
DICT_REFERENCE_OPTIONS[LOCAL_REFERENCE_LAYER] = PREFIX_LOCAL_LAYER

DICT_GRB_TYPES = dict()
for e in GRBType:
    try:
        DICT_GRB_TYPES[
            "BE - GRB - " + e.name + SPLITTER + " " + e.value.split(" - ")[2]
        ] = e.name

    except Exception:
        DICT_GRB_TYPES["BE - GRB - " + e.name + SPLITTER + " " + e.value] = e.name
ADPF_YEAR_COUNT = 5  # years in the "main" block (the most recent ones)
ADPF_YEARS_SETTINGS_KEY = "brdrq/adpf_years"  # last known years (offline cache)
ADPF_REQUEST_TIMEOUT = 5  # seconds
ADPF_LABEL = "BE - GRB - Administratieve fiscale percelen" + SPLITTER + " "
_ADPF_KNOWN_YEARS = []  # years of a lookup in this session (descending)
_ADPF_REMOTE_LOOKUP_DONE = False
_ADPF_PENDING_TASK = None
DICT_ADPF_VERSIONS = dict()

DICT_OSM_TYPES = dict()
for x in OsmType:
    DICT_OSM_TYPES["OSM - " + x.name] = x.value

DICT_BE_TYPES = dict()
DICT_BE_TYPES["BE - Cadastral Parcels"]="BE_CADASTRAL_PARCELS"

DICT_NL_TYPES = dict()
for e in BRKType:
    DICT_NL_TYPES["NL - BRK - " + e.value] = e.name

DICT_REFERENCE_OPTIONS.update(DICT_GRB_TYPES)
DICT_REFERENCE_OPTIONS.update(DICT_ADPF_VERSIONS)
DICT_REFERENCE_OPTIONS.update(DICT_OSM_TYPES)
DICT_REFERENCE_OPTIONS.update(DICT_BE_TYPES)
DICT_REFERENCE_OPTIONS.update(DICT_NL_TYPES)

GRB_TYPES = list(DICT_GRB_TYPES.keys())
ADPF_VERSIONS = list(DICT_ADPF_VERSIONS.keys())
OSM_TYPES = list(DICT_OSM_TYPES.keys())
BE_TYPES = list(DICT_BE_TYPES.keys())
NL_TYPES = list(DICT_NL_TYPES.keys())
ENUM_REFERENCE_OPTIONS = list(DICT_REFERENCE_OPTIONS.keys())


_BUILTIN_REFERENCE_KINDS = (
    reference_registry.KIND_LOCREF,
    reference_registry.KIND_GRB,
    reference_registry.KIND_ADPF,
    reference_registry.KIND_OSM,
    reference_registry.KIND_BE,
    reference_registry.KIND_NL,
)


def _register_builtin_reference_sources(dict_main, dict_extra):
    """(Re)register the built-in reference sources in the registry. The
    position in ENUM_REFERENCE_OPTIONS comes from the registry (frozen legacy
    block + append-only extension block), not from the order of the dicts."""
    reg = reference_registry
    reg.clear_available_sources(_BUILTIN_REFERENCE_KINDS)
    reg.register_source(
        reg.KEY_LOCREF, LOCAL_REFERENCE_LAYER, reg.KIND_LOCREF, PREFIX_LOCAL_LAYER
    )
    for label, name in DICT_GRB_TYPES.items():
        reg.register_source("grb:" + name, label, reg.KIND_GRB, name)
    for slot, (label, year) in enumerate(dict_main.items()):
        reg.register_source(f"adpf:slot{slot}", label, reg.KIND_ADPF, year)
    for label, tags in DICT_OSM_TYPES.items():
        reg.register_source("osm:" + label[len("OSM - "):], label, reg.KIND_OSM, tags)
    for label, name in DICT_BE_TYPES.items():
        reg.register_source("be:cadastral_parcels", label, reg.KIND_BE, name)
    for label, name in DICT_NL_TYPES.items():
        reg.register_source("nl:brk:" + name, label, reg.KIND_NL, name)
    # Older years: explicit-year keys, appended in the order they are first
    # seen. A year that was registered earlier keeps its index.
    years = set(dict_extra.values())
    for key in reg.registered_keys():
        if key.startswith(reg.ADPF_YEAR_KEY_PREFIX) and not reg.is_removed(key):
            years.add(int(key[len(reg.ADPF_YEAR_KEY_PREFIX):]))
    known = set(reg.registered_keys())
    ordered = sorted(
        years,
        key=lambda y: (
            reg.ADPF_YEAR_KEY_PREFIX + str(y) not in known,  # known years first
            y,
        ),
    )
    for year in ordered:
        reg.register_source(
            reg.ADPF_YEAR_KEY_PREFIX + str(year),
            ADPF_LABEL + str(year),
            reg.KIND_ADPF,
            year,
        )


def _reference_options_by_index():
    """{label: parameter} in positional order, for ENUM_REFERENCE_OPTIONS.
    Saved WFS references are FeatureAligner-only and are not offered here: their
    index stays reserved (placeholder), so the other indexes do not move."""
    by_index = {s.index: s for s in reference_registry.all_sources()}
    labels = reference_registry.positional_labels(
        unusable_kinds=(reference_registry.KIND_WFS,)
    )
    options = {}
    for index, label in enumerate(labels):
        source = by_index.get(index)
        usable = source is not None and source.kind != reference_registry.KIND_WFS
        options[label] = source.param if usable else None
    return options


def _grb_option_labels():
    """Options of the GRB Updater (index = stored value): the frozen legacy GRB
    keys in their legacy order, then GRB types that brdr added later in the
    order they were first seen (never inserted in between). A legacy type that
    the installed brdr does not know keeps its place as a placeholder."""
    reg = reference_registry
    labels = []
    legacy = [k for k in reg.LEGACY_KEYS if k.startswith("grb:")]
    for key in legacy:
        source = reg.available_source(key)
        labels.append(source.label if source else f"(not available: {key})")
    labels.extend(
        s.label
        for s in reg.all_sources()
        if s.kind == reg.KIND_GRB and s.key not in legacy
    )
    return labels


def grb_label_for_index(index):
    """GRB Updater option label for a stored index; a clear
    QgsProcessingException for an index that is not available."""
    try:
        label = GRB_TYPES[int(index)]
    except (IndexError, TypeError, ValueError):
        raise ReferenceSourceError(
            f"Reference source '#{index}' was removed or is not enabled."
        )
    if reference_registry.source_by_label(label) is None:
        raise ReferenceSourceError(
            f"Reference source '{label}' was removed or is not enabled."
        )
    return label


def get_reference_source_by_label(label):
    """The registry source behind a reference option label (also a saved WFS
    reference), or None."""
    return reference_registry.source_by_label(label)


def reference_label_for_index(index):
    """The label in ENUM_REFERENCE_OPTIONS for a stored index (model, dialog
    history, setting). A removed/unavailable source gives a clear
    QgsProcessingException instead of another source or an IndexError."""
    source = reference_registry.source_by_index(index)
    if source.kind == reference_registry.KIND_WFS:
        raise QgsProcessingException(
            f"Reference source '{source.label}' can only be used in the "
            "FeatureAligner, not in this tool."
        )
    return source.label


def reference_key_for_label(label, warn=True):
    """Stable key of a reference option label (as stored by older versions in
    the FeatureAligner setting `reference_choice`). An unknown label falls back
    to `locref`, with a warning in the QGIS log."""
    source = reference_registry.source_by_label(label)
    if source is None:
        if warn:
            _log_brdrq_warning(
                "Reference '%s' is not available any more, using the local "
                "reference layer instead.",
                label,
            )
        return reference_registry.KEY_LOCREF
    return source.key


def resolve_stored_reference_choice(stored_key, stored_label, default_label):
    """The reference option label for the stored FeatureAligner setting.

    `stored_key` (setting `reference_key`) wins. Without it the label of an
    older brdrQ (`reference_choice`) is translated to a key (unknown label:
    `locref`, with a warning). A key whose source was removed or is not
    enabled falls back to `default_label` with a warning (a Processing model
    fails instead, see `reference_label_for_index`).
    Returns (label, key); `key` is what to store from now on."""
    if stored_key:
        try:
            return reference_label_for_key(stored_key), stored_key
        except ReferenceSourceError as exc:
            _log_brdrq_warning("%s Using the default reference instead.", exc)
            return default_label, reference_key_for_label(default_label, warn=False)
    if stored_label:
        key = reference_key_for_label(stored_label)
        return reference_label_for_key(key), key
    return default_label, reference_key_for_label(default_label, warn=False)


def reference_label_for_key(key):
    """Label of an available reference source key; ReferenceSourceError when
    it was removed or is not enabled."""
    return reference_registry.source_by_key(key).label


def _fallback_adpf_years(limit=ADPF_YEAR_COUNT):
    """Static list used when nothing else is known: the last `limit` years."""
    current_year = datetime.datetime.today().year
    return [current_year - i for i in range(limit)]


def _read_cached_adpf_years():
    """The years saved by a previous session (descending), or []."""
    try:
        raw = QgsSettings().value(ADPF_YEARS_SETTINGS_KEY, "")
        return sorted(
            {int(y) for y in str(raw).split(",") if y.strip().isdigit()},
            reverse=True,
        )
    except Exception:
        return []


def _write_cached_adpf_years(years):
    with contextlib.suppress(Exception):
        QgsSettings().setValue(
            ADPF_YEARS_SETTINGS_KEY, ",".join(str(y) for y in sorted(years))
        )


def fetch_available_adpf_years(timeout=ADPF_REQUEST_TIMEOUT):
    """All years with fiscal parcels, from the service (blocking network call
    through brdr, so never call it from the GUI thread). Raises on failure or
    when the installed brdr is too old to know the function."""
    from brdr.be.grb.utils import get_available_fiscal_parcel_years

    return sorted(
        {int(y) for y in get_available_fiscal_parcel_years(request_timeout=timeout)},
        reverse=True,
    )


def get_available_adpf_years():
    """ADPF years known now, descending and at least ADPF_YEAR_COUNT long: the
    years of the last successful lookup (this or an earlier session), else
    the last ADPF_YEAR_COUNT years. Never uses the network."""
    years = list(_ADPF_KNOWN_YEARS) or _read_cached_adpf_years()
    if not years:
        return _fallback_adpf_years()
    # Pad with older years so the main block always has the same length.
    while len(years) < ADPF_YEAR_COUNT:
        years.append(years[-1] - 1)
    return years


def request_adpf_years_async():
    """Ask the service (through brdr) which fiscal parcel years exist, in a
    background QGIS task so QGIS is never blocked. Done once per session; the
    reference options are updated when the answer arrives. When it fails
    (offline, old brdr) the cached or fallback years simply stay."""
    global _ADPF_REMOTE_LOOKUP_DONE, _ADPF_PENDING_TASK
    if _ADPF_REMOTE_LOOKUP_DONE:
        return
    _ADPF_REMOTE_LOOKUP_DONE = True
    try:
        from qgis.core import QgsApplication, QgsTask

        task = QgsTask.fromFunction(
            "brdrQ: available fiscal parcel years",
            lambda _task: fetch_available_adpf_years(),
            on_finished=_on_adpf_years_finished,
        )
        _ADPF_PENDING_TASK = task  # keep a reference until it has finished
        QgsApplication.taskManager().addTask(task)
    except Exception as exc:
        _ADPF_PENDING_TASK = None
        _log_brdrq_warning("Fiscal parcel years lookup failed: %s", exc)


def _on_adpf_years_finished(exception, result=None):
    """Runs in the GUI thread when the background lookup has finished."""
    global _ADPF_PENDING_TASK
    _ADPF_PENDING_TASK = None
    if exception is not None or not result:
        _log_brdrq_warning(
            "Fiscal parcel years lookup failed, using the last known years: %s",
            exception or "empty answer",
        )
        return
    _ADPF_KNOWN_YEARS[:] = result
    _write_cached_adpf_years(result)
    set_available_adpf_years(get_available_adpf_years())


def set_available_adpf_years(years):
    """Rebuild the reference options for the given fiscal parcel years.

    The `ADPF_YEAR_COUNT` most recent years stay in their fixed block between
    the GRB and OSM options (so the indexes of everything else do not move).
    Older years are appended AFTER all other built-in options, oldest first:
    a new year only ever adds an entry at the end of that block, so stored
    indexes (models, settings) of the other options never change."""
    years = sorted({int(year) for year in years}, reverse=True)
    main_years = years[:ADPF_YEAR_COUNT]
    extra_years = sorted(years[ADPF_YEAR_COUNT:])  # ascending: append-only

    dict_main = {ADPF_LABEL + str(year): year for year in main_years}
    dict_extra = {ADPF_LABEL + str(year): year for year in extra_years}

    DICT_ADPF_VERSIONS.clear()
    DICT_ADPF_VERSIONS.update(dict_main)
    DICT_ADPF_VERSIONS.update(dict_extra)

    _register_builtin_reference_sources(dict_main, dict_extra)
    # Saved WFS references keep their (reserved) index in the positional list.
    # (Not yet defined while this module is being imported: refreshed at the end.)
    sync_wfs = globals().get("get_user_wfs_references")
    if sync_wfs is not None:
        with contextlib.suppress(Exception):
            sync_wfs()
    DICT_REFERENCE_OPTIONS.clear()
    DICT_REFERENCE_OPTIONS.update(_reference_options_by_index())

    ADPF_VERSIONS[:] = list(DICT_ADPF_VERSIONS.keys())
    GRB_TYPES[:] = _grb_option_labels()
    OSM_TYPES[:] = list(DICT_OSM_TYPES.keys())
    BE_TYPES[:] = list(DICT_BE_TYPES.keys())
    NL_TYPES[:] = list(DICT_NL_TYPES.keys())
    ENUM_REFERENCE_OPTIONS[:] = list(DICT_REFERENCE_OPTIONS.keys())


def refresh_reference_options(use_remote=True):
    """Update the reference options from the last known years (cache or
    fallback) and, with `use_remote`, start the background lookup that
    completes them. Never blocks on the network."""
    set_available_adpf_years(get_available_adpf_years())
    if use_remote:
        request_adpf_years_async()


refresh_reference_options(use_remote=False)

# ENUM for choosing the OD-strategy
ENUM_OD_STRATEGY_OPTIONS = [e.name for e in OpenDomainStrategy][
    :4
]  # list with od-strategy-options #if e.value<=2

# ENUM for choosing the snap-strategy
ENUM_SNAP_STRATEGY_OPTIONS = [e.name for e in SnapStrategy]

# ENUM for choosing the full-strategy when evaluating
ENUM_FULL_REFERENCE_STRATEGY_OPTIONS = [e.name for e in FullReferenceStrategy]

# ENUM for choosing the full-strategy when evaluating
ENUM_PREDICTION_STRATEGY_OPTIONS = [e.name for e in PredictionStrategy]

# ENUM for choosing the Processing-algorithm
# ENUM_PROCESSOR_OPTIONS = [
#       e.name for e in Processor
#   ]  # list with all processing-algorithm-options

ENUM_PROCESSOR_OPTIONS = [
    Processor.AlignerGeometryProcessor.name,
    Processor.NetworkGeometryProcessor.name,
    Processor.SnapGeometryProcessor.name,
    Processor.DieussaertGeometryProcessor.name,
]

BRDRQ_ORIGINAL_WKT_FIELDNAME = "brdrq_original_wkt"
BRDRQ_STATE_FIELDNAME = "brdrq_state"


class BrdrQState(str, Enum):
    """
    Enum for defining the state of a (processed) feature
    """

    NOT_CHANGED = "not_changed"
    AUTO_UPDATED = "auto_updated"
    MANUAL_UPDATED = "manual_updated"
    TO_REVIEW = "to_review"
    TO_UPDATE = "to_update"
    NONE = "none"


def get_processor_by_id(processor_id, config):
    """
    Function that returns a Processor, based on the ID
    """
    # AlignerGeometryProcessor as default processor
    processor = AlignerGeometryProcessor(config=config)
    try:
        processor_id = ProcessorID(processor_id)
    except ValueError:
        return processor
    if processor_id == ProcessorID.DIEUSSAERT:
        return DieussaertGeometryProcessor(config=config)
    if processor_id == ProcessorID.NETWORK:
        return NetworkGeometryProcessor(config=config)
    if processor_id == ProcessorID.SNAP:
        return SnapGeometryProcessor(config=config)
    if processor_id == ProcessorID.TOPOLOGY:
        return TopologyProcessor(config=config)
    if processor_id == ProcessorID.ANCHOR:
        return AnchorGeometryProcessor(config=config)
    if processor_id == ProcessorID.DIRECTED_NETWORK:
        return DirectedNetworkGeometryProcessor(config=config)
    if processor_id == ProcessorID.DIRECTED_ANCHOR:
        return DirectedAnchorGeometryProcessor(config=config)
    return processor


def read_setting(prefix, key, fallback, scope="auto"):
    """
    Reads a value based on the specified scope.

    :param prefix: The group or plugin prefix.
    :param key: The specific setting name.
    :param fallback: The default value if the setting is not found.
    :param scope:
        'auto'    -> Checks Project first, then Global (Default).
        'project' -> Checks ONLY the current QGIS Project.
        'global'  -> Checks ONLY the QgsSettings (User Profile).
    """

    # 1. Try to read from the Project file
    if scope in ["auto", "project"]:
        # readEntry returns a tuple: (value, boolean_success)
        value, exists = QgsProject.instance().readEntry(prefix, key)
        if exists and value is not None:
            return deserialize_setting(value, fallback)

    # 2. Try to read from Global Settings (QgsSettings)
    if scope in ["auto", "global"]:
        settings = QgsSettings()
        # If scope is 'auto' and we reached here, it means the project entry didn't exist.
        value = settings.value(f"{prefix}/{key}", fallback)

        # If the global setting returns the fallback, we still pass it through
        # deserialize_setting to ensure type consistency.
        return deserialize_setting(value, fallback)

    return fallback


def write_setting(prefix, key, value, scope="both"):
    """
    Writes a value to the QGIS Project, Global Settings, or both.

    :param prefix: The group or plugin prefix.
    :param key: The specific setting name.
    :param value: The value to be stored.
    :param scope:
        'both'    -> Writes to Project AND Global Settings (Default).
        'project' -> Writes ONLY to the current QGIS Project.
        'global'  -> Writes ONLY to QgsSettings (User Profile).
    """

    # 1. Prepare the value (serialize if it's not a primitive type)
    if not isinstance(value, (str, int, bool)):
        try:
            serializable_data = serialize_value(value)
            storage_value = json.dumps(serializable_data)
        except Exception as e:
            _log_brdrq_warning("Error serializing setting %s: %s", key, e)
            return
    else:
        storage_value = value

    # 2. Write to Project
    if scope in ["both", "project"]:
        try:
            QgsProject.instance().writeEntry(prefix, key, storage_value)
        except Exception as e:
            _log_brdrq_warning("Error writing setting %s to the project: %s", key, e)

    # 3. Write to Global Settings (QgsSettings)
    if scope in ["both", "global"]:
        try:
            settings = QgsSettings()
            settings.setValue(f"{prefix}/{key}", storage_value)
        except Exception as e:
            _log_brdrq_warning("Error writing setting %s to the QGIS settings: %s", key, e)

    return


def deserialize_setting(raw_value, default=None, enum_classes=None):
    """
    Converts a raw string (JSON) from QGIS back into objects.
    Returns 'default' if the raw_value is empty or None.
    """
    # 1. Fallback if the value doesn't exist in the project
    if raw_value is None or raw_value == "":
        return default

    # 2. If it's not our special JSON format, it's a standard type (str, int, bool)
    if not isinstance(raw_value, str):
        return raw_value
    if isinstance(default, bool):
        normalized_value = raw_value.strip().lower()
        if normalized_value in ("true", "1", "yes", "on"):
            return True
        if normalized_value in ("false", "0", "no", "off"):
            return False
    try:
        data = json.loads(raw_value)
        return _reconstruct_object(data, enum_classes)
    except (json.JSONDecodeError, TypeError):
        return raw_value


def _reconstruct_object(data, enum_classes=None):
    """Internal recursive function to rebuild QGIS objects from serialized dicts."""
    if not isinstance(data, dict) or "_type" not in data:
        return data

    obj_type = data.get("_type")

    # --- QGS LAYER RECONSTRUCTION ---
    if obj_type == "qgs_layer":
        layer_id = data.get("id")
        layer_name = data.get("name")
        source = data.get("source")
        provider = data.get("provider")
        layer_type = data.get("layer_type")

        # 1. Try to find the layer in the current open project (safest)
        project = QgsProject.instance()
        layer = project.mapLayer(layer_id)

        if not layer:
            # Search by name if ID doesn't match (e.g., after project restart)
            layers_by_name = project.mapLayersByName(layer_name)
            if layers_by_name:
                layer = layers_by_name[0]

        # 2. Optional: If layer isn't in project, try to load it from source
        if not layer and source and provider:
            if layer_type == "vector":
                layer = QgsVectorLayer(source, layer_name, provider)
            elif layer_type == "raster":
                layer = QgsRasterLayer(source, layer_name, provider)

            # Note: The layer is now loaded in memory but not added to the legend!

        return layer if layer and layer.isValid() else None

    if obj_type == "qgs_property":
        prop = QgsProperty()
        prop.loadVariant(data.get("value"))
        return prop

    if obj_type == "enum":
        val_name = data.get("value")
        if enum_classes:
            for cls in enum_classes.values():
                if val_name in cls.__members__:
                    return cls[val_name]
        return val_name

    if obj_type == "qgs_source_def":
        source_val = data.get("source")
        # Recursion works for layers nested inside source definitions
        if isinstance(source_val, dict) and "_type" in source_val:
            source_val = _reconstruct_object(source_val, enum_classes)

        source_def = QgsProcessingFeatureSourceDefinition(
            source_val, data.get("selectedFeaturesOnly", False)
        )
        source_def.featureLimit = data.get("featureLimit", -1)
        source_def.flags = QgsProcessingFeatureSourceDefinition.Flags(
            data.get("flags", 0)
        )
        return source_def

    return data.get("value", data)


def serialize_value(value):
    """Helper function to convert complex QGIS objects into JSON-friendly dicts."""
    if isinstance(value, float):
        # Converting to string to avoid floating point precision issues in some JSON parsers
        return str(value)

    if isinstance(value, Enum):
        return {"_type": "enum", "value": value.name}

    if isinstance(value, QgsProperty):
        return {"_type": "qgs_property", "value": value.toVariant()}

    # Support for QgsVectorLayer and other MapLayers
    if isinstance(value, QgsMapLayer):
        return {
            "_type": "qgs_layer",
            "id": value.id(),
            "name": value.name(),
            "source": value.source(),
            "provider": value.dataProvider().name() if value.dataProvider() else None,
            "layer_type": "vector" if isinstance(value, QgsVectorLayer) else "raster",
        }

    if isinstance(value, QgsProcessingFeatureSourceDefinition):
        source_val = value.source
        # Recursively handle if the source is a layer or a property
        if isinstance(source_val, (QgsProperty, QgsMapLayer)):
            source_val = serialize_value(source_val)

        return {
            "_type": "qgs_source_def",
            "source": source_val,
            "selectedFeaturesOnly": value.selectedFeaturesOnly,
            "featureLimit": value.featureLimit,
            "flags": int(value.flags),
        }

    return value


def qt_value_to_python(value):
    """
    Convert a QGIS/Qt attribute value to a plain Python value for brdr.

    brdr is Qt-agnostic, so attribute values are converted before they are
    passed to it: NULL (a NULL QVariant on QGIS 3, None on QGIS 4) -> None,
    QDate -> datetime.date, QDateTime -> datetime.datetime,
    QTime -> datetime.time, QByteArray -> bytes; lists and maps are converted
    recursively. Other values are returned unchanged.
    """
    if value is None:
        return None
    if isinstance(value, QVariant):
        if value.isNull():
            return None
        return qt_value_to_python(value.value())
    if isinstance(value, QDateTime):
        return value.toPyDateTime() if value.isValid() else None
    if isinstance(value, QDate):
        return value.toPyDate() if value.isValid() else None
    if isinstance(value, QTime):
        return value.toPyTime() if value.isValid() else None
    if isinstance(value, QByteArray):
        return None if value.isNull() else bytes(value)
    if isinstance(value, dict):
        return {key: qt_value_to_python(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [qt_value_to_python(item) for item in value]
    return value


def read_metadata_value(value):
    """
    Value of a brdr_metadata attribute for brdr, with a status.

    brdr reads the field as a dict or as JSON text. Metadata that was written
    to files by earlier brdrQ/brdr versions does not always come back like
    that: the GeoPackage writer of brdr could store the JSON text a second
    time as JSON text (``"{\\"a\\": 1}"``), and a copy through Python text
    gives ``{'a': 1}`` with single quotes. Such text is converted to a dict.

    Returns ``(value, status)``; ``status`` is one of

    - ``"ok"``: a dict or valid JSON object text, returned unchanged;
    - ``"repaired"``: JSON encoded more than once, or Python text; returned
      as a dict;
    - ``"empty"``: NULL, blank text or ``{}``; returned unchanged;
    - ``"invalid"``: text that is no JSON object (e.g. cut off by the 254
      character limit of a Shapefile text field); returned unchanged, brdr
      ignores it.
    """
    value = qt_value_to_python(value)
    if value is None:
        return None, "empty"
    if isinstance(value, dict):
        return value, ("ok" if value else "empty")
    if not isinstance(value, str):
        return value, "invalid"
    if not value.strip():
        return value, "empty"
    parsed = value
    repaired = False
    for _ in range(3):
        try:
            parsed = json.loads(parsed)
        except ValueError:
            try:
                parsed = ast.literal_eval(parsed.strip())
            except (ValueError, SyntaxError, MemoryError, RecursionError):
                return value, "invalid"
            repaired = True
        if not isinstance(parsed, str):
            break
        repaired = True
    if not isinstance(parsed, dict):
        return value, "invalid"
    if not parsed:
        return value, "empty"
    return (parsed, "repaired") if repaired else (value, "ok")


def attributes_to_python(feature):
    """
    Attributes of a QgsFeature as a dict {field name: plain Python value}, in
    the field order of the layer (attributeMap() is sorted by name) [#211].
    """
    return {
        field.name(): qt_value_to_python(feature[field.name()])
        for field in feature.fields()
    }


def _metadata_json_default(obj):
    # Same fallback as brdr's own JSON export of the brdr_metadata column.
    if isinstance(obj, (datetime.date, datetime.datetime)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def _is_json_field(field):
    """True for a JSON (map) field, e.g. a JSON column of a GeoPackage/GeoJSON
    layer: QGIS keeps its values as dict and refuses (NULL) a JSON text."""
    return field is not None and str(field.typeName()).lower() in (
        "json",
        "jsonb",
        "map",
    )


def metadata_to_field_value(metadata, field=None):
    """
    Value to write in a brdr_metadata field for brdr's metadata of a result
    (process_result["metadata"], a dict) [#329].

    brdr reads this field back as a dict or a JSON string (AutoUpdateBorders
    passes it on for a better prediction), so a dict is written as JSON, the
    same as brdr's GeoJSON export (and so the CORRECTION layer). Without
    metadata (None, {} or an empty string) the field is emptied: NULL, which
    AutoUpdateBorders reads as "no metadata". A string is assumed to be JSON
    already and is kept.

    ``field`` (QgsField, optional) is the field the value is written to. A
    JSON-typed field (``field.typeName()`` is JSON) takes a dict: QGIS turns
    a text value into NULL there, so the metadata would be lost [#334]. A
    text that is not valid JSON is emptied for such a field.
    """
    metadata = qt_value_to_python(metadata)
    if metadata is None or metadata == {}:
        return NULL
    if isinstance(metadata, str):
        if not metadata.strip():
            return NULL
        if _is_json_field(field):
            try:
                parsed = json.loads(metadata)
            except ValueError:
                return NULL
            return parsed if parsed not in ({}, None, "") else NULL
        return metadata
    if _is_json_field(field):
        # A plain copy with JSON-compatible values (dates as ISO text, ...).
        return json.loads(
            json.dumps(metadata, ensure_ascii=False, default=_metadata_json_default)
        )
    return json.dumps(metadata, ensure_ascii=False, default=_metadata_json_default)


def get_string_type(val):
    try:
        int(val)
        return "integer"
    except ValueError:
        try:
            float(val)
            return "float"
        except ValueError:
            return "string"


def _log_brdrq_warning(message, *args):
    """Write diagnostics to the QGIS log without relying on stdout/stderr."""
    if args:
        message = message % args
    # Avoid allowing diagnostic output to interrupt plugin workflows.
    with contextlib.suppress(Exception):
        QgsMessageLog.logMessage(str(message), "brdrQ", Qgis.MessageLevel.Warning)


def geom_shapely_to_qgis(geom_shapely):
    """
    Method to convert a Shapely-geometry to a QGIS geometry
    """
    if geom_shapely is None:
        return QgsGeometry()

    if geom_shapely.geom_type == "GeometryCollection":
        component_types = {}
        for component in geom_shapely.geoms:
            component_types[component.geom_type] = (
                component_types.get(component.geom_type, 0) + 1
            )
        _log_brdrq_warning(
            "Converting Shapely GeometryCollection to QGIS: "
            "components=%s, is_empty=%s, is_valid=%s",
            component_types,
            geom_shapely.is_empty,
            geom_shapely.is_valid,
        )

    geom_qgis = QgsGeometry()
    wkb = QByteArray(to_wkb(geom_shapely, output_dimension=2))
    if geom_qgis.fromWkb(wkb):
        return geom_qgis

    # Some Shapely WKB variants are rejected by the QGIS/GDAL combination
    # bundled with older QGIS releases. WKT provides a compatible fallback.
    _log_brdrq_warning(
        "QGIS rejected Shapely WKB (geometry_type=%s, is_empty=%s); "
        "retrying conversion with WKT.",
        geom_shapely.geom_type,
        geom_shapely.is_empty,
    )
    geom_qgis = QgsGeometry.fromWkt(geom_shapely.wkt)
    if not geom_qgis.isNull():
        return geom_qgis

    raise ValueError(
        "Could not convert Shapely geometry to QGIS geometry "
        f"(geometry_type={geom_shapely.geom_type}, "
        f"is_empty={geom_shapely.is_empty}, is_valid={geom_shapely.is_valid})"
    )


def remove_group_layer(group_layer_name):
    try:
        tree = QgsProject.instance().layerTreeRoot()
        if tree is None:
            return
        node_object = tree.findGroup(group_layer_name)
        if node_object is None:
            return
        tree.removeChildNode(node_object)
    except Exception:
        # Ignore cleanup failures during project shutdown/teardown.
        return


def geom_qgis_to_shapely(geom_qgis):
    """
    Method to convert a QGIS-geometry to a Shapely-geometry
    """
    if geom_qgis.isNull() or geom_qgis.isEmpty():
        return None
    geom_shapely = from_wkb(bytes(geom_qgis.asWkb()))
    return geom_shapely


def add_field_to_layer(layer, fieldname, fieldtype, default_value):
    layer.startEditing()
    if layer.dataProvider().fieldNameIndex(fieldname) == -1:
        layer.dataProvider().addAttributes([QgsField(fieldname, fieldtype)])
        layer.updateFields()
    id_new_col = layer.dataProvider().fieldNameIndex(fieldname)
    for feature in layer.getFeatures():
        layer.changeAttributeValue(feature.id(), id_new_col, default_value)
    layer.commitChanges()


def get_layer_by_name(layer_name):
    """
    Get the layer-object based on the layername
    """
    layers = QgsProject.instance().mapLayersByName(layer_name)
    if len(layers) > 0:
        return layers[0]
    else:
        return None


def get_layer_by_name_or_geometry_splits(layer_name):
    """Return a layer and its type-split children, if present."""
    exact_layers = QgsProject.instance().mapLayersByName(layer_name)
    if exact_layers:
        return exact_layers

    geometry_types = (
        "Point",
        "MultiPoint",
        "LineString",
        "MultiLineString",
        "Polygon",
        "MultiPolygon",
        "GeometryCollection",
    )
    layers = []
    for geometry_type in geometry_types:
        layers.extend(
            QgsProject.instance().mapLayersByName(
                f"{layer_name}_{geometry_type}"
            )
        )
    return layers


def zoom_to_features(features, iface, marge_factor=0.1, features_crs=None):
    """
    Function to zoom to an array of features.
    Combines the bbox of the features and adds a margin around the feature
    """
    # Calculate the combined bounding box
    if features is None or len(features) == 0:
        return
    bbox = None
    for feat in features:
        feat_bbox = feat.geometry().boundingBox()
        if bbox is None:
            bbox = QgsRectangle(feat_bbox)
        else:
            bbox.combineExtentWith(feat_bbox)
    if bbox is None:
        return

    # Add a margin to the bbox
    width = bbox.width()
    height = bbox.height()

    bbox.setXMinimum(bbox.xMinimum() - width * marge_factor)
    bbox.setXMaximum(bbox.xMaximum() + width * marge_factor)
    bbox.setYMinimum(bbox.yMinimum() - height * marge_factor)
    bbox.setYMaximum(bbox.yMaximum() + height * marge_factor)
    if features_crs is not None:
        features_crs = QgsCoordinateReferenceSystem(features_crs)
    project_crs = QgsProject.instance().crs()
    if (
        features_crs is not None and
        project_crs is not None and
        features_crs != project_crs
    ):
        # Transformeer bbox naar project CRS
        transform = QgsCoordinateTransform(
            features_crs, project_crs, QgsProject.instance()
        )
        bbox_transformed = transform.transformBoundingBox(bbox)
    else:
        bbox_transformed = bbox

    # Zoom to (transformed) bbox
    iface.mapCanvas().setExtent(bbox_transformed)
    iface.mapCanvas().refresh()

    return


def move_to_group(thing, group, pos=0, expanded=False):
    """Move a layer tree node into a layer tree group.
    docs:https://docs.qgis.org/3.34/en/docs/pyqgis_developer_cookbook/cheat_sheet.html

    Parameter
    ---------

    thing : group name (str), layer id (str), qgis.core.QgsMapLayer, qgis.core.QgsLayerTreeNode

      Thing to move.  Can be a tree node (i.e. a layer or a group) or
      a map layer, the object or the string name/id.

    group : group name (str) or qgis.core.QgsLayerTreeGroup

      Group to move the thing to. If group does not already exist, it
      will be created.

    pos : int

      Position to insert into group. Default is 0.

    extended : bool

      Collapse or expand the thing moved. Default is False.

    Returns
    -------

    Tuple containing the moved thing and the group moved to.

    Note
    ----

    Moving destroys the original thing and creates a copy. It is the
    copy which is returned.

    """

    qinst = QgsProject.instance()
    tree = qinst.layerTreeRoot()

    # thing
    if isinstance(thing, str):
        try:  # group name
            node_object = tree.findGroup(thing)
        except Exception:  # layer id
            node_object = tree.findLayer(thing)
    elif isinstance(thing, QgsMapLayer):
        node_object = tree.findLayer(thing)
    elif isinstance(thing, QgsLayerTreeNode):
        node_object = thing  # tree layer or group

    # group
    if isinstance(group, QgsLayerTreeGroup):
        group_name = group.name()
    else:  # group is str
        group_name = group

    group_object = tree.findGroup(group_name)

    if group_object is None:
        group_object = tree.insertGroup(0, group_name)

    # do the move
    original_visibility = True
    if hasattr(node_object, "itemVisibilityChecked"):
        original_visibility = bool(node_object.itemVisibilityChecked())

    node_object_clone = node_object.clone()
    node_object_clone.setExpanded(expanded)
    if hasattr(node_object_clone, "setItemVisibilityChecked"):
        node_object_clone.setItemVisibilityChecked(original_visibility)
    group_object.insertChildNode(pos, node_object_clone)

    parent = node_object.parent()
    parent.removeChildNode(node_object)

    return (node_object_clone, group_object)


def get_renderer(fill_symbol):
    """
    Get a QGIS renderer to add symbology to a QGIS-layer
    """
    # to get all properties of symbol:
    # print(layer.renderer().symbol().symbolLayers()[0].properties())
    # see: https://opensourceoptions.com/loading-and-symbolizing-vector-layers
    if isinstance(fill_symbol, str):
        fill_symbol = QgsStyle.defaultStyle().symbol(fill_symbol)
    if fill_symbol is None:
        fill_symbol = QgsFillSymbol([QgsSimpleLineSymbolLayer.create()])
    if isinstance(fill_symbol, QgsFillSymbol):
        return QgsSingleSymbolRenderer(fill_symbol.clone()).clone()
    return None


def get_symbol(geojson, resulttype):

    feature_types = get_geojson_type(geojson)
    if len(feature_types) > 1:
        _log_brdrq_warning(
            "Cannot apply brdrQ result styling: multiple geometry types %s "
            "were found for result type %s. Using the layer's default renderer.",
            feature_types,
            resulttype,
        )
        return None
    if len(feature_types) == 1:
        geometrytype = feature_types[0]
    else:
        geometrytype = "MultiPolygon"

    if geometrytype in ("Polygon", "MultiPolygon"):
        if resulttype == "result_diff":
            return QgsStyle.defaultStyle().symbol("hashed black X")
        elif resulttype == "result_diff_plus":
            return QgsStyle.defaultStyle().symbol("hashed cgreen /")
        elif resulttype == "result_diff_min":
            return QgsStyle.defaultStyle().symbol("hashed cred /")
        elif resulttype == "result":
            fill_alpha = 35  # 0-255, keep fill very transparent
            fill_color = QColor("green")
            return QgsFillSymbol.createSimple(
                {
                    "outline_color": "green",
                    "outline_style": "solid",
                    "outline_width": "1.0",
                    "color": f"{fill_color.red()},{fill_color.green()},{fill_color.blue()},{fill_alpha}",
                }
            )
        elif resulttype == "reference":
            return QgsStyle.defaultStyle().symbol("outline black")
        else:
            return QgsStyle.defaultStyle().symbol("outline blue")
    elif geometrytype in ("LineString", "MultiLineString"):
        if resulttype == "result_diff":
            return QgsStyle.defaultStyle().symbol("topo railway")
        elif resulttype == "result_diff_plus":
            return QgsStyle.defaultStyle().symbol("dash green")
        elif resulttype == "result_diff_min":
            return QgsStyle.defaultStyle().symbol("dash red")
        elif resulttype == "result":
            return QgsStyle.defaultStyle().symbol("simple green line")
        elif resulttype == "reference":
            return QgsStyle.defaultStyle().symbol("simple black line")
        else:
            return QgsStyle.defaultStyle().symbol("simple blue line")
    elif geometrytype in ("Point", "MultiPoint"):
        if resulttype == "result_diff":
            return QgsStyle.defaultStyle().symbol("dot white")
        elif resulttype == "result_diff_plus":
            return QgsStyle.defaultStyle().symbol("dot white")
        elif resulttype == "result_diff_min":
            return QgsStyle.defaultStyle().symbol("dot white")
        elif resulttype == "result":
            return QgsStyle.defaultStyle().symbol("dot green")
        elif resulttype == "reference":
            return QgsStyle.defaultStyle().symbol("dot black")
        else:
            return QgsStyle.defaultStyle().symbol("dot blue")
    else:
        _log_brdrq_warning(
            "Cannot apply brdrQ result styling: unsupported geometry type %r "
            "was found for result type %s. Using the layer's default renderer.",
            geometrytype,
            resulttype,
        )
        return None


def get_geojson_type(geojson):
    if geojson.get("type") == "FeatureCollection":
        feature_types = []
        for feature in geojson.get("features", []):
            if feature["geometry"] is not None:
                feature_types.append(feature["geometry"]["type"])
        return list(set(feature_types))
    return [geojson.get("type", "Unknown")]


def gpkg_layer_to_map(name, gpkg_path, layer_name, symbol, visible, group):
    """
    Laadt een specifieke laag uit een GeoPackage en voegt deze toe aan de TOC.
    """
    qinst = QgsProject.instance()

    # 1. Bestaande lagen met dezelfde naam verwijderen uit de TOC
    lyrs = qinst.mapLayersByName(name)
    root = qinst.layerTreeRoot()
    for lyr in lyrs:
        qinst.removeMapLayer(lyr.id())

    # 2. Definieer de URI voor de GeoPackage laag
    # De syntax is: pad_naar_gpkg|layername=naam_van_de_tabel
    uri = f"{gpkg_path}|layername={layer_name}"

    # 3. Maak de laag aan
    vl = QgsVectorLayer(uri, name, "ogr")

    if not vl.isValid():
        _log_brdrq_warning("Layer %s could not be loaded from %s", layer_name, gpkg_path)
        return None

    # 4. Styling (overgenomen uit je originele code)
    if symbol is not None:
        # Let op: get_symbol moet nu werken op de 'vl' of metadata,
        # niet meer op de ruwe geojson dict.
        if isinstance(symbol, str):
            # Je zult je get_symbol functie wellicht iets moeten aanpassen
            pass

        if vl.renderer() is not None and isinstance(symbol, QgsSymbol):
            vl.renderer().setSymbol(symbol)

    # 5. Toevoegen aan de TOC op de juiste plek
    qinst.addMapLayer(vl, False)
    root.insertLayer(0, vl)

    # 6. Verplaatsen naar groep en pas daarna zichtbaarheid instellen op de clone
    moved_node, _ = move_to_group(vl, group)
    if moved_node is not None and hasattr(moved_node, "setItemVisibilityChecked"):
        moved_node.setItemVisibilityChecked(bool(visible))

    # 7. Refreshen
    vl.triggerRepaint()

    if iface is not None:
        iface.layerTreeView().refreshLayerSymbology(vl.id())

    return vl


def _iter_geojson_geometry_components(geometry):
    """Yield non-collection geometries recursively from a GeoJSON geometry."""
    if not isinstance(geometry, dict):
        return
    if geometry.get("type") == "GeometryCollection":
        for component in geometry.get("geometries", []) or []:
            yield from _iter_geojson_geometry_components(component)
        return
    if not geometry.get("coordinates"):
        return
    yield geometry


def _expand_geometry_collections(featurecollection):
    """Flatten non-empty collections and represent empty ones as null geometry."""
    if not isinstance(featurecollection, dict):
        return featurecollection
    features = featurecollection.get("features")
    if not isinstance(features, list):
        return featurecollection

    expanded_features = []
    changed = False
    for feature in features:
        geometry = feature.get("geometry")
        if not isinstance(geometry, dict) or geometry.get("type") != "GeometryCollection":
            expanded_features.append(feature)
            continue

        components = list(_iter_geojson_geometry_components(geometry))
        if not components:
            # An empty GeometryCollection is an empty feature, not a geometry
            # type of its own. Keeping it as a null geometry lets it remain in
            # the same typed layer as the non-empty features in the collection.
            expanded_features.append(dict(feature, geometry=None))
            changed = True
            continue

        changed = True
        # Shallow copies: only the geometry differs between the parts.
        for component in components:
            expanded_features.append(dict(feature, geometry=component))

    if not changed:
        return featurecollection

    return dict(featurecollection, features=expanded_features)


# Dimension of the (multi) GeoJSON geometry types; used to choose the main layer
# when a featurecollection is split by geometry type.
_GEOJSON_TYPE_DIMENSION = {
    "Point": 0,
    "MultiPoint": 0,
    "LineString": 1,
    "MultiLineString": 1,
    "Polygon": 2,
    "MultiPolygon": 2,
}


def _json_encode_structured_properties(featurecollection):
    """
    Return the featurecollection with dict/list property values written as JSON
    text (a copy: the input is not changed) [#334].

    brdr's GeoPackage writer decides per column, on the first non-null value,
    whether to JSON-encode it. A brdr_metadata column that mixes dicts (updated
    features) and strings (features that keep the JSON text of the thematic
    field) is then encoded in full: the strings end up double-encoded
    (``"{\\"a\\": 1}"``, a JSON string inside JSON) and cannot be read back as
    metadata. Encoding the dicts here makes such a column plain text.
    """
    features = featurecollection.get("features") or []
    changed = False
    new_features = []
    for feature in features:
        properties = feature.get("properties") or {}
        if any(isinstance(v, (dict, list)) for v in properties.values()):
            properties = {
                key: (
                    json.dumps(value, ensure_ascii=False, default=_metadata_json_default)
                    if isinstance(value, (dict, list))
                    else value
                )
                for key, value in properties.items()
            }
            feature = dict(feature, properties=properties)
            changed = True
        new_features.append(feature)
    if not changed:
        return featurecollection
    return dict(featurecollection, features=new_features)


def featurecollection_to_layer(
    name, featurecollection, symbol, visible, group, tempfolder, add_to_project=True
):
    """
    Write a featurecollection to a GeoPackage layer and (optionally) add it to the TOC.

    Returns one QgsVectorLayer. If the featurecollection has several geometry types
    (point, line, polygon), one layer per type is created, named
    ``<name>_<GeometryType>`` (e.g. ``brdrQ_RESULT_MultiPolygon``), and the layer of
    the highest dimension (polygon > line > point) is returned: that is the main
    output, the one that matches a polygon (or line) thematic layer. The other
    layers are only in the TOC; get them with
    ``get_layer_by_name_or_geometry_splits(name)``.
    """
    featurecollection = _expand_geometry_collections(featurecollection)
    featurecollection = featurecollection_to_multi(featurecollection)
    featurecollection = _json_encode_structured_properties(featurecollection)
    feature_types = get_geojson_type(featurecollection)
    if len(feature_types) > 1:
        primary_layer = None
        primary_rank = None
        # Sorted, so the layer order in the TOC does not depend on set order.
        for x in sorted(feature_types, key=str):
            name_x = name + "_" + str(x)
            geojson_x = filter_geojson_by_geometry_type(featurecollection, x)
            layer_x = featurecollection_to_layer(
                name_x,
                geojson_x,
                symbol,
                visible,
                group,
                tempfolder,
                add_to_project=add_to_project,
            )
            rank = _GEOJSON_TYPE_DIMENSION.get(str(x), -1)
            if primary_rank is None or rank > primary_rank:
                primary_layer = layer_x
                primary_rank = rank
        return primary_layer

    qinst = QgsProject.instance()
    root = qinst.layerTreeRoot()

    # Only touch the project when the new layer is added to it: with
    # add_to_project=False (LOAD_OUTPUT_LAYERS off) existing layers stay [#331].
    if add_to_project:
        for lyr in qinst.mapLayersByName(name):
            root.removeLayer(lyr)
            qinst.removeMapLayer(lyr.id())
    if tempfolder is None or str(tempfolder) == "NULL" or str(tempfolder) == "":
        tempfolder = "tempfolder"
    # Use one GPKG per layer to avoid pyogrio overwrite races on a shared file.
    safe_layer_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(name)).strip("._")
    if not safe_layer_name:
        safe_layer_name = "layer"
    gpkg_path = os.path.join(tempfolder, f"{safe_layer_name}.gpkg")
    write_featurecollection_to_geopackage(gpkg_path, featurecollection, layer_name=name)

    uri = f"{gpkg_path}|layername={name}"

    # 3. Maak de laag aan
    vl = QgsVectorLayer(uri, name, "ogr")
    # styling
    if symbol is not None and isinstance(symbol, str):
        symbol = get_symbol(featurecollection, symbol)
    if (
        symbol is not None and
        vl.renderer() is not None and
        isinstance(symbol, QgsSymbol)
    ):
        vl.renderer().setSymbol(symbol)
    # vl.setOpacity(0.5)

    if add_to_project:
        # adding layer to TOC
        qinst.addMapLayer(
            vl, False
        )  # False so that it doesn't get inserted at default position

        root.insertLayer(0, vl)

        moved_node, _ = move_to_group(vl, group)
        if moved_node is not None and hasattr(moved_node, "setItemVisibilityChecked"):
            moved_node.setItemVisibilityChecked(bool(visible))

        vl.triggerRepaint()
        if iface is not None:
            iface.layerTreeView().refreshLayerSymbology(vl.id())
    return vl


def warn_if_result_split(result_layer, result_name, feedback):
    """
    Tell the user when featurecollection_to_layer split the RESULT by geometry type.

    OUTPUT_RESULT and the CORRECTION layer then use only the returned (main) layer;
    features whose result has another geometry type keep their original geometry in
    the CORRECTION layer and are marked to update.
    """
    if result_layer is None or feedback is None:
        return
    if result_layer.name() == result_name:
        return
    feedback.pushWarning(
        f"The result contains several geometry types and is split into layers "
        f"'{result_name}_<type>'. OUTPUT_RESULT and the CORRECTION layer use "
        f"'{result_layer.name()}'; features with another result geometry type keep "
        f"their original geometry in the CORRECTION layer and are marked to update."
    )


def filter_geojson_by_geometry_type(input_geojson, geometry_type):
    """
    Filter features in a GeoJSON file by geometry type and save to a new file.

    Parameters:
    - input_geojson: str, path to the input GeoJSON file
    - geometry_type: str, e.g. 'Point', 'LineString', 'Polygon'
    """

    # Filter features by geometry type
    filtered_features = [
        feature
        for feature in input_geojson.get("features", [])
        if (feature.get("geometry") or {}).get("type") == geometry_type
    ]
    # Shallow copy: the features themselves are shared, not duplicated.
    return dict(input_geojson, features=filtered_features)


def set_layer_visibility(layer: QgsMapLayer, visible: bool):
    """
    Sets the visibility of a layer in the legend.

    Parameters:
        layer (QgsMapLayer): The layer whose visibility you want to change.
        visible (bool): True to make the layer visible, False to hide it.
    """
    if not layer:
        return

    layer_tree = QgsProject.instance().layerTreeRoot().findLayer(layer.id())
    if layer_tree is not None:
        layer_tree.setItemVisibilityChecked(bool(visible))


def remove_layer_by_name(layer_name):
    """
    Removes a layer from the current QGIS project by its name.

    Parameters:
    layer_name (str): The name of the layer to remove.
    """
    project = QgsProject.instance()
    layers = project.mapLayers().values()

    for layer in layers:
        if layer.name() == layer_name:
            project.removeMapLayer(layer.id())
            return



def is_field_in_layer(fieldname, layer):
    return fieldname in [field.name() for field in layer.fields()]


def _workfolder_base():
    """Folder that relative work folders are resolved against: the folder of
    the saved QGIS project, otherwise the user's home folder (never the
    working directory of the QGIS process, which is often not writable)."""
    try:
        home_path = QgsProject.instance().homePath()
    except Exception:
        home_path = ""
    if home_path and os.path.isdir(home_path):
        return home_path
    return os.path.expanduser("~")


def get_workfolder(folderpath="", name="", temporary=False):
    """
    Creates a workfolder-path
    *temporary:
        *If temporary =True, a temporary folder will be generated that will be removed when Qgis is closed
        *If temporary = False. The folderpath and name is used to build the foldername:
         <folderpath>/<name>/<timestamp>. A relative folderpath is resolved
         against the project folder (or the home folder for an unsaved project).
    """
    if name is None or name == "":
        name = ""
    if temporary:
        # CREATE a temporary folder
        foldername = QgsProcessingParameterFolderDestination(name=name)
        foldername = foldername.generateTemporaryDestination()
        return foldername
    if folderpath is None or str(folderpath) == "NULL" or str(folderpath) == "":
        folderpath = "brdrQ"
    folderpath = os.path.expanduser(str(folderpath))
    if not os.path.isabs(folderpath):
        folderpath = os.path.join(_workfolder_base(), folderpath)
    now = datetime.datetime.now()
    date_string = now.strftime("%Y%m%d%H%M%S")
    foldername = os.path.join(folderpath, name, date_string)
    try:
        test_path_file = os.path.join(foldername, "test.txt")
        os.makedirs(foldername, exist_ok=True)
        with open(test_path_file, "w") as f:
            f.write("")
        os.remove(test_path_file)
    except OSError as exc:
        temporary_folder = get_workfolder(folderpath="", name=name, temporary=True)
        _log_brdrq_warning(
            "Work folder %s is not writable (%s); output is written to the "
            "temporary folder %s, which QGIS removes when it closes.",
            foldername,
            exc,
            temporary_folder,
        )
        return temporary_folder
    return foldername


def featurecollection_to_multi(geojson):
    """
    Transforms a geojson: Checks if there are single-geometry-features and transforms them into Multi-geometries, so all objects are of type 'Multi' (or null-geometry).
    It is important that geometry-type is consistent in QGIS to show and style the geojson-layer
    """

    if geojson is None or "features" not in geojson or geojson["features"] is None:
        return geojson
    for f in geojson["features"]:
        if f["geometry"] is None:
            continue
        if f["geometry"]["type"] == "Polygon":
            f["geometry"] = {
                "type": "MultiPolygon",
                "coordinates": [f["geometry"]["coordinates"]],
            }
        elif f["geometry"]["type"] == "LineString":
            f["geometry"] = {
                "type": "MultiLineString",
                "coordinates": [f["geometry"]["coordinates"]],
            }
        elif f["geometry"]["type"] == "Point":
            f["geometry"] = {
                "type": "MultiPoint",
                "coordinates": [f["geometry"]["coordinates"]],
            }
    return geojson


def _pyplot():
    """matplotlib.pyplot with a Qt backend, selected only when a plot is made
    (not at import, so other plugins keep their own matplotlib backend)."""
    import matplotlib

    if "qt" not in str(matplotlib.get_backend()).lower():
        for backend in ("QtAgg", "Qt5Agg"):
            with contextlib.suppress(Exception):
                matplotlib.use(backend)
                break
    import matplotlib.pyplot as plt

    return plt


def _make_map(ax, processresult, thematic_dict, reference_dict):
    """
    Fills an ax with a map:
     * reference_dict
     * theme_dict
     * resulting geometry
     * plus_differences
     * min_differences
    , so it can be used in matplotlib
    """
    try:
        import geopandas as gpd

        plt = _pyplot()

        dicts = _processresult_to_dicts(processresult)
        results = dicts[0]
        results_diff_pos = dicts[2]
        results_diff_neg = dicts[3]
        if ax is None:
            ax = plt.subplot(1, 1, 1)
        # ax_result =
        gpd.GeoSeries(list(results.values())).plot(
            ax=ax,
            alpha=0.5,
            color="none",
            hatch=None,
            edgecolor="green",
            linewidth=7.0,
            label="result",
            zorder=2,
        )
        ax_thematic_dict = gpd.GeoSeries(list(thematic_dict.values())).plot(
            ax=ax,
            alpha=0.8,
            color="none",
            hatch="/",
            edgecolor="#0000FF",
            linewidth=3.0,
            linestyle="dashdot",
            label="theme",
            zorder=3,
        )
        # ax_diff_pos = (
        gpd.GeoSeries(list(results_diff_pos.values())).plot(
            ax=ax,
            color="none",
            edgecolor="green",
            hatch="+",
            linewidth=0.0,
            linestyle="dashdot",
            label="diff_plus",
            zorder=4,
        )
        # ax_diff_neg =
        gpd.GeoSeries(list(results_diff_neg.values())).plot(
            ax=ax,
            color="none",
            edgecolor="red",
            hatch="+",
            linewidth=0.0,
            linestyle="dashdot",
            label="diff_min",
            zorder=5,
        )
        # save the extent of original, resulting and difference - geometries
        axis_extent = list(ax_thematic_dict.viewLim.intervalx) + list(
            ax_thematic_dict.viewLim.intervaly
        )
        # ax_reference_dict =
        gpd.GeoSeries(list(reference_dict.values())).plot(
            ax=ax,
            color="#FFF8C9",
            edgecolor="black",
            linewidth=2.0,
            label="reference",
            zorder=1,
        )
        # zoom map to saved extent
        ax.axis(axis_extent)
    except Exception:  # noqa
        _log_brdrq_warning("Could not draw the brdrQ map")
    return ax


def show_map(
    dict_results: dict[any, dict[float, ProcessResult]],
    dict_thematic,
    dict_reference,
):
    """
    Show results on a map
    """
    plt = _pyplot()

    dict_results_by_distance = {}
    for theme_id, dist_result in dict_results.items():
        for rel_dist, processresults in dist_result.items():
            dict_results_by_distance.setdefault(rel_dist, {})[theme_id] = processresults

    len_series = len(dict_results_by_distance.keys())
    i = 0
    # Plot data in subplots
    len_series_half = ceil(len_series / 2)  # calculate half of the length of the series
    for dist in dict_results_by_distance:
        ax = plt.subplot(len_series_half, 2, i + 1)
        ax = _make_map(
            ax,  # noqa
            dict_results_by_distance[dist],
            dict_thematic,
            dict_reference,
        )
        ax.set_title("Relevant distance (m):" + str(dist))
        i = i + 1
    # Adjust layout
    # plt.tight_layout()
    # Show figure
    plt.show(block=False)


def plot_series(
    series,
    dictionary,
    xlabel="relevant distance (m)",
    ylabel="difference (m²)",
    title="Relevant distance vs difference",
):
    plt = _pyplot()

    for key in dictionary:
        if len(dictionary[key]) == len(series):
            lst_diffs = list(dictionary[key].values())
            plt.plot(series, lst_diffs, label=str(key))
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.title(title)
    # plt.legend()
    plt.show(block=False)
    return


def get_valid_layer(layer_id_or_name):
    """
    Checks if the layer_id exists in the current project.
    Returns the layer object if valid, otherwise returns None.
    """
    if (
        layer_id_or_name is None or
        not layer_id_or_name or
        layer_id_or_name == -1 or
        not isinstance(layer_id_or_name, str)
    ):
        return None
    project = QgsProject.instance()
    # Zoek de laag in het huidige project
    layer = project.mapLayer((layer_id_or_name))

    # Controleer of de laag echt is gevonden en 'valid' is (bijv. bronbestand niet verwijderd)
    if layer and layer.isValid():
        return layer

    return None


def _processresult_to_dicts(processresult):
    """
    Transforms a dictionary with all ProcessResults to individual dictionaries of the
    results
    Args:
        processresult:

    Returns:

    """
    results = {}
    results_diff = {}
    results_diff_plus = {}
    results_diff_min = {}
    results_relevant_intersection = {}
    results_relevant_diff = {}
    for key, result in processresult.items():
        results[key] = result["result"]
        results_diff[key] = result["result_diff"]
        results_diff_plus[key] = result["result_diff_plus"]
        results_diff_min[key] = result["result_diff_min"]
        results_relevant_intersection[key] = result["result_relevant_intersection"]
        results_relevant_diff[key] = result["result_relevant_diff"]

    return (
        results,
        results_diff,
        results_diff_plus,
        results_diff_min,
        results_relevant_intersection,
        results_relevant_diff,
    )


def get_original_geometry(feature, fieldname):
    """
    Tries to read the original wkt string form a feature (if exists). Else the feature-geometry is returned
    """
    try:
        if fieldname not in feature.fields().names():
            return None
        wkt = feature[fieldname]
        if not isinstance(wkt, str) or not wkt.strip():
            return None
        original_geometry = QgsGeometry.fromWkt(wkt)
    except Exception:
        return None
    # Invalid WKT (e.g. the text "NULL") gives a null geometry: never use that
    # as "original", it would wipe the geometry on reset.
    if (
        original_geometry is None
        or original_geometry.isNull()
        or original_geometry.isEmpty()
    ):
        return None
    return original_geometry


def save_layer_to_gpkg(layer, gpkg_path, layer_name=None):
    """
    Writes a layer to  (existing) GeoPackage.
    """
    # 1. Clean Path
    path_str = str(Path(gpkg_path))

    # 2. Options
    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "GPKG"
    options.layerName = layer_name if layer_name else layer.name()

    # --- EXPLICIT ENCODING ---
    options.fileEncoding = "UTF-8"

    # CRS from source-layer - default

    # Check if exists
    folder = os.path.dirname(path_str)
    if folder and not os.path.exists(folder):
        os.makedirs(folder, exist_ok=True)
    if Path(path_str).exists():
        options.actionOnExistingFile = QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteLayer
    else:
        options.actionOnExistingFile = QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteFile

    # 3. Write
    return QgsVectorFileWriter.writeAsVectorFormatV3(
        layer, path_str, QgsProject.instance().transformContext(), options
    )


def _as_float(value, default):
    """Numeric attribute value, or default for NULL/non-numeric values."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _evaluation_of_feature(feat):
    try:
        return Evaluation(feat[EVALUATION_FIELD_NAME])
    except Exception:
        return Evaluation.NOT_EVALUATED


def _result_layer_rows(results_layer):
    """Plain-dict rows (input of classify_brdrq_states) for the features of a RESULT layer."""
    stability_available = is_field_in_layer(STABILITY, results_layer)
    rows = []
    for feat in results_layer.getFeatures():
        geom = feat.geometry()
        rows.append(
            {
                "id": feat[ID_THEME_FIELD_NAME],
                "evaluation": _evaluation_of_feature(feat),
                "geometry_empty": geom is None or geom.isEmpty(),
                "stability_available": stability_available,
                "stability": feat[STABILITY] if stability_available else None,
                "area_change": feat[SYMMETRICAL_AREA_CHANGE],
                "area_percentage": feat[SYMMETRICAL_AREA_PERCENTAGE_CHANGE],
            }
        )
    return rows


def classify_brdrq_states(rows, is_polygon, review_percentage=5, per_row=False):
    """
    Pure function: the brdrq_state of every row of a RESULT layer.

    The same rules are used for the RESULT layer (column brdrq_state) and the
    CORRECTION layer, so both give the same state for an id [#212].

    rows: list of dicts with the keys id, evaluation (Evaluation), geometry_empty (bool),
    stability_available (bool), stability, area_change, area_percentage.
    per_row=False: all rows with the same id get one state (several rows for an id
    means several predictions: to_review, unless to_update). per_row=True: every row
    gets its own state (PREDICTION_STRATEGY=ALL).
    Returns a list with one state string (BrdrQState value) per row.
    """
    flags = []  # per row: set of "align", "review", "not_changed"
    for row in rows:
        f = set()
        evaluation = row["evaluation"]
        stable = row.get("stability_available", False)
        if evaluation == Evaluation.NO_CHANGE:
            f.add("not_changed")
        elif evaluation in (
            Evaluation.EQUALITY_BY_ID,
            Evaluation.EQUALITY_BY_FULL_REFERENCE,
            Evaluation.EQUALITY_BY_ID_AND_FULL_REFERENCE,
        ):
            pass
        elif row["geometry_empty"]:
            f.add("align")
        elif not is_polygon and stable:
            f.add("review" if row["stability"] else "align")
        elif stable and not row["stability"]:
            f.add("align")
        elif _as_float(row["area_percentage"], 0.0) > review_percentage:
            f.add("review")
        elif _as_float(row["area_change"], 0.0) < 0.01:
            f.add("not_changed")
        flags.append(f)

    if not per_row:
        by_id = {}
        for row, f in zip(rows, flags):
            by_id.setdefault(row["id"], []).append(f)
        merged = {}
        for key, fl in by_id.items():
            m = set().union(*fl)
            if len(fl) > 1:
                m.add("review")
            merged[key] = m
        flags = [merged[row["id"]] for row in rows]

    states = []
    for f in flags:
        if "align" in f:
            states.append(str(BrdrQState.TO_UPDATE.value))
        elif "review" in f:
            states.append(str(BrdrQState.TO_REVIEW.value))
        elif "not_changed" in f:
            states.append(str(BrdrQState.NOT_CHANGED.value))
        else:
            states.append(str(BrdrQState.AUTO_UPDATED.value))
    return states


def add_state_fields_to_result_layer(
    result_layer,
    thematic_layer,
    id_theme_brdrq_fieldname,
    review_percentage=5,
    per_row=False,
):
    """
    Append brdrq_state and brdrq_original_wkt to a RESULT layer (after the existing
    columns). The state comes from classify_brdrq_states; brdrq_original_wkt is the
    WKT of the input geometry with the same id. 'to_update' means: the result is not
    applied in the CORRECTION layer [#212, #215].
    """
    if result_layer is None:
        return
    provider = result_layer.dataProvider()
    for field in (
        QgsField(BRDRQ_STATE_FIELDNAME, qgs_field_type_string()),
        QgsField(BRDRQ_ORIGINAL_WKT_FIELDNAME, qgs_field_type_string()),
    ):
        if result_layer.fields().indexFromName(field.name()) == -1:
            if not provider.addAttributes([field]):
                _log_brdrq_warning("Error adding field %s", field.name())
    result_layer.updateFields()
    ix_state = result_layer.fields().indexFromName(BRDRQ_STATE_FIELDNAME)
    ix_wkt = result_layer.fields().indexFromName(BRDRQ_ORIGINAL_WKT_FIELDNAME)

    original_wkt = {}
    for feat in thematic_layer.getFeatures():
        geom = feat.geometry()
        original_wkt[feat[id_theme_brdrq_fieldname]] = (
            geom.asWkt() if geom is not None and not geom.isNull() else None
        )

    rows = _result_layer_rows(result_layer)
    states = classify_brdrq_states(
        rows, thematic_layer.geometryType() == Qgis.GeometryType.Polygon,
        review_percentage, per_row,
    )
    changes = {}
    for feat, row, state in zip(result_layer.getFeatures(), rows, states):
        attrs = {ix_state: state}
        wkt = original_wkt.get(row["id"])
        if wkt is not None:
            attrs[ix_wkt] = wkt
        changes[feat.id()] = attrs
    provider.changeAttributeValues(changes)
    result_layer.updateFields()


def generate_correction_layer(
    input,
    result,
    correction_layer_name,
    id_theme_brdrq_fieldname,
    workfolder,
    review_percentage=5,
    add_metadata=False,
    remove_existing=True,
):
    """
    Build the CORRECTION layer (not added to the project; the caller does that).

    With remove_existing=True (default) a project layer named
    correction_layer_name is removed first, so the new one replaces it. Pass
    False when the output is not loaded into the project (LOAD_OUTPUT_LAYERS
    off), so existing project layers are left alone [#331].
    """
    source_layer = input
    results_layer = result

    # Copy source layer to gpkg-layers

    if remove_existing:
        remove_layer_by_name(correction_layer_name)

    path = os.path.join(workfolder, GPKG_FILENAME)

    res = save_layer_to_gpkg(source_layer, path, correction_layer_name)
    correction_layer = QgsVectorLayer(
        res[2] + "|layername=" + res[3], correction_layer_name, "ogr"
    )

    geom_type = correction_layer.geometryType()

    # Make a dictionary with ID to geometry from the resultslayer
    id_geom_map = {}
    id_diff_index_map = {}
    id_diff_perc_index_map = {}
    id_metadata_map = {}
    id_evaluation_map = {}
    has_metadata_field = results_layer.fields().indexFromName(METADATA_FIELD_NAME) >= 0
    for feat in results_layer.getFeatures():
        key = feat[ID_THEME_FIELD_NAME]
        id_geom_map[key] = feat.geometry()
        if add_metadata:
            # A RESULT without any metadata (e.g. no feature evaluated) has no
            # brdr_metadata column: the CORRECTION layer gets NULL.
            id_metadata_map[key] = (feat[METADATA_FIELD_NAME] if has_metadata_field else None)
        id_diff_index_map[key] = feat[SYMMETRICAL_AREA_CHANGE]
        id_diff_perc_index_map[key] = feat[SYMMETRICAL_AREA_PERCENTAGE_CHANGE]
        id_evaluation_map[key] = _evaluation_of_feature(feat)
    # One state per id (the rules are shared with the RESULT layer)
    rows = _result_layer_rows(results_layer)
    id_state_map = dict(
        zip(
            (row["id"] for row in rows),
            classify_brdrq_states(
                rows, geom_type == Qgis.GeometryType.Polygon, review_percentage
            ),
        )
    )

    # 4. Update geometries in duplicated layer
    fields_to_add = [
        QgsField(METADATA_FIELD_NAME, qgs_field_type_string()),
        QgsField(EVALUATION_FIELD_NAME, qgs_field_type_string()),
        QgsField(BRDRQ_STATE_FIELDNAME, qgs_field_type_string()),
        QgsField(BRDRQ_ORIGINAL_WKT_FIELDNAME, qgs_field_type_string()),
        QgsField(SYMMETRICAL_AREA_CHANGE, qgs_field_type_double()),
        QgsField(SYMMETRICAL_AREA_PERCENTAGE_CHANGE, qgs_field_type_double()),
    ]

    # Iterate fields
    for field in fields_to_add:
        # Check if exists
        if correction_layer.fields().indexFromName(field.name()) == -1:
            if not correction_layer.dataProvider().addAttributes([field]):
                _log_brdrq_warning("Error adding field %s", field.name())

    # Update Fields-cache
    correction_layer.updateFields()
    field_idx = {
        METADATA_FIELD_NAME: correction_layer.fields().indexFromName(METADATA_FIELD_NAME),
        EVALUATION_FIELD_NAME: correction_layer.fields().indexFromName(EVALUATION_FIELD_NAME),
        BRDRQ_STATE_FIELDNAME: correction_layer.fields().indexFromName(BRDRQ_STATE_FIELDNAME),
        BRDRQ_ORIGINAL_WKT_FIELDNAME: correction_layer.fields().indexFromName(BRDRQ_ORIGINAL_WKT_FIELDNAME),
        SYMMETRICAL_AREA_CHANGE: correction_layer.fields().indexFromName(SYMMETRICAL_AREA_CHANGE),
        SYMMETRICAL_AREA_PERCENTAGE_CHANGE: correction_layer.fields().indexFromName(SYMMETRICAL_AREA_PERCENTAGE_CHANGE),
    }

    attr_changes = {}
    geometry_changes = {}
    for feat in correction_layer.getFeatures():
        theme_id = feat[id_theme_brdrq_fieldname]
        provider_fid = feat.id()

        if theme_id not in id_geom_map:
            # No result for this feature (e.g. empty geometry or empty id):
            # keep the original geometry and mark it for manual handling.
            attrs = {
                field_idx[EVALUATION_FIELD_NAME]: str(Evaluation.NOT_EVALUATED.value),
                field_idx[SYMMETRICAL_AREA_CHANGE]: -1,
                field_idx[SYMMETRICAL_AREA_PERCENTAGE_CHANGE]: -1,
                field_idx[BRDRQ_ORIGINAL_WKT_FIELDNAME]: feat.geometry().asWkt(),
                field_idx[BRDRQ_STATE_FIELDNAME]: str(BrdrQState.TO_UPDATE.value),
            }
            attr_changes[provider_fid] = attrs
            continue
        diff_value = id_diff_index_map[theme_id]
        diff_perc_value = id_diff_perc_index_map[theme_id]

        state = id_state_map[theme_id]
        if state == str(BrdrQState.TO_UPDATE.value):
            diff_value = -1
            diff_perc_value = -1
        else:
            geometry_changes[provider_fid] = id_geom_map[theme_id]

        attrs = {
            field_idx[EVALUATION_FIELD_NAME]: str(id_evaluation_map[theme_id].value),
            field_idx[SYMMETRICAL_AREA_CHANGE]: diff_value,
            field_idx[SYMMETRICAL_AREA_PERCENTAGE_CHANGE]: diff_perc_value,
            field_idx[BRDRQ_ORIGINAL_WKT_FIELDNAME]: feat.geometry().asWkt(),
            field_idx[BRDRQ_STATE_FIELDNAME]: state,
        }
        if add_metadata:
            # Text, or a dict for an existing JSON field of the thematic layer.
            attrs[field_idx[METADATA_FIELD_NAME]] = metadata_to_field_value(
                id_metadata_map[theme_id],
                correction_layer.fields().field(METADATA_FIELD_NAME),
            )
        attr_changes[provider_fid] = attrs

    provider = correction_layer.dataProvider()
    provider.changeAttributeValues(attr_changes)
    if geometry_changes:
        provider.changeGeometryValues(geometry_changes)

    style_outputlayer(correction_layer, BRDRQ_STATE_FIELDNAME)
    return correction_layer


def split_not_changed_ids(rows, states, include_not_evaluated=False):
    """
    Pure function: split the ids of a RESULT layer in 'not changed' and 'changed'.

    rows / states: the input and output of classify_brdrq_states. An id is not
    changed when every row of that id has state not_changed. With
    include_not_evaluated=True (GRB Updater) a row with evaluation not_evaluated
    (feature not affected by GRB changes) counts as not changed as well [#228].
    Returns (not_changed_ids, changed_ids): two lists of ids, in order of first appearance.
    """
    not_changed_state = str(BrdrQState.NOT_CHANGED.value)
    unchanged_by_id = {}
    for row, state in zip(rows, states):
        unchanged = state == not_changed_state or (
            include_not_evaluated and row["evaluation"] == Evaluation.NOT_EVALUATED
        )
        unchanged_by_id[row["id"]] = unchanged_by_id.get(row["id"], True) and unchanged
    not_changed = [key for key, value in unchanged_by_id.items() if value]
    changed = [key for key, value in unchanged_by_id.items() if not value]
    return not_changed, changed


def not_changed_summary_message(not_changed_count, thematic_count):
    """Log line with the number of unchanged and changed features."""
    return (
        f"Not changed: {not_changed_count} of {thematic_count} features, "
        f"changed: {thematic_count - not_changed_count}."
    )


def generate_not_changed_layer(
    thematic,
    result,
    id_theme_brdrq_fieldname,
    layer_name,
    workfolder,
    review_percentage=5,
    per_row=False,
    include_not_evaluated=False,
    remove_existing=True,
):
    """
    Build the NOT_CHANGED layer: the thematic features (original attributes and
    geometry) whose brdrq_state in the RESULT layer is not_changed [#228].

    Not added to the project; the caller does that. include_not_evaluated: see
    split_not_changed_ids (GRB Updater). With remove_existing=False a project layer
    with the same name is left alone (LOAD_OUTPUT_LAYERS off, see #331).
    Returns (layer, not_changed_count, thematic_count).
    """
    rows = _result_layer_rows(result)
    states = classify_brdrq_states(
        rows,
        thematic.geometryType() == Qgis.GeometryType.Polygon,
        review_percentage,
        per_row,
    )
    not_changed_ids, _changed_ids = split_not_changed_ids(
        rows, states, include_not_evaluated
    )
    not_changed_ids = set(not_changed_ids)

    if remove_existing:
        remove_layer_by_name(layer_name)

    subset = QgsVectorLayer(
        f"{QgsWkbTypes.displayString(thematic.wkbType())}?crs={thematic.crs().authid()}",
        layer_name,
        "memory",
    )
    subset.dataProvider().addAttributes(list(thematic.fields()))
    subset.updateFields()
    thematic_count = 0
    features = []
    for feat in thematic.getFeatures():
        thematic_count += 1
        if feat[id_theme_brdrq_fieldname] in not_changed_ids:
            features.append(feat)
    subset.dataProvider().addFeatures(features)

    path = os.path.join(workfolder, GPKG_FILENAME)
    res = save_layer_to_gpkg(subset, path, layer_name)
    layer = QgsVectorLayer(res[2] + "|layername=" + res[3], layer_name, "ogr")
    return layer, len(features), thematic_count


def style_outputlayer(layer, field_name):
    # Determine the geometry type (Point=0, Line=1, Polygon=2)
    geom_type = layer.geometryType()
    fill_alpha = 35  # 0-255, keep fill very transparent

    # Configuration for each state
    state_config = {
        str(BrdrQState.NOT_CHANGED.value): {
            "color": "#b2df8a",
            "width": "0.8",
            "size": "2.0",
        },
        str(BrdrQState.AUTO_UPDATED.value): {
            "color": "green",
            "width": "0.8",
            "size": "3.0",
        },
        str(BrdrQState.MANUAL_UPDATED.value): {
            "color": "blue",
            "width": "0.8",
            "size": "3.0",
        },
        str(BrdrQState.TO_REVIEW.value): {
            "color": "orange",
            "width": "0.8",
            "size": "4.0",
        },
        str(BrdrQState.TO_UPDATE.value): {
            "color": "red",
            "width": "0.8",
            "size": "4.0",
        },
    }

    categories = []

    for value, settings in state_config.items():
        if geom_type == Qgis.GeometryType.Polygon:
            fill_color = QColor(settings["color"])
            symbol = QgsFillSymbol.createSimple(
                {
                    "outline_color": settings["color"],
                    "outline_style": "solid",
                    "outline_width": settings["width"],
                    "color": f"{fill_color.red()},{fill_color.green()},{fill_color.blue()},{fill_alpha}",
                }
            )
        elif geom_type == Qgis.GeometryType.Line:
            symbol = QgsLineSymbol.createSimple(
                {
                    "line_color": settings["color"],
                    "line_style": "solid",
                    "line_width": settings["width"],
                }
            )
        elif geom_type == Qgis.GeometryType.Point:
            # Point settings: colored circle with a white outline for contrast
            symbol = QgsMarkerSymbol.createSimple(
                {
                    "name": "circle",
                    "color": settings["color"],
                    "outline_color": "white",
                    "size": settings["size"],
                    "outline_width": "0.4",
                }
            )
        else:
            continue

        categories.append(QgsRendererCategory(value, symbol, value))

    # Apply the Categorized Renderer
    renderer = QgsCategorizedSymbolRenderer(field_name, categories)
    layer.setRenderer(renderer)
    # Blend mode keeps aerial/base map readable while preserving correction colors.
    try:
        layer.setBlendMode(QPainter.CompositionMode.CompositionMode_Multiply)
    except Exception:
        with contextlib.suppress(Exception):
            composition_mode = getattr(QPainter, "CompositionMode", None)
            if composition_mode is not None and hasattr(
                composition_mode, "CompositionMode_Multiply"
            ):
                layer.setBlendMode(composition_mode.CompositionMode_Multiply)
            elif composition_mode is not None and hasattr(
                composition_mode, "CompositionMode_Overlay"
            ):
                layer.setBlendMode(composition_mode.CompositionMode_Overlay)
            elif composition_mode is not None and hasattr(
                composition_mode, "Multiply"
            ):
                layer.setBlendMode(composition_mode.Multiply)
            elif composition_mode is not None and hasattr(
                composition_mode, "Overlay"
            ):
                layer.setBlendMode(composition_mode.Overlay)
    layer.triggerRepaint()


def get_reference_params(ref, layer_reference, id_reference_fieldname, thematic_crs):

    source = reference_registry.source_by_label(ref)
    if source is None or source.kind == reference_registry.KIND_WFS:
        raise ReferenceSourceError(
            f"Reference source '{ref}' was removed or is not enabled."
        )
    ref_id = source.param
    kind = source.kind
    if kind == reference_registry.KIND_GRB:
        selected_reference = GRBType[ref_id]
        layer_reference_name = GRBType[ref_id].name
        ref_suffix = str(ref_id)
    elif kind == reference_registry.KIND_ADPF:
        selected_reference = ref
        layer_reference_name = ref
        ref_suffix = str(ref_id)
    elif kind in (
        reference_registry.KIND_BE,
        reference_registry.KIND_OSM,
        reference_registry.KIND_NL,
    ):
        selected_reference = ref
        layer_reference_name = ref
        ref_suffix = str(ref)
    else:
        selected_reference = 0
        if (
            layer_reference is None or
            id_reference_fieldname is None or
            str(id_reference_fieldname) == "NULL"
        ):
            raise QgsProcessingException(
                "Please choose a REFERENCELAYER from the table of contents, and the associated unique REFERENCE ID"
            )
        layer_reference_name = layer_reference.name()
        ref_suffix = PREFIX_LOCAL_LAYER + "_" + layer_reference_name
        # A reference in another CRS is reprojected to the thematic CRS during
        # the reference preparation; only a reference without CRS is refused.
        if not layer_reference.sourceCrs().isValid():
            raise QgsProcessingException(
                "The reference layer has no CRS. Please define its CRS "
                "(with units in meter, f.e. for Belgium EPSG:31370 or EPSG:3812)."
            )
    return selected_reference, layer_reference_name, ref_suffix


def reference_features_near_geometry(
    layer_reference, id_reference_fieldname, geometry, crs, distance
):
    """Reference geometries of a local layer within `distance` of `geometry`.

    `geometry` and `distance` are in `crs` (the thematic CRS). A reference layer
    in another CRS is reprojected on the fly, as the bulk tools do: the request
    gets `crs` as destination CRS, so QGIS transforms the search rectangle to
    the reference CRS for the spatial filter and returns the features in `crs`.
    A reference layer without a valid CRS is refused (QgsProcessingException).

    Returns a dict {reference id: shapely geometry in `crs`}.
    """
    if not layer_reference.sourceCrs().isValid():
        raise QgsProcessingException(
            "The reference layer has no CRS. Please define its CRS "
            "(with units in meter, f.e. for Belgium EPSG:31370 or EPSG:3812)."
        )
    target_crs = QgsCoordinateReferenceSystem(crs)
    search_extent = geometry.buffer(distance, 5).boundingBox()
    request = QgsFeatureRequest().setFilterRect(search_extent)
    if layer_reference.sourceCrs() != target_crs:
        request.setDestinationCrs(target_crs, QgsProject.instance().transformContext())
    dict_reference = {}
    for ref_feat in layer_reference.getFeatures(request):
        ref_geom = ref_feat.geometry()
        if ref_geom is None or ref_geom.isEmpty():
            continue
        if ref_geom.distance(geometry) <= distance:
            id_reference = ref_feat.attribute(id_reference_fieldname)
            dict_reference[id_reference] = geom_qgis_to_shapely(ref_geom)
    return dict_reference



# --- User-defined WFS references (FeatureAligner only) -----------------------
# A WFS layer of the QGIS project can be saved as a named reference option.
# The entries live in the QGIS user settings (they survive a restart) and are
# appended AFTER the built-in options, so the indexes of ENUM_REFERENCE_OPTIONS
# (stored in models/settings of the bulk tools) never change.
PREFIX_WFS_REFERENCE = "WFS"
USER_WFS_SETTINGS_KEY = "brdrq/user_wfs_references"
WFS_PROVIDER = "WFS"


def user_wfs_option_label(name):
    """Label of a saved WFS reference in the reference combobox."""
    return PREFIX_WFS_REFERENCE + " - " + str(name).strip()


def get_user_wfs_references():
    """Saved WFS references: list of dicts with name, source, provider and
    id_field. Corrupt or incomplete entries are skipped."""
    raw = QgsSettings().value(USER_WFS_SETTINGS_KEY, "")
    try:
        entries = json.loads(raw) if raw else []
    except (TypeError, ValueError):
        return []
    result = []
    if not isinstance(entries, list):
        return result
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        if not all(
            isinstance(entry.get(k), str) and entry.get(k).strip()
            for k in ("name", "source", "id_field")
        ):
            continue
        result.append(
            {
                "id": str(entry.get("id") or "").strip(),
                "name": entry["name"].strip(),
                "source": entry["source"],
                "provider": entry.get("provider") or WFS_PROVIDER,
                "id_field": entry["id_field"],
            }
        )
    if any(not e["id"] for e in result):
        # Entries of an earlier version have no id yet: give them one (once).
        for e in result:
            e["id"] = e["id"] or uuid.uuid4().hex
        _set_user_wfs_references(result)
    _sync_user_wfs_sources(result)
    return result


def user_wfs_key(entry):
    """Stable registry key of a saved WFS reference (survives a rename)."""
    return reference_registry.WFS_KEY_PREFIX + entry["id"]


def _sync_user_wfs_sources(entries):
    """Make the saved WFS references available in the reference registry (a
    new one gets the next free index; indexes are never reused)."""
    for entry in entries:
        key = user_wfs_key(entry)
        label = user_wfs_option_label(entry["name"])
        current = reference_registry.available_source(key)
        if current is None or current.label != label:
            reference_registry.register_source(
                key, label, reference_registry.KIND_WFS, entry["name"]
            )


def _set_user_wfs_references(entries):
    QgsSettings().setValue(USER_WFS_SETTINGS_KEY, json.dumps(entries))


def add_user_wfs_reference(name, source, id_field, provider=WFS_PROVIDER):
    """Save (or replace, same name) a WFS reference. Returns its option label."""
    name = str(name or "").strip()
    if not name:
        raise ValueError("Please give the WFS reference a name.")
    if not source:
        raise ValueError("The WFS layer has no data source.")
    if not id_field or str(id_field) == "NULL":
        raise ValueError("Please choose the unique ID field of the WFS layer.")
    existing = get_user_wfs_references()
    previous = next((e for e in existing if e["name"] == name), None)
    entries = [e for e in existing if e["name"] != name]
    entries.append(
        {
            "id": previous["id"] if previous else uuid.uuid4().hex,
            "name": name,
            "source": source,
            "provider": provider or WFS_PROVIDER,
            "id_field": str(id_field),
        }
    )
    _set_user_wfs_references(entries)
    _sync_user_wfs_sources(entries)
    return user_wfs_option_label(name)


def remove_user_wfs_reference(name):
    """Remove a saved WFS reference by name or option label. Returns True when
    an entry was removed."""
    name = str(name or "").strip()
    entries = get_user_wfs_references()
    kept = [
        e
        for e in entries
        if e["name"] != name and user_wfs_option_label(e["name"]) != name
    ]
    if len(kept) == len(entries):
        return False
    _set_user_wfs_references(kept)
    for entry in entries:
        if entry not in kept:
            # Tombstone: the index stays reserved and is never handed out again.
            reference_registry.unregister_source(user_wfs_key(entry))
    return True


def get_user_wfs_reference_by_label(label):
    """The saved entry belonging to a reference option label, or None."""
    for entry in get_user_wfs_references():
        if user_wfs_option_label(entry["name"]) == label:
            return entry
    return None


def get_reference_option_labels(enabled_only=False, settings=None):
    """The reference options of the FeatureAligner: the built-in options (same
    order as ENUM_REFERENCE_OPTIONS, without the reserved placeholders) followed
    by the saved WFS references. With `enabled_only` the sources that the user
    switched off in the brdrQ Settings (Reference sources) are left out.
    Returns a new list."""
    labels = [
        label for label, param in DICT_REFERENCE_OPTIONS.items() if param is not None
    ] + [user_wfs_option_label(e["name"]) for e in get_user_wfs_references()]
    if enabled_only:
        labels = [
            label for label in labels if is_reference_label_enabled(label, settings)
        ]
    return labels


def is_reference_label_enabled(label, settings=None):
    """True when the source behind a reference option label is enabled in the
    brdrQ Settings. A label without a source counts as enabled (nothing to hide)."""
    source = reference_registry.source_by_label(label)
    return source is None or config.is_reference_enabled(source.key, settings)


NOT_ENABLED_REFERENCE_WARNING = (
    "This reference source is switched off in brdrQ > Settings > Reference "
    "sources. It still works for this choice; switch it on again or choose "
    "another source."
)


def enabled_reference_choices(settings=None):
    """[(frozen index, label)] of the reference sources that the Processing
    tools offer: available, enabled, and not FeatureAligner-only (saved WFS).
    The index is the stored value of the Processing enum, never a position in
    this list."""
    return [
        (source.index, source.label)
        for source in reference_registry.all_sources()
        if source.kind != reference_registry.KIND_WFS
        and config.is_reference_enabled(source.key, settings)
    ]


def create_user_wfs_layer(entry):
    """The QGIS WFS layer of a saved reference. It goes through the QGIS WFS
    provider, so QGIS proxy settings, authentication configurations and the
    network timeout keep working. Raises QgsProcessingException with a clear
    message when the service is unreachable or the layer is invalid."""
    layer = QgsVectorLayer(
        entry["source"], entry["name"], entry.get("provider") or WFS_PROVIDER
    )
    if not layer.isValid():
        try:
            provider_error = layer.error().summary()
        except Exception:
            provider_error = ""
        message = (
            f"The WFS reference '{entry['name']}' could not be loaded (service "
            "unreachable, authentication failed or layer no longer available)."
        )
        if provider_error:
            message += f" Service message: {provider_error}"
        raise QgsProcessingException(message)
    if layer.fields().indexOf(entry["id_field"]) == -1:
        raise QgsProcessingException(
            f"The WFS reference '{entry['name']}' has no field "
            f"'{entry['id_field']}' (the unique ID). Remove the entry and add it again."
        )
    return layer


def _layers_from_name_or_layer(layer_or_name):
    """A layer object as-is (it may not be in the project), or for a name the
    layer and its geometry-type splits (name_Point, name_Polygon, ...)."""
    if layer_or_name is None or layer_or_name == "":
        return []
    if isinstance(layer_or_name, str):
        return get_layer_by_name_or_geometry_splits(layer_or_name)
    return [layer_or_name]


def setFilterOnLayer(layername, filter):
    layers = _layers_from_name_or_layer(layername)
    if not layers:
        return False
    results = [layer.setSubsetString(filter) for layer in layers]
    return all(results)


def remove_empty_features_from_diff_layers(layers_to_filter):
    supported_geom_types = [Qgis.GeometryType.Line, Qgis.GeometryType.Polygon]
    filter = (
        "brdr_perimeter != 0"  # we use brdr_perimeter so it works for polygons & lines
    )
    for lyr in layers_to_filter:
        for layer in _layers_from_name_or_layer(lyr):
            try:
                g_type = layer.geometryType()
            except Exception:
                g_type = Qgis.GeometryType.Unknown
            if g_type in supported_geom_types:
                layer.setSubsetString(filter)


def thematic_preparation(input_thematic_layer, relevant_distance, context, feedback):
    input_thematic_name = "thematic_preparation"
    outputs = {}
    # THEMATIC PREPARATION
    context.setInvalidGeometryCheck(QgsFeatureRequest.InvalidGeometryCheck.GeometryNoCheck)

    outputs[input_thematic_name + "_fixed"] = processing.run(
        "native:fixgeometries",
        {
            "INPUT": input_thematic_layer,
            "METHOD": 1,
            "OUTPUT": QgsProcessing.TEMPORARY_OUTPUT,
        },
        context=context,
        feedback=feedback,
        is_child_algorithm=True,
    )
    thematic = context.getMapLayer(outputs[input_thematic_name + "_fixed"]["OUTPUT"])
    # set CRS for the calculations, based on the THEMATIC input layer
    source_crs = thematic.sourceCrs()
    crs = source_crs.authid()
    if not source_crs.isValid() or crs is None or str(crs) in ("", "NULL"):
        raise QgsProcessingException(
            "Thematic layer does not have a defined CRS attached to it. "
            "Please define a CRS to the Thematic layer, with units in meter (f.e. For Belgium in EPSG:31370 or EPSG:3812)"
        )
    if source_crs.isGeographic():
        raise QgsProcessingException(
            f"Thematic layer uses a geographic CRS ({crs}, units: degrees). brdrQ "
            "works with distances in meter: reproject the layer to a projected CRS "
            "(f.e. For Belgium EPSG:31370 or EPSG:3812) and run the tool again."
        )
    outputs[input_thematic_name + "_dropMZ"] = processing.run(
        "native:dropmzvalues",
        {
            "INPUT": thematic,
            "DROP_M_VALUES": True,
            "DROP_Z_VALUES": True,
            "OUTPUT": "TEMPORARY_OUTPUT",
        },
        context=context,
        feedback=feedback,
        is_child_algorithm=True,
    )
    thematic = context.getMapLayer(outputs[input_thematic_name + "_dropMZ"]["OUTPUT"])
    # buffer the thematic layer to select all plots around it that are relevant to
    # the calculations
    outputs[input_thematic_name + "_buffered"] = processing.run(
        "native:buffer",
        {
            "INPUT": thematic,
            "DISTANCE": 1.01 * relevant_distance,
            "SEGMENTS": 10,
            "END_CAP_STYLE": 0,
            "JOIN_STYLE": 1,
            "MITRE_LIMIT": 10,
            "DISSOLVE": False,
            "OUTPUT": "TEMPORARY_OUTPUT",
        },
        context=context,
        feedback=feedback,
        is_child_algorithm=True,
    )
    thematic_buffered = context.getMapLayer(
        outputs[input_thematic_name + "_buffered"]["OUTPUT"]
    )
    return thematic, thematic_buffered, crs


from qgis.gui import QgsMapToolIdentifyFeature, QgsMapToolIdentify


class SelectTool(QgsMapToolIdentifyFeature):
    featuresIdentified = pyqtSignal(object)

    def __init__(self, iface, layer):
        self.iface = iface
        self.canvas = self.iface.mapCanvas()
        self.layer = layer
        QgsMapToolIdentifyFeature.__init__(self, self.canvas, self.layer)

    def canvasPressEvent(self, event):
        x, y = map_mouse_event_xy(event)
        identified_features = self.identify(
            x, y, [self.layer], QgsMapToolIdentify.IdentifyMode.TopDownAll
        )
        identified_features = [f.mFeature for f in identified_features]
        self.featuresIdentified.emit(identified_features)


class PolygonSelectTool(QgsMapTool):
    def __init__(self, canvas, layer, on_polygon_finished):
        super().__init__(canvas)
        self.canvas = canvas
        self.layer = layer
        self.on_polygon_finished = on_polygon_finished  # callback functie
        self.points = []
        self.rubber_band = QgsRubberBand(canvas, QgsWkbTypes.GeometryType.PolygonGeometry)
        self.rubber_band.setColor(QColor(255, 0, 0, 100))
        self.rubber_band.setWidth(2)

    def canvasPressEvent(self, event):
        point = self.toMapCoordinates(map_mouse_event_pos(event))
        self.points.append(point)
        self.rubber_band.addPoint(point, True)

    def keyPressEvent(self, event):
        if is_return_or_enter_key(event.key()) and len(self.points) >= 3:
            polygon_geom = QgsGeometry.fromPolygonXY([self.points])
            self.on_polygon_finished(
                polygon_geom, self.layer, self.canvas
            )  # callback aanroepen
            self.reset()

    def canvasDoubleClickEvent(self, event):
        if len(self.points) >= 3:
            polygon_geom = QgsGeometry.fromPolygonXY([self.points])
            self.on_polygon_finished(
                polygon_geom, self.layer, self.canvas
            )  # callback aanroepen
        self.reset()

    def reset(self):
        self.points = []
        self.rubber_band.reset(QgsWkbTypes.GeometryType.PolygonGeometry)


# Saved WFS references are known now: give them their reserved place in the list.
refresh_reference_options(use_remote=False)
