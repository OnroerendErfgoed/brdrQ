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
