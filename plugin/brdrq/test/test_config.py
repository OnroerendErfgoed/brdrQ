import os
import tempfile
import unittest

from qgis.PyQt.QtCore import QSettings

from .utilities import get_qgis_app
from .. import brdrq_config as config
from ..brdrq_settings_dialog import BrdrQSettingsDialog

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()


def _ini_format():
    fmt = getattr(QSettings, "Format", None)
    return getattr(fmt, "IniFormat", None) or QSettings.IniFormat


def _user_scope():
    scope = getattr(QSettings, "Scope", None)
    return getattr(scope, "UserScope", None) or QSettings.UserScope


class IsolatedSettingsCase(unittest.TestCase):
    """Gives every test its own settings file; the real QGIS profile is not touched."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = os.path.join(self._tmp.name, "brdrq-test.ini")
        self.settings = QSettings(self.path, _ini_format())
        self.seen = []
        config.config_signals().changed.connect(self.seen.append)
        self.addCleanup(config.config_signals().changed.disconnect, self.seen.append)


class TestConfigRoundTrip(IsolatedSettingsCase):
    def test_fresh_profile_is_simple_and_shows_grb(self):
        self.assertEqual(config.get_ui_level(self.settings), "simple")
        self.assertFalse(config.is_advanced(self.settings))
        self.assertTrue(config.show_grb_tools(self.settings))

    def test_profile_with_earlier_brdrq_settings_is_advanced(self):
        self.settings.setValue("brdrqfeaturealigner/max_rel_dist", 5)
        self.assertEqual(config.get_ui_level(self.settings), "advanced")
        self.assertTrue(config.is_advanced(self.settings))

    def test_wfs_references_count_as_earlier_settings(self):
        self.settings.setValue("brdrq/user_wfs_references", "[]")
        self.assertTrue(config.is_advanced(self.settings))

    def test_automatic_years_cache_is_no_earlier_use(self):
        self.settings.setValue("brdrq/adpf_years", "[2024]")
        self.assertEqual(config.get_ui_level(self.settings), "simple")

    def test_round_trip(self):
        config.set_ui_level("advanced", self.settings)
        config.set_show_grb_tools(False, self.settings)
        self.settings.sync()
        again = QSettings(self.path, _ini_format())
        self.assertEqual(config.get_ui_level(again), "advanced")
        self.assertFalse(config.show_grb_tools(again))
        config.set_ui_level("simple", again)
        config.set_show_grb_tools(True, again)
        self.assertEqual(config.get_ui_level(again), "simple")
        self.assertTrue(config.show_grb_tools(again))

    def test_stored_value_wins_over_earlier_settings(self):
        self.settings.setValue("brdrqfeaturealigner/max_rel_dist", 5)
        config.set_ui_level("simple", self.settings)
        self.assertEqual(config.get_ui_level(self.settings), "simple")

    def test_invalid_level_is_refused(self):
        with self.assertRaises(ValueError):
            config.set_ui_level("expert", self.settings)

    def test_ensure_defaults_fixes_the_first_run_decision(self):
        config.ensure_defaults(self.settings)
        # later use of brdrQ writes settings of its own: still simple
        self.settings.setValue("brdrqfeaturealigner/max_rel_dist", 5)
        self.assertEqual(config.get_ui_level(self.settings), "simple")

    def test_ensure_defaults_keeps_existing_users_advanced(self):
        self.settings.setValue("brdrqfeaturealigner/max_rel_dist", 5)
        config.ensure_defaults(self.settings)
        self.settings.remove("brdrqfeaturealigner")
        self.assertEqual(config.get_ui_level(self.settings), "advanced")

    def test_bool_stored_as_text(self):
        self.settings.setValue("brdrq/show_grb_tools", "false")
        self.assertFalse(config.show_grb_tools(self.settings))

    def test_change_signal_only_on_change(self):
        config.set_show_grb_tools(False, self.settings)
        config.set_show_grb_tools(False, self.settings)
        config.set_ui_level("advanced", self.settings)
        self.assertEqual(self.seen, ["show_grb_tools", "ui_level"])


class TestSettingsDialog(IsolatedSettingsCase):
    def test_ok_stores(self):
        dialog = BrdrQSettingsDialog(None, self.settings)
        self.assertEqual(dialog.combo_ui_level.currentData(), "simple")
        self.assertTrue(dialog.check_grb_tools.isChecked())
        dialog.combo_ui_level.setCurrentIndex(dialog.combo_ui_level.findData("advanced"))
        dialog.check_grb_tools.setChecked(False)
        dialog.accept()
        self.assertEqual(config.get_ui_level(self.settings), "advanced")
        self.assertFalse(config.show_grb_tools(self.settings))
        self.assertEqual(self.seen, ["ui_level", "show_grb_tools"])

    def test_cancel_does_not_store(self):
        dialog = BrdrQSettingsDialog(None, self.settings)
        dialog.combo_ui_level.setCurrentIndex(dialog.combo_ui_level.findData("advanced"))
        dialog.check_grb_tools.setChecked(False)
        dialog.reject()
        self.assertEqual(config.get_ui_level(self.settings), "simple")
        self.assertTrue(config.show_grb_tools(self.settings))
        self.assertEqual(self.seen, [])

    def test_dialog_shows_stored_values(self):
        config.set_ui_level("advanced", self.settings)
        config.set_show_grb_tools(False, self.settings)
        dialog = BrdrQSettingsDialog(None, self.settings)
        self.assertEqual(dialog.combo_ui_level.currentData(), "advanced")
        self.assertFalse(dialog.check_grb_tools.isChecked())
