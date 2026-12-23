# -*- coding: utf-8 -*-
"""Registry of the on-the-fly reference sources, with stable keys and indexes.

Every reference source has a stable *key* (``locref``, ``grb:GBG``,
``adpf:slot0``, ``osm:osm_buildings``, ``be:cadastral_parcels``,
``nl:brk:perceel``, ``adpf:year2019``, ``wfs:<uuid>``). The key does not depend
on the position in a list.

The Processing algorithms store the choice as an integer index into
``ENUM_REFERENCE_OPTIONS`` (models, dialog history, settings). That index is a
compatibility contract and must never change meaning:

* The *legacy block* (``LEGACY_KEYS``) is frozen by name, in the order that
  ``ENUM_REFERENCE_OPTIONS`` had when the registry was introduced. It is not
  derived from brdr enums any more.
* Every other source gets an index when it is first registered, from a counter
  that only grows (the *extension block*, persisted in QgsSettings). Indexes are
  never reused; a removed source leaves a tombstone.

This module only knows keys, labels and indexes. The mapping from a source to
brdr loaders/parameters lives in ``brdrq_utils`` (``get_reference_params``).
"""

import json
from dataclasses import dataclass

from qgis.core import QgsProcessingException, QgsSettings

REGISTRY_SETTINGS_KEY = "brdrq/reference_registry"

KEY_LOCREF = "locref"
KIND_LOCREF = "locref"
KIND_GRB = "grb"
KIND_ADPF = "adpf"
KIND_OSM = "osm"
KIND_BE = "be"
KIND_NL = "nl"
KIND_WFS = "wfs"

ADPF_SLOT_COUNT = 5  # `adpf:slot0` (newest year) .. `adpf:slot4`
ADPF_YEAR_KEY_PREFIX = "adpf:year"
WFS_KEY_PREFIX = "wfs:"

# FROZEN. Never insert, remove or reorder entries: the position is the stored
# value of existing models and settings. Append new sources through
# `register_source` (extension block), not here.
LEGACY_KEYS = (
    "locref",
    # GRB (iterated from brdr's GRBType when the registry was introduced)
    "grb:ADP",
    "grb:ANO",
    "grb:Adres",
    "grb:AdresLabel",
    "grb:GBA",
    "grb:GBG",
    "grb:GVL",
    "grb:GVP",
    "grb:IngeschetstGebouw",
    "grb:KNW",
    "grb:LBZ",
    "grb:SBN",
    "grb:SGBG",
    "grb:TRN",
    "grb:WBN",
    "grb:WGA",
    "grb:WGO",
    "grb:WGR",
    "grb:WLAS",
    "grb:WLI",
    "grb:WPI",
    "grb:WRI",
    "grb:WRL",
    "grb:WTI",
    "grb:WTZ",
    "grb:Wegknoop",
    "grb:Wegsegment",
    # ADPF: slot 0 is the newest year, so the year behind a slot shifts
    "adpf:slot0",
    "adpf:slot1",
    "adpf:slot2",
    "adpf:slot3",
    "adpf:slot4",
    # OSM
    "osm:osm_buildings",
    "osm:osm_landuse",
    "osm:osm_streets",
    # BE
    "be:cadastral_parcels",
    # NL (BRKType)
    "nl:brk:kadastralegrens",
    "nl:brk:perceel",
    "nl:brk:openbareruimtenaam",
    "nl:brk:bebouwing",
    "nl:brk:nummeraanduidingreeks",
)
_LEGACY_INDEX = {key: i for i, key in enumerate(LEGACY_KEYS)}


@dataclass(frozen=True)
class ReferenceSource:
    key: str
    label: str
    kind: str
    param: object = None  # kind specific: GRB/BRK enum name, ADPF year, OSM tags, ...
    index: int = -1


class ReferenceSourceError(QgsProcessingException):
    """A reference key/index/label that cannot be resolved (removed, disabled
    or unknown). The message is meant for the user."""


# Sources that are currently available, by key (set by `register_source`).
_SOURCES = {}


def _unavailable_message(what):
    return f"Reference source '{what}' was removed or is not enabled."


def _load_state():
    """Persisted extension block: {"indexes": {key: index}, "removed": [keys],
    "next_index": n}. Corrupt data is treated as empty."""
    state = {"indexes": {}, "removed": [], "next_index": len(LEGACY_KEYS)}
    try:
        raw = QgsSettings().value(REGISTRY_SETTINGS_KEY, "")
        data = json.loads(raw) if raw else {}
        if isinstance(data, dict):
            indexes = {
                str(k): int(v)
                for k, v in (data.get("indexes") or {}).items()
                if int(v) >= len(LEGACY_KEYS) and str(k) not in _LEGACY_INDEX
            }
            state["indexes"] = indexes
            state["removed"] = [
                str(k) for k in (data.get("removed") or []) if str(k) in indexes
            ]
            state["next_index"] = max(
                [int(data.get("next_index") or 0), len(LEGACY_KEYS)]
                + [i + 1 for i in indexes.values()]
            )
    except (TypeError, ValueError, AttributeError):
        pass
    return state


def _save_state(state):
    QgsSettings().setValue(REGISTRY_SETTINGS_KEY, json.dumps(state))


def _index_for_key(key, create=False):
    """Index of a key (legacy block, else the persisted extension block).
    None when unknown and not `create`."""
    if key in _LEGACY_INDEX:
        return _LEGACY_INDEX[key]
    state = _load_state()
    if key in state["indexes"]:
        return state["indexes"][key]
    if not create:
        return None
    index = state["next_index"]
    state["indexes"][key] = index
    state["next_index"] = index + 1
    _save_state(state)
    return index


def register_source(key, label, kind, param=None):
    """Make a source available. A new non-legacy key gets the next free index
    (persisted, never reused); a known key keeps its index, also when it was
    removed before (the tombstone is lifted). Returns the ReferenceSource."""
    key = str(key)
    index = _index_for_key(key, create=True)
    state = _load_state()
    if key in state["removed"]:
        state["removed"].remove(key)
        _save_state(state)
    source = ReferenceSource(key, str(label), kind, param, index)
    _SOURCES[key] = source
    return source


def unregister_source(key):
    """Remove a source. Its index stays reserved (tombstone), so an old model
    fails with a clear message instead of silently using another source.
    Legacy built-in keys cannot be removed. Returns True when it was available."""
    if key in _LEGACY_INDEX:
        raise ValueError(f"The built-in reference source '{key}' cannot be removed.")
    was_available = _SOURCES.pop(key, None) is not None
    state = _load_state()
    if key in state["indexes"] and key not in state["removed"]:
        state["removed"].append(key)
        _save_state(state)
    return was_available


def clear_available_sources(kinds=None):
    """Forget the in-memory sources (of the given kinds). Persisted indexes and
    tombstones are untouched. Used when the built-in sources are rebuilt."""
    for key in [k for k, s in _SOURCES.items() if kinds is None or s.kind in kinds]:
        del _SOURCES[key]


def all_sources():
    """The available sources, ordered by index."""
    return sorted(_SOURCES.values(), key=lambda s: s.index)


def registered_keys():
    """Keys with a persisted extension index (also removed ones)."""
    return list(_load_state()["indexes"])


def is_removed(key):
    return key in _load_state()["removed"]


def source_by_key(key):
    """The available source for a key; ReferenceSourceError when removed,
    not enabled or unknown."""
    source = _SOURCES.get(key)
    if source is None:
        raise ReferenceSourceError(_unavailable_message(key))
    return source


def available_source(key):
    """The available source for a key, or None."""
    return _SOURCES.get(key)


def source_by_label(label):
    for source in _SOURCES.values():
        if source.label == label:
            return source
    return None


def index_of(key):
    """Stored index of a key; ReferenceSourceError for a key that was never
    registered or is not available."""
    return source_by_key(key).index


def key_of(index):
    """Key behind a stored index. Legacy indexes always resolve; an extension
    index only when it was handed out. A removed/unknown source is not checked
    here: use `source_by_index` for that."""
    try:
        index = int(index)
    except (TypeError, ValueError):
        raise ReferenceSourceError(_unavailable_message(index))
    if 0 <= index < len(LEGACY_KEYS):
        return LEGACY_KEYS[index]
    for key, i in _load_state()["indexes"].items():
        if i == index:
            return key
    raise ReferenceSourceError(_unavailable_message(f"#{index}"))


def source_by_index(index):
    """The available source behind a stored index (ReferenceSourceError with a
    clear message when it was removed, is not enabled or never existed)."""
    key = key_of(index)
    source = _SOURCES.get(key)
    if source is None:
        raise ReferenceSourceError(_unavailable_message(key))
    return source


def positional_labels(unusable_kinds=()):
    """Full positional list of option labels for a Processing enum: entry i is
    the label of index i. Indexes without an available source (removed, or a
    built-in that the installed brdr does not know) get a placeholder label, so
    all other indexes keep their place. Sources of `unusable_kinds` (for
    example saved WFS references, which only the FeatureAligner can load) keep
    their index too, with a label that says so. Labels are made unique."""
    sources = {s.index: s for s in _SOURCES.values()}
    if not sources:
        return []
    labels = []
    used = set()
    for index in range(max(sources) + 1):
        source = sources.get(index)
        if source is not None and source.kind in unusable_kinds:
            label = f"(FeatureAligner only: {source.label})"
        elif source is not None:
            label = source.label
        else:
            label = f"(not available: {_key_for_index_or_number(index)})"
        if label in used:
            label = f"{label} [{_key_for_index_or_number(index)}]"
        used.add(label)
        labels.append(label)
    return labels


def _key_for_index_or_number(index):
    try:
        return key_of(index)
    except ReferenceSourceError:
        return f"#{index}"
