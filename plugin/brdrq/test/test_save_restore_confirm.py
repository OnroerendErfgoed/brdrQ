"""FeatureAligner: Save geometry / Restore original wording, tooltips and the save confirmation (#395)."""

import unittest
from unittest import mock

from processing.core.Processing import Processing
from qgis.PyQt.QtWidgets import QMessageBox
from qgis.core import QgsGeometry, QgsVectorLayer, QgsFeature

from .utilities import get_qgis_app
from .test_config import IsolatedSettingsCase
from .. import brdrq_config as config
from ..brdrq_dockwidget_featurealigner import brdrQDockWidgetFeatureAligner
from ..brdrq_plugin import BrdrQPlugin
from ..brdrq_settings_dialog import BrdrQSettingsDialog

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()


class TestConfirmSaveConfig(IsolatedSettingsCase):
    def test_default_is_true(self):
        self.assertTrue(config.confirm_save(self.settings))

    def test_set_stores_and_emits_once(self):
        config.set_confirm_save(False, self.settings)
        config.set_confirm_save(False, self.settings)
        self.assertFalse(config.confirm_save(self.settings))
        self.assertEqual(self.seen, ["confirm_save"])

    def test_not_written_by_defaults_and_not_a_user_key(self):
        self.assertFalse(config.has_earlier_settings(self.settings))

    def test_settings_dialog_checkbox(self):
        dialog = BrdrQSettingsDialog(None, self.settings)
        self.assertTrue(dialog.check_confirm_save.isChecked())
        dialog.check_confirm_save.setChecked(False)
        dialog.save()
        self.assertFalse(config.confirm_save(self.settings))
        again = BrdrQSettingsDialog(None, self.settings)
        self.assertFalse(again.check_confirm_save.isChecked())


class TestSaveRestoreDock(unittest.TestCase):
    def setUp(self):
        from .test_utils import isolate_reference_settings

        isolate_reference_settings(self)
        self.widget = brdrQDockWidgetFeatureAligner(BrdrQPlugin(IFACE), None)
        self.addCleanup(self.widget.deleteLater)
        self.layer = QgsVectorLayer("Polygon?crs=EPSG:31370", "my layer", "memory")
        self.widget.layer = self.layer

    def _patch_actions(self):
        stack = []
        for name, value in (
            ("_prepare_current_feature_for_geometry_action", True),
            ("_refresh_feature_table_without_realign", None),
        ):
            p = mock.patch.object(self.widget, name, return_value=value)
            p.start()
            self.addCleanup(p.stop)
        change = mock.patch.object(self.widget, "_change_geometry")
        reset = mock.patch.object(self.widget, "_reset_geometry")
        stack.append(change.start())
        stack.append(reset.start())
        self.addCleanup(change.stop)
        self.addCleanup(reset.stop)
        return stack

    def test_texts_full_and_compact_without_asterisk(self):
        widget = self.widget
        widget.resize(500, 900)
        widget._apply_compact_button_texts()
        self.assertEqual(widget.pushButton_save.text(), "Save geometry")
        self.assertEqual(widget.pushButton_reset.text(), "Restore original")
        widget.resize(300, 900)
        widget._apply_compact_button_texts()
        self.assertEqual(widget.pushButton_save.text(), "Save")
        self.assertEqual(widget.pushButton_reset.text(), "Restore")
        for text in list(widget._button_texts_full.values()) + list(
            widget._button_texts_compact.values()
        ):
            self.assertNotIn("*", text)

    def test_tooltips(self):
        save = self.widget.pushButton_save.toolTip()
        self.assertIn("changes your layer", save)
        self.assertIn("Ctrl+Z", save)
        self.assertIn("original", self.widget.pushButton_reset.toolTip())

    def test_save_cancelled_does_not_save(self):
        change, _ = self._patch_actions()
        with mock.patch.object(self.widget, "_confirm_save", return_value=False):
            self.widget.change_geometry()
        change.assert_not_called()

    def test_save_confirmed_saves_once(self):
        change, _ = self._patch_actions()
        with mock.patch.object(self.widget, "_confirm_save", return_value=True):
            self.widget.change_geometry()
        change.assert_called_once_with(self.layer)

    def test_no_dialog_when_confirmation_is_off(self):
        config.set_confirm_save(False)
        change, _ = self._patch_actions()
        with mock.patch.object(QMessageBox, "exec") as dialog:
            self.widget.change_geometry()
        dialog.assert_not_called()
        change.assert_called_once()

    def test_dialog_asked_by_default_and_cancel_keeps_layer(self):
        change, _ = self._patch_actions()
        with mock.patch.object(
            QMessageBox, "exec", return_value=QMessageBox.StandardButton.Cancel
        ) as dialog:
            self.widget.change_geometry()
        dialog.assert_called_once()
        change.assert_not_called()
        self.assertTrue(config.confirm_save())

    def test_do_not_ask_again_switches_confirmation_off(self):
        change, _ = self._patch_actions()

        def accept_with_check(box):
            box.checkBox().setChecked(True)
            return QMessageBox.StandardButton.Save

        with mock.patch.object(QMessageBox, "exec", new=accept_with_check):
            self.widget.change_geometry()
        change.assert_called_once()
        self.assertFalse(config.confirm_save())

    def test_restore_is_never_confirmed(self):
        _, reset = self._patch_actions()
        with mock.patch.object(self.widget, "_confirm_save") as confirm:
            self.widget.reset_geometry()
        confirm.assert_not_called()
        reset.assert_called_once_with(self.layer)

    def test_result_messages(self):
        """Real save and restore of a memory layer: message bar and status line."""
        layer = self.layer
        layer.startEditing()
        feat = QgsFeature(layer.fields())
        feat.setGeometry(QgsGeometry.fromWkt("POLYGON((0 0,0 10,10 10,10 0,0 0))"))
        layer.addFeature(feat)
        layer.commitChanges()
        feature = next(layer.getFeatures())
        widget = self.widget
        widget.feature = feature
        widget.dict_processresults = {
            feature.id(): {
                0.0: {"result": _shapely("POLYGON((0 0,0 10,10 10,10 0,0 0))")},
                1.0: {"result": _shapely("POLYGON((0 0,0 11,11 11,11 0,0 0))")},
            }
        }
        widget.doubleSpinBox.setValue(1.0)
        with mock.patch.object(widget.iface.messageBar(), "pushMessage") as push:
            widget._change_geometry(layer)
            self.assertEqual(
                push.call_args[0][0], "Geometry saved to layer 'my layer'"
            )
            self.assertEqual(
                widget.label_status.text(), "Geometry saved to layer 'my layer'"
            )
            widget.feature = next(layer.getFeatures())
            widget._reset_geometry(layer)
            self.assertEqual(push.call_args[0][0], "Original geometry restored")
            self.assertEqual(widget.label_status.text(), "Original geometry restored")
        self.assertAlmostEqual(next(layer.getFeatures()).geometry().area(), 100.0)


def _shapely(wkt):
    from shapely import wkt as shapely_wkt

    return shapely_wkt.loads(wkt)


if __name__ == "__main__":
    unittest.main()
