# -*- coding: utf-8 -*-
"""
Global brdrQ configuration (the "Settings" window of the brdrQ menu).

The values live in the QGIS user profile (``QgsSettings``) under ``brdrq/``:

- ``brdrq/ui_level``: ``simple`` or ``advanced``
- ``brdrq/show_grb_tools``: show the Flanders (GRB) tools (menu, toolbar, Toolbox)
- ``brdrq/confirm_save``: ask for confirmation before the FeatureAligner saves a geometry
  to the layer (default: yes)
- ``brdrq/reference_enabled``: JSON list of the stable keys of the reference sources that are
  offered in the reference lists (not stored: everything is enabled);
  ``brdrq/reference_known``: JSON list of all keys that existed when it was saved (a source
  that is not in it yet, e.g. a newly added GRB type, is enabled until the user decides)

Every function takes an optional ``settings`` object (anything with the
``value``/``setValue``/``allKeys`` API of ``QSettings``), so tests can use a
temporary file instead of the real QGIS profile.

Other code can react to changes with ``config_signals().changed``; the signal
carries the key that changed (``UI_LEVEL_KEY``, ``SHOW_GRB_TOOLS_KEY``,
``CONFIRM_SAVE_KEY`` or ``REFERENCE_ENABLED_KEY``).
"""

import json

from qgis.PyQt.QtCore import QObject, pyqtSignal
from qgis.core import QgsSettings

SETTINGS_PREFIX = "brdrq"
UI_LEVEL_KEY = "ui_level"
SHOW_GRB_TOOLS_KEY = "show_grb_tools"
CONFIRM_SAVE_KEY = "confirm_save"
REFERENCE_ENABLED_KEY = "reference_enabled"
REFERENCE_KNOWN_KEY = "reference_known"
ALWAYS_ENABLED_REFERENCE_KEYS = ("locref",)  # the local reference layer cannot be switched off

UI_LEVEL_SIMPLE = "simple"
UI_LEVEL_ADVANCED = "advanced"
UI_LEVELS = (UI_LEVEL_SIMPLE, UI_LEVEL_ADVANCED)

# Keys that are written without the user changing anything (a cache), so they
# say nothing about an earlier use of brdrQ.
_NOT_USER_KEYS = (
    f"{SETTINGS_PREFIX}/{UI_LEVEL_KEY}",
    f"{SETTINGS_PREFIX}/{SHOW_GRB_TOOLS_KEY}",
    f"{SETTINGS_PREFIX}/{REFERENCE_ENABLED_KEY}",
    f"{SETTINGS_PREFIX}/{REFERENCE_KNOWN_KEY}",
    f"{SETTINGS_PREFIX}/adpf_years",
)


class BrdrQConfigSignals(QObject):
    """Carries the change signal of the configuration."""

    changed = pyqtSignal(str)


_signals = None


def config_signals():
    """The shared signal object; ``changed(key)`` is emitted after a setter changed a value."""
    global _signals
    if _signals is None:
        _signals = BrdrQConfigSignals()
    return _signals


def _settings(settings=None):
    return settings if settings is not None else QgsSettings()


def _full_key(key):
    return f"{SETTINGS_PREFIX}/{key}"


def _to_bool(value, default):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() not in ("false", "0", "no", "")
    if value is None:
        return default
    return bool(value)


def has_earlier_settings(settings=None):
    """True when the profile holds brdrQ settings of an earlier version.

    That is any stored key that starts with ``brdrq`` (``brdrq/...``, but also
    ``brdrqfeaturealigner/...``), except the keys of this module and the
    automatic years cache.
    """
    s = _settings(settings)
    for key in s.allKeys():
        if key.lower().startswith(SETTINGS_PREFIX) and key not in _NOT_USER_KEYS:
            return True
    return False


def get_ui_level(settings=None):
    """``simple`` or ``advanced``.

    Without a stored value: ``advanced`` for a profile that already has brdrQ
    settings (existing users keep the current look), else ``simple``.
    """
    s = _settings(settings)
    value = s.value(_full_key(UI_LEVEL_KEY), None)
    if isinstance(value, str) and value.strip().lower() in UI_LEVELS:
        return value.strip().lower()
    return UI_LEVEL_ADVANCED if has_earlier_settings(s) else UI_LEVEL_SIMPLE


def is_advanced(settings=None):
    return get_ui_level(settings) == UI_LEVEL_ADVANCED


def show_grb_tools(settings=None):
    """Show the Flanders (GRB) tools (default: yes)."""
    return _to_bool(_settings(settings).value(_full_key(SHOW_GRB_TOOLS_KEY), True), True)


def confirm_save(settings=None):
    """Ask for confirmation before the FeatureAligner saves a geometry (default: yes)."""
    return _to_bool(_settings(settings).value(_full_key(CONFIRM_SAVE_KEY), True), True)


def set_ui_level(level, settings=None):
    """Store the UI level and emit ``changed`` when it differs from the current one."""
    if level not in UI_LEVELS:
        raise ValueError(f"UI level must be one of {UI_LEVELS}, not {level!r}")
    s = _settings(settings)
    changed = get_ui_level(s) != level
    s.setValue(_full_key(UI_LEVEL_KEY), level)
    if changed:
        config_signals().changed.emit(UI_LEVEL_KEY)


def set_show_grb_tools(show, settings=None):
    """Store the GRB tools switch and emit ``changed`` when it differs from the current one."""
    show = bool(show)
    s = _settings(settings)
    changed = show_grb_tools(s) != show
    s.setValue(_full_key(SHOW_GRB_TOOLS_KEY), show)
    if changed:
        config_signals().changed.emit(SHOW_GRB_TOOLS_KEY)


def set_confirm_save(ask, settings=None):
    """Store the save-confirmation switch and emit ``changed`` when it differs from the current one."""
    ask = bool(ask)
    s = _settings(settings)
    changed = confirm_save(s) != ask
    s.setValue(_full_key(CONFIRM_SAVE_KEY), ask)
    if changed:
        config_signals().changed.emit(CONFIRM_SAVE_KEY)


def _read_key_list(key, settings):
    """A JSON list of strings stored under ``brdrq/<key>``; None when not stored or corrupt."""
    raw = _settings(settings).value(_full_key(key), None)
    if raw in (None, ""):
        return None
    try:
        data = json.loads(raw) if isinstance(raw, str) else list(raw)
    except (TypeError, ValueError):
        return None
    if not isinstance(data, list):
        return None
    return [str(k) for k in data]


def reference_selection(settings=None):
    """``(enabled, known)`` key sets of the reference sources, or None when the user never
    chose (everything is enabled, also sources that are added later)."""
    enabled = _read_key_list(REFERENCE_ENABLED_KEY, settings)
    if enabled is None:
        return None
    known = _read_key_list(REFERENCE_KNOWN_KEY, settings) or []
    return set(enabled), set(known)


def is_reference_enabled(key, settings=None):
    """True when the reference source with this stable key is offered in the reference
    lists. Without a stored choice everything is enabled; a key that the user has not seen
    yet when saving (a newly added source) is enabled too."""
    if key in ALWAYS_ENABLED_REFERENCE_KEYS:
        return True
    selection = reference_selection(settings)
    if selection is None:
        return True
    enabled, known = selection
    return key in enabled or key not in known


def set_reference_enabled(enabled_keys, known_keys, settings=None):
    """Store which reference sources are enabled. ``known_keys`` are all keys that the user
    could see (so a source that shows up later is enabled by default). Emits ``changed``
    when the effective choice differs from the stored one."""
    known = sorted({str(k) for k in known_keys} | set(ALWAYS_ENABLED_REFERENCE_KEYS))
    enabled = sorted(
        ({str(k) for k in enabled_keys} & set(known)) | set(ALWAYS_ENABLED_REFERENCE_KEYS)
    )
    s = _settings(settings)
    previous = reference_selection(s)
    if previous is None:
        changed = set(enabled) != set(known)  # "not stored" means everything enabled
    else:
        changed = previous != (set(enabled), set(known))
    s.setValue(_full_key(REFERENCE_ENABLED_KEY), json.dumps(enabled))
    s.setValue(_full_key(REFERENCE_KNOWN_KEY), json.dumps(known))
    if changed:
        config_signals().changed.emit(REFERENCE_ENABLED_KEY)


def ensure_defaults(settings=None):
    """Store the UI level when it is not stored yet.

    Called when the plugin starts: it fixes the first-run decision (new profile
    -> simple, earlier brdrQ settings -> advanced), because later use of brdrQ
    writes settings of its own and would otherwise turn a new profile into an
    "existing" one.
    """
    s = _settings(settings)
    if s.value(_full_key(UI_LEVEL_KEY), None) not in UI_LEVELS:
        s.setValue(_full_key(UI_LEVEL_KEY), get_ui_level(s))
