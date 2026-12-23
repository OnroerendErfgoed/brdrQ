import unittest
from unittest import mock

from processing.core.Processing import Processing
from qgis.gui import QgsMapCanvas

from .utilities import get_qgis_app
from ..brdrq_dockwidget_featurealigner import brdrQDockWidgetFeatureAligner
from ..brdrq_plugin import BrdrQPlugin

CANVAS: QgsMapCanvas
QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()


class TestBrdrQDockWidgetFeatureAligner(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        print("setup TestClass")


    @classmethod
    def tearDownClass(cls) -> None:
        print("start tearDown TestClass")
        print("end tearDown TestClass")


    def test_brdrQDockWidgetFeatureAligner(self):
        brdrqplugin = BrdrQPlugin(IFACE)
        widget = brdrQDockWidgetFeatureAligner(brdrqplugin, None)
        widget.get_graphic()
        assert hasattr(widget, "tableFeatures")
        assert hasattr(widget, "tablePredictions")
        assert hasattr(widget, "lineEditFeatureFilter")
        assert widget.tableFeatures.isSortingEnabled()
        assert widget.tablePredictions.isSortingEnabled()



    def test_max_relevant_distance_up_to_100(self):
        brdrqplugin = BrdrQPlugin(IFACE)
        widget = brdrQDockWidgetFeatureAligner(brdrqplugin, None)
        self.assertEqual(
            widget.settingsDialog.spinBox_max_relevant_distance.maximum(), 100
        )

    def test_online_reference_search_area_widened(self):
        """On-the-fly loaders search within their buffer + max relevant distance."""
        from brdr.aligner import Aligner
        from brdr.be.grb.enums import GRBType
        from brdr.be.grb.loader import GRBActualLoader

        brdrqplugin = BrdrQPlugin(IFACE)
        widget = brdrQDockWidgetFeatureAligner(brdrqplugin, None)
        widget.settingsDialog.max_rel_dist = 60
        loader = GRBActualLoader(
            grb_type=GRBType.ADP, aligner=Aligner(crs="EPSG:31370"), partition=1000
        )
        default_buffer = loader.reference_buffer
        self.assertIs(widget._with_search_buffer(loader), loader)
        self.assertEqual(loader.reference_buffer, default_buffer + 60)
        # The class default stays unchanged for other loaders.
        self.assertEqual(GRBActualLoader.reference_buffer, default_buffer)

    def test_saved_wfs_reference_in_settings_dialog(self):
        """A saved WFS reference appears in the reference combobox after the
        built-in options and can be removed again."""
        from .. import brdrq_utils
        from .test_utils import isolate_reference_settings

        isolate_reference_settings(self)
        builtin = list(brdrq_utils.ENUM_REFERENCE_OPTIONS)
        brdrq_utils.add_user_wfs_reference("Test WFS", "url='http://x'", "gml_id")
        brdrqplugin = BrdrQPlugin(IFACE)
        widget = brdrQDockWidgetFeatureAligner(brdrqplugin, None)
        combo = widget.settingsDialog.comboBox_referencelayer
        items = [combo.itemText(i) for i in range(combo.count())]
        self.assertEqual(items[: len(builtin)], builtin)
        self.assertEqual(items[len(builtin):], ["WFS - Test WFS"])
        # adding/removing saved WFS references moved to brdrQ Settings > Reference
        # sources (see test_reference_sources.py)
        self.assertTrue(brdrq_utils.remove_user_wfs_reference("Test WFS"))
        self.assertEqual(brdrq_utils.get_user_wfs_references(), [])


STEP_WIDGETS = {
    "groupBox_step1_layer": ["mMapLayerComboBox"],
    "groupBox_step2_features": [
        "comboBox_selectfeatures",
        "pushButton_select",
        "labelFeatures",
        "lineEditFeatureFilter",
        "tableFeatures",
    ],
    "groupBox_step3_reference": [
        "label_referencelayer",
        "pushButton_settings",
        "label_max_distance",
    ],
    "groupBox_step4_predictions": [
        "tablePredictions",
        "progressBar",
        "label_distance",
        "horizontalSlider",
        "doubleSpinBox",
    ],
    "groupBox_step5_save": ["pushButton_save", "pushButton_reset"],
}
STEP_TITLES = {
    "groupBox_step1_layer": "1. Layer",
    "groupBox_step2_features": "2. Feature(s)",
    "groupBox_step3_reference": "3. Reference & distance",
    "groupBox_step4_predictions": "4. Predictions",
    "groupBox_step5_save": "5. Save",
}


class TestFeatureAlignerSteps(unittest.TestCase):
    """The dock is organised in five numbered steps (#393)."""

    def setUp(self):
        from .test_utils import isolate_reference_settings

        isolate_reference_settings(self)
        self.widget = brdrQDockWidgetFeatureAligner(BrdrQPlugin(IFACE), None)
        self.addCleanup(self.widget.deleteLater)

    def test_five_boxes_in_vertical_order_with_titles(self):
        widget = self.widget
        widget.resize(400, 900)
        widget.show()
        QGISAPP.processEvents()
        ys = []
        for name, title in STEP_TITLES.items():
            box = getattr(widget, name)
            self.assertEqual(box.title(), title)
            ys.append(box.mapTo(widget, box.rect().topLeft()).y())
        self.assertEqual(ys, sorted(ys))
        self.assertEqual(len(set(ys)), 5)

    def test_widgets_live_in_their_step(self):
        for box_name, names in STEP_WIDGETS.items():
            box = getattr(self.widget, box_name)
            for name in names:
                self.assertTrue(box.isAncestorOf(getattr(self.widget, name)), name)

    def test_other_widgets_still_exist(self):
        for name in (
            "textEdit_output",
            "pushButton_grafiek",
            "pushButton_visualisatie",
            "pushButton_select_partial",
            "pushButton_help",
            "wktButton",
            "tableFeatures",
            "tablePredictions",
            "lineEditFeatureFilter",
        ):
            self.assertTrue(hasattr(self.widget, name), name)
        for old in ("label_2", "label_3", "label_4"):
            self.assertFalse(hasattr(self.widget, old), old)

    def test_reference_and_distance_shown_after_start(self):
        widget = self.widget
        dialog = widget.settingsDialog
        dialog.comboBox_referencelayer.setCurrentIndex(1)  # a built-in source
        widget.startDock()
        self.assertNotEqual(dialog.reference_choice, "")
        self.assertIn(dialog.reference_choice, widget.label_referencelayer.text())
        self.assertIn(
            f"{dialog.max_rel_dist} m", widget.label_max_distance.text()
        )
        dialog.max_rel_dist = 17
        widget.add_reference_label()
        self.assertIn("17 m", widget.label_max_distance.text())

    def test_local_layer_reference_label(self):
        from qgis.core import QgsVectorLayer

        widget = self.widget
        layer = QgsVectorLayer("Polygon?crs=EPSG:31370", "my <ref> layer", "memory")
        widget.reference_choice = widget.settingsDialog.comboBox_referencelayer.itemText(
            0
        )
        widget.reference_layer = layer
        widget.add_reference_label()
        self.assertIn("my &lt;ref&gt; layer", widget.label_referencelayer.text())

    def test_reference_label_and_button_open_settings(self):
        widget = self.widget
        with mock.patch.object(widget, "show_settings_dialog") as show:
            widget.label_referencelayer.linkActivated.emit("#settings")
            self.assertEqual(show.call_count, 1)
            widget.pushButton_settings.click()
            self.assertEqual(show.call_count, 2)

    def test_settings_button_text_follows_width(self):
        widget = self.widget
        widget.resize(500, 800)
        widget._apply_compact_button_texts()
        self.assertEqual(widget.pushButton_settings.text(), "Change...")
        widget.resize(300, 800)
        widget._apply_compact_button_texts()
        self.assertEqual(widget.pushButton_settings.text(), "Change")


class TestFeatureAlignerCollapsibleSections(unittest.TestCase):
    """Log and "More tools" are collapsed; a status line keeps the last message (#394)."""

    def setUp(self):
        from .test_utils import isolate_reference_settings

        isolate_reference_settings(self)
        self.widget = self._new_widget()

    def _new_widget(self):
        widget = brdrQDockWidgetFeatureAligner(BrdrQPlugin(IFACE), None)
        self.addCleanup(widget.deleteLater)
        return widget

    def test_collapsed_by_default(self):
        widget = self.widget
        widget.show()
        QGISAPP.processEvents()
        self.assertFalse(widget.textEdit_output.isVisibleTo(widget))
        self.assertFalse(widget.widget_more_tools.isVisibleTo(widget))
        self.assertTrue(widget.label_status.isVisibleTo(widget))
        self.assertFalse(widget.toolButton_log.isChecked())
        self.assertFalse(widget.toolButton_more_tools.isChecked())
        self.assertEqual(widget.toolButton_more_tools.text(), "More tools")

    def test_tools_live_in_more_tools(self):
        for name in (
            "pushButton_grafiek",
            "pushButton_visualisatie",
            "wktButton",
            "pushButton_select_partial",
        ):
            self.assertTrue(
                self.widget.widget_more_tools.isAncestorOf(getattr(self.widget, name)),
                name,
            )
        # the other selection tool stays in step 2
        self.assertTrue(
            self.widget.groupBox_step2_features.isAncestorOf(
                self.widget.pushButton_select
            )
        )

    def test_log_toggle_and_state_is_kept(self):
        widget = self.widget
        widget.toolButton_log.click()
        self.assertTrue(widget.textEdit_output.isVisibleTo(widget))
        again = self._new_widget()
        self.assertTrue(again.toolButton_log.isChecked())
        self.assertTrue(again.textEdit_output.isVisibleTo(again))
        self.assertFalse(again.widget_more_tools.isVisibleTo(again))
        widget.toolButton_log.click()
        self.assertFalse(widget.textEdit_output.isVisibleTo(widget))
        self.assertFalse(self._new_widget().toolButton_log.isChecked())

    def test_more_tools_toggle_and_state_is_kept(self):
        widget = self.widget
        widget.toolButton_more_tools.click()
        for name in (
            "pushButton_grafiek",
            "pushButton_visualisatie",
            "wktButton",
            "pushButton_select_partial",
        ):
            self.assertTrue(getattr(widget, name).isVisibleTo(widget), name)
        again = self._new_widget()
        self.assertTrue(again.widget_more_tools.isVisibleTo(again))
        self.assertFalse(again.textEdit_output.isVisibleTo(again))

    def test_partial_button_hidden_when_partial_area_disabled(self):
        widget = self.widget
        widget.toolButton_more_tools.click()
        self.assertTrue(widget.partial_area_enabled)
        widget.partial_area_enabled = False
        widget._update_partial_button_state()
        self.assertFalse(widget.pushButton_select_partial.isVisibleTo(widget))

    def test_status_line_follows_user_feedback(self):
        widget = self.widget
        widget._set_user_feedback("first\nsecond")
        self.assertIn("first", widget.textEdit_output.toPlainText())
        self.assertIn("second", widget.textEdit_output.toPlainText())
        self.assertEqual(widget.label_status.text(), "first")
        self.assertIn("first", widget.label_status.toolTip())
        self.assertIn("second", widget.label_status.toolTip())
        widget._set_user_feedback(None)
        self.assertEqual(widget.textEdit_output.toPlainText(), "")
        self.assertEqual(widget.label_status.text(), "")
        self.assertEqual(widget.label_status.toolTip(), "")

    def test_error_stays_visible_with_collapsed_log(self):
        widget = self.widget
        widget.show()
        QGISAPP.processEvents()
        widget._set_user_feedback("Alignment went wrong", error=True)
        self.assertFalse(widget.textEdit_output.isVisibleTo(widget))
        self.assertTrue(widget.label_status.isVisibleTo(widget))
        self.assertEqual(widget.label_status.text(), "Alignment went wrong")
        self.assertIn("color", widget.label_status.styleSheet())
        widget._set_user_feedback("fine again")
        self.assertEqual(widget.label_status.styleSheet(), "")

    def test_warning_without_message_bar_goes_to_status_line_as_error(self):
        widget = self.widget
        with mock.patch.object(widget, "iface", None, create=True), mock.patch(
            f"{brdrQDockWidgetFeatureAligner.__module__}.iface", None
        ):
            widget._show_warning("Reference", "not reachable")
        self.assertEqual(widget.label_status.text(), "Reference: not reachable")
        self.assertIn("color", widget.label_status.styleSheet())

    def test_partial_area_expands_more_tools(self):
        from qgis.core import QgsGeometry

        widget = self.widget
        widget.processing_area_qgis = QgsGeometry.fromWkt(
            "POLYGON((0 0,10 0,10 10,0 10,0 0))"
        )
        widget._update_partial_button_state()
        self.assertTrue(widget.widget_more_tools.isVisibleTo(widget))
        self.assertEqual(widget.pushButton_select_partial.text(), "Reset partial area")
        self.assertTrue(
            widget.toolButton_more_tools.text().endswith("(partial area active)")
        )
        # the automatic expansion is not stored as the preference of the user
        self.assertFalse(self._new_widget().toolButton_more_tools.isChecked())
        widget._clear_processing_area()
        self.assertEqual(widget.toolButton_more_tools.text(), "More tools")
        self.assertTrue(widget.widget_more_tools.isVisibleTo(widget))

    def test_tools_still_work_and_are_connected(self):
        widget = self.widget
        widget.get_graphic()
        widget.get_visualisation()
        widget.get_wkt()
        for method, button in (
            ("get_graphic", "pushButton_grafiek"),
            ("get_visualisation", "pushButton_visualisatie"),
            ("get_wkt", "wktButton"),
        ):
            with mock.patch.object(
                brdrQDockWidgetFeatureAligner, method
            ) as patched:
                fresh = self._new_widget()
                getattr(fresh, button).click()
                self.assertEqual(patched.call_count, 1, method)

    def test_button_texts_not_overwritten_by_resize(self):
        widget = self.widget
        widget.resize(300, 800)
        widget._apply_compact_button_texts()
        self.assertEqual(widget.pushButton_select_partial.text(), "Partial area")
        self.assertEqual(widget.toolButton_log.text(), "Log")
        self.assertEqual(widget.toolButton_more_tools.text(), "More tools")
