import os
import tempfile
import unittest
from unittest import mock

from qgis.PyQt.QtCore import QSettings

from .utilities import get_qgis_app
from .. import brdrq_config as config
from .. import brdrq_settings
from ..brdrq_settings import ADVANCED_ONLY_ROWS, brdrQSettings

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()

BASIC_WIDGETS = (
    "comboBox_referencelayer",
    "mMapLayerComboBox_reference",
    "mFieldComboBox_reference",
    "spinBox_max_relevant_distance",
    "buttonBox_settings",
)


class TestAlignerSettingsUiLevel(unittest.TestCase):
    """FeatureAligner settings dialog: simple/advanced rows (issue #372).

    The UI level lives in a temporary settings file and the dialog's own
    stored values in a dict, so the real QGIS profile is not touched.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.settings = QSettings(
            os.path.join(self._tmp.name, "brdrq-test.ini"), QSettings.Format.IniFormat
        )
        self.store = {}

        def read(prefix, key, fallback, scope="auto"):
            return self.store.get(key, fallback)

        def write(prefix, key, value, scope="both"):
            self.store[key] = value

        for name, new in (
            ("read_setting", read),
            ("write_setting", write),
            ("refresh_reference_options", lambda *a, **k: None),
        ):
            patcher = mock.patch.object(brdrq_settings, name, new)
            patcher.start()
            self.addCleanup(patcher.stop)

    def _dialog(self):
        dialog = brdrQSettings(None, config_settings=self.settings)
        self.addCleanup(dialog.deleteLater)
        # isHidden() is about the widget itself, so it works for a dialog that is not shown
        return dialog

    def _advanced_hidden(self, dialog):
        return all(
            getattr(dialog, label).isHidden() and getattr(dialog, widget).isHidden()
            for label, widget in ADVANCED_ONLY_ROWS
        )

    def _advanced_visible(self, dialog):
        return all(
            not getattr(dialog, label).isHidden()
            and not getattr(dialog, widget).isHidden()
            for label, widget in ADVANCED_ONLY_ROWS
        )

    def test_simple_shows_only_basic_rows(self):
        config.set_ui_level("simple", self.settings)
        dialog = self._dialog()
        self.assertTrue(self._advanced_hidden(dialog))
        for name in BASIC_WIDGETS:
            self.assertFalse(getattr(dialog, name).isHidden(), name)
        self.assertFalse(dialog.label_ui_level_hint.isHidden())
        self.assertIn("basic settings", dialog.label_ui_level_hint.text())

    def test_advanced_shows_everything_without_footer(self):
        config.set_ui_level("advanced", self.settings)
        dialog = self._dialog()
        self.assertTrue(self._advanced_visible(dialog))
        self.assertTrue(dialog.label_ui_level_hint.isHidden())

    def test_hidden_values_unchanged_after_ok(self):
        self.store.update(
            od_strategy="EXCLUDE",
            full_strategy="NO_FULL_REFERENCE",
            partial_snapping_strategy="NO_PREFERENCE",
            threshold_overlap_percentage=73,
            metadata=True,
        )
        config.set_ui_level("simple", self.settings)
        dialog = self._dialog()
        dialog.spinBox_max_relevant_distance.setValue(9)
        dialog.push_settings_ok()
        self.assertEqual(self.store["od_strategy"], "EXCLUDE")
        self.assertEqual(self.store["full_strategy"], "NO_FULL_REFERENCE")
        self.assertEqual(self.store["partial_snapping_strategy"], "NO_PREFERENCE")
        self.assertEqual(self.store["threshold_overlap_percentage"], 73)
        self.assertTrue(self.store["metadata"])
        self.assertEqual(self.store["max_rel_dist"], 9)
        self.assertEqual(dialog.threshold_overlap_percentage, 73)

    def test_advanced_shows_stored_values(self):
        self.store.update(
            od_strategy="EXCLUDE", threshold_overlap_percentage=73, metadata=True
        )
        config.set_ui_level("simple", self.settings)
        dialog = self._dialog()
        config.set_ui_level("advanced", self.settings)
        self.assertEqual(dialog.comboBox_odstrategy.currentText(), "EXCLUDE")
        self.assertEqual(dialog.spinBox_threshold.value(), 73)
        self.assertTrue(dialog.checkBox_metadata.isChecked())

    def test_dialog_follows_level_change_while_open(self):
        config.set_ui_level("simple", self.settings)
        dialog = self._dialog()
        self.assertTrue(self._advanced_hidden(dialog))
        # the change signal is global: the dialog listens to it
        with mock.patch.object(brdrq_settings.brdrq_config, "is_advanced", return_value=True):
            config.config_signals().changed.emit(config.UI_LEVEL_KEY)
        self.assertTrue(self._advanced_visible(dialog))
        self.assertTrue(dialog.label_ui_level_hint.isHidden())
        config.set_ui_level("advanced", self.settings)
        config.set_ui_level("simple", self.settings)
        self.assertTrue(self._advanced_hidden(dialog))

    def test_other_config_keys_are_ignored(self):
        config.set_ui_level("simple", self.settings)
        dialog = self._dialog()
        config.set_show_grb_tools(False, self.settings)
        self.assertTrue(self._advanced_hidden(dialog))


if __name__ == "__main__":
    unittest.main()
