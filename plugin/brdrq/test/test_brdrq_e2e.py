import os
import time
import unittest
from unittest import mock

from matplotlib import pyplot as plt
# sys.path.append("C:/Program Files/QGIS 3.38.1/apps/qgis/python/plugins")
from processing.core.Processing import Processing
from qgis.PyQt.QtCore import Qt, QTimer
from qgis.PyQt.QtTest import QTest
from qgis.PyQt.QtWidgets import (
    QApplication,
    QDialog,
    QPushButton,
    QDialogButtonBox,
)
from qgis.core import (
    QgsProject,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsGeometry,
    QgsRectangle,
    QgsVectorLayer,
)
from qgis.gui import QgsMapCanvas

from .utilities import clear_settings_prefix, get_qgis_app
from ..brdrq_dockwidget_featurealigner import (
    brdrQDockWidgetFeatureAligner,
)
from ..brdrq_plugin import BrdrQPlugin
from ..qt_compat import qt_user_role
from brdr.aligner import Aligner
from ..brdrq_utils import (
    BRDRQ_ORIGINAL_WKT_FIELDNAME,
    geom_qgis_to_shapely,
    get_layer_by_name,
    get_original_geometry,
)

CANVAS: QgsMapCanvas
QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()


def dialog_ok_button():
    value = getattr(QDialogButtonBox, "Ok", None)
    if value is not None:
        return value
    std = getattr(QDialogButtonBox, "StandardButton", None)
    if std is not None and hasattr(std, "Ok"):
        return std.Ok
    raise AttributeError("QDialogButtonBox Ok enum not available")


def left_mouse_button():
    value = getattr(Qt, "LeftButton", None)
    if value is not None:
        return value
    mouse_button = getattr(Qt, "MouseButton", None)
    if mouse_button is not None and hasattr(mouse_button, "LeftButton"):
        return mouse_button.LeftButton
    raise AttributeError("Qt LeftButton enum not available")


def open_settings_dialog_and_auto_accept(widget, delay_ms=2000):
    settings_dialog = widget.settingsDialog
    assert settings_dialog is not None

    def _accept_dialog():
        if settings_dialog is None:
            return
        settings_ok_button: QPushButton = settings_dialog.buttonBox_settings.button(
            dialog_ok_button()
        )
        if settings_ok_button is not None:
            QTest.mouseClick(settings_ok_button, left_mouse_button())
            return
        settings_dialog.accept()

    QTimer.singleShot(delay_ms, _accept_dialog)
    widget.show_settings_dialog()


def open_wkt_dialog_and_auto_close(widget, delay_ms=2000):
    def _close_active_modal():
        modal = QApplication.activeModalWidget()
        if modal is None:
            return
        if isinstance(modal, QDialog):
            modal.accept()
            return
        modal.close()

    QTimer.singleShot(delay_ms, _close_active_modal)
    return widget.get_wkt()


def configure_local_reference(settings_dialog, reference_layer):
    settings_dialog.comboBox_referencelayer.setCurrentIndex(0)
    settings_dialog.mMapLayerComboBox_reference.setLayer(reference_layer)
    settings_dialog.updateFields_reference()
    settings_dialog.mFieldComboBox_reference.setField("CAPAKEY")
    settings_dialog.push_settings_ok()


class TestFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        print("setup TestClass")
        # QGISAPP.initQgis()

    @classmethod
    def tearDownClass(cls) -> None:
        print("start tearDown TestClass")
        # QGISAPP.exitQgis()
        print("end tearDown TestClass")

    def test_full_success(self):
        """Test the full workflow from opening the dialog to align features"""
        project = QgsProject.instance()
        clear_settings_prefix("brdrqfeaturealigner")
        CRS = QgsCoordinateReferenceSystem.fromEpsgId(31370)
        # CANVAS.setExtent(QgsRectangle(1469703, 6870031, 1506178, 6907693))
        CANVAS.setDestinationCrs(CRS)
        path = os.path.join(os.path.dirname(__file__), "themelayer_e2e.geojson")
        themelayername = "themelayer_e2e"
        layer_theme = QgsVectorLayer(path, themelayername)
        project.addMapLayer(layer_theme)
        ref_path = os.path.join(os.path.dirname(__file__), "referencelayer_test.geojson")
        layer_reference = QgsVectorLayer(ref_path, "referencelayer_test")
        project.addMapLayer(layer_reference)

        # Create and open the dialog
        brdrqplugin = BrdrQPlugin(IFACE)
        widget = brdrQDockWidgetFeatureAligner(brdrqplugin, None)
        try:
            widget._initialize()
            widget.startDock()
            layer_theme = get_layer_by_name(themelayername)
            assert layer_theme.name() == themelayername
            layers = project.mapLayers(validOnly=True)
            initial_layer_count = len(layers)
            self.assertEqual(initial_layer_count, 2)
            # need to import here so that there's already an initialized QGIS app

            settingsDialog = widget.settingsDialog
            assert settingsDialog is not None
            self.assertFalse(settingsDialog.isVisible())
            configure_local_reference(settingsDialog, layer_reference)
            self.assertFalse(settingsDialog.isVisible())

            # kies themelayer in widget
            widget.mMapLayerComboBox.setLayer(None)
            widget.mMapLayerComboBox.setLayer(layer_theme)
            feature_table = widget.tableFeatures
            print(str(feature_table.rowCount()))
            print("current_layer: " + widget.mMapLayerComboBox.currentLayer().name())
            for x in range(feature_table.rowCount()):
                widget.onFeatureActivated(x)
            layers = project.mapLayers(validOnly=True)
            self.assertEqual(len(layers), initial_layer_count + 4)
            # Predictions are sorted on score, highest first, and the first
            # (best) one is selected.
            table = widget.tablePredictions
            scores = [
                float(table.item(r, 2).data(qt_user_role()))
                for r in range(table.rowCount())
            ]
            self.assertTrue(scores)
            self.assertEqual(scores, sorted(scores, reverse=True))
            self.assertEqual(
                [i.row() for i in table.selectionModel().selectedRows()], [0]
            )
            wkt = open_wkt_dialog_and_auto_close(widget, delay_ms=2000)
            print(wkt)
            widget.get_graphic()
            time.sleep(2)
            plt.close("all")
            widget.get_visualisation()
            time.sleep(2)
            plt.close("all")
        finally:
            project.removeAllMapLayers()
            widget.close()

    def test_full_success_brdrq_params(self):
        """Test the full workflow from opening the dialog to align features"""
        project = QgsProject.instance()
        clear_settings_prefix("brdrqfeaturealigner")
        CRS = QgsCoordinateReferenceSystem.fromEpsgId(31370)
        # CANVAS.setExtent(QgsRectangle(1469703, 6870031, 1506178, 6907693))
        CANVAS.setDestinationCrs(CRS)
        path = os.path.join(os.path.dirname(__file__), "themelayer_e2e_brdrq_params.geojson")
        themelayername = "themelayer_e2e"
        layer_theme = QgsVectorLayer(path, themelayername)
        project.addMapLayer(layer_theme)
        ref_path = os.path.join(os.path.dirname(__file__), "referencelayer_test.geojson")
        layer_reference = QgsVectorLayer(ref_path, "referencelayer_test")
        project.addMapLayer(layer_reference)

        # Create and open the dialog
        brdrqplugin = BrdrQPlugin(IFACE)
        widget = brdrQDockWidgetFeatureAligner(brdrqplugin, None)
        try:
            widget._initialize()
            widget.startDock()
            layer_theme = get_layer_by_name(themelayername)
            assert layer_theme.name() == themelayername
            layers = project.mapLayers(validOnly=True)
            initial_layer_count = len(layers)
            self.assertEqual(initial_layer_count, 2)
            # need to import here so that there's already an initialized QGIS app

            settingsDialog = widget.settingsDialog
            assert settingsDialog is not None
            self.assertFalse(settingsDialog.isVisible())
            configure_local_reference(settingsDialog, layer_reference)
            self.assertFalse(settingsDialog.isVisible())

            # kies themelayer in widget
            widget.mMapLayerComboBox.setLayer(None)
            widget.mMapLayerComboBox.setLayer(layer_theme)
            feature_table = widget.tableFeatures
            print(str(feature_table.rowCount()))
            print("current_layer: " + widget.mMapLayerComboBox.currentLayer().name())
            for x in range(feature_table.rowCount()):
                widget.onFeatureActivated(x)
            layers = project.mapLayers(validOnly=True)
            self.assertEqual(len(layers), initial_layer_count + 4)
        finally:
            project.removeAllMapLayers()
            widget.close()

    def test_partial_area_transformed_to_layer_crs(self):
        """A partial area drawn in another map CRS is moved to the layer CRS."""
        project = QgsProject.instance()
        clear_settings_prefix("brdrqfeaturealigner")
        path = os.path.join(os.path.dirname(__file__), "themelayer_e2e.geojson")
        layer_theme = QgsVectorLayer(path, "themelayer_e2e")
        project.addMapLayer(layer_theme)
        brdrqplugin = BrdrQPlugin(IFACE)
        widget = brdrQDockWidgetFeatureAligner(brdrqplugin, None)
        widget.partial_area_enabled = True
        map_crs = QgsCoordinateReferenceSystem.fromEpsgId(3857)
        try:
            widget._initialize()
            widget.startDock()
            widget.mMapLayerComboBox.setLayer(None)
            widget.mMapLayerComboBox.setLayer(layer_theme)
            layer_crs = layer_theme.sourceCrs()
            self.assertNotEqual(layer_crs, map_crs)
            CANVAS.setDestinationCrs(map_crs)
            area_layer = QgsGeometry.fromRect(layer_theme.extent())
            area_map = QgsGeometry(area_layer)
            area_map.transform(
                QgsCoordinateTransform(layer_crs, map_crs, QgsProject.instance())
            )
            widget.handlePartialSelection(area_map, layer_theme, CANVAS)
            got = widget.processing_area_qgis.boundingBox()
            expected = area_layer.boundingBox()
            for a, b in (
                (got.xMinimum(), expected.xMinimum()),
                (got.yMinimum(), expected.yMinimum()),
                (got.xMaximum(), expected.xMaximum()),
                (got.yMaximum(), expected.yMaximum()),
            ):
                self.assertAlmostEqual(a, b, delta=1.0)
        finally:
            CANVAS.setDestinationCrs(QgsCoordinateReferenceSystem.fromEpsgId(31370))
            project.removeAllMapLayers()
            widget.close()

    def test_partial_area_disabled(self):
        """With the partial area switched off, the button is hidden and does nothing."""
        project = QgsProject.instance()
        clear_settings_prefix("brdrqfeaturealigner")
        path = os.path.join(os.path.dirname(__file__), "themelayer_e2e.geojson")
        layer_theme = QgsVectorLayer(path, "themelayer_e2e")
        project.addMapLayer(layer_theme)
        brdrqplugin = BrdrQPlugin(IFACE)
        widget = brdrQDockWidgetFeatureAligner(brdrqplugin, None)
        widget.partial_area_enabled = False
        try:
            widget._initialize()
            widget.startDock()
            widget.mMapLayerComboBox.setLayer(None)
            widget.mMapLayerComboBox.setLayer(layer_theme)
            self.assertFalse(widget.pushButton_select_partial.isVisibleTo(widget))
            area = QgsGeometry.fromRect(layer_theme.extent())
            widget.handlePartialSelection(area, layer_theme, CANVAS)
            self.assertIsNone(widget.processing_area_qgis)
            widget.activate_partialSelectTool()
            self.assertIsNone(widget.processing_area_qgis)
        finally:
            project.removeAllMapLayers()
            widget.close()

    def test_partial_processing_area(self):
        """Align only the part of a feature inside a partial processing area."""
        project = QgsProject.instance()
        clear_settings_prefix("brdrqfeaturealigner")
        CANVAS.setDestinationCrs(QgsCoordinateReferenceSystem.fromEpsgId(31370))
        path = os.path.join(os.path.dirname(__file__), "themelayer_e2e.geojson")
        layer_theme = QgsVectorLayer(path, "themelayer_e2e")
        project.addMapLayer(layer_theme)
        ref_path = os.path.join(os.path.dirname(__file__), "referencelayer_test.geojson")
        layer_reference = QgsVectorLayer(ref_path, "referencelayer_test")
        project.addMapLayer(layer_reference)

        brdrqplugin = BrdrQPlugin(IFACE)
        widget = brdrQDockWidgetFeatureAligner(brdrqplugin, None)
        # The partial area can be switched off (PARTIAL_AREA_ENABLED): switch
        # it on for this widget to test the functionality itself.
        widget.partial_area_enabled = True
        try:
            widget._initialize()
            widget.startDock()
            widget._update_partial_button_state()
            configure_local_reference(widget.settingsDialog, layer_reference)
            widget.mMapLayerComboBox.setLayer(None)
            widget.mMapLayerComboBox.setLayer(layer_theme)

            feature = next(layer_theme.getFeatures())
            original = get_original_geometry(feature, BRDRQ_ORIGINAL_WKT_FIELDNAME)
            if original is None:
                original = feature.geometry()
            bbox = original.boundingBox()
            # Processing area: the western half of the feature.
            area = QgsGeometry.fromRect(
                QgsRectangle(
                    bbox.xMinimum() - 50,
                    bbox.yMinimum() - 50,
                    bbox.center().x(),
                    bbox.yMaximum() + 50,
                )
            )
            widget.handlePartialSelection(area, layer_theme, CANVAS)
            self.assertIsNotNone(widget.processing_area_qgis)
            self.assertEqual(
                widget.pushButton_select_partial.text(), "Reset partial area"
            )
            self.assertGreaterEqual(widget.tableFeatures.rowCount(), 1)

            evaluate = Aligner.evaluate
            with mock.patch.object(
                Aligner, "evaluate", autospec=True, side_effect=evaluate
            ) as evaluate_spy:
                for row in range(widget.tableFeatures.rowCount()):
                    widget.onFeatureActivated(row)
                    if widget.feature is not None and widget.feature.id() == feature.id():
                        break
            self.assertEqual(widget.feature.id(), feature.id())
            # brdr gets the drawn polygon itself, not its intersection with
            # the feature (whose edge would lie on the boundary to align).
            passed_area = evaluate_spy.call_args.kwargs["processing_area"]
            self.assertTrue(passed_area.equals(geom_qgis_to_shapely(area)))
            results = widget.dict_processresults[feature.id()]
            self.assertTrue(results)

            # Outside the processing area the geometry must stay unchanged.
            original_shapely = geom_qgis_to_shapely(original)
            area_shapely = geom_qgis_to_shapely(area)
            for distance, result in results.items():
                changed = result["result"].symmetric_difference(original_shapely)
                changed_outside = changed.difference(area_shapely.buffer(0.01))
                self.assertLess(
                    changed_outside.area,
                    0.01,
                    f"geometry changed outside the processing area at {distance}",
                )

            # Clicking the button again resets the processing area.
            widget.activate_partialSelectTool()
            self.assertIsNone(widget.processing_area_qgis)
            self.assertNotEqual(
                widget.pushButton_select_partial.text(), "Reset partial area"
            )
        finally:
            project.removeAllMapLayers()
            widget.close()

    # def test_full_error_crs(self):
    #     """Test the full workflow from opening the dialog to align features"""
    #     project = QgsProject.instance()
    #     CRS = QgsCoordinateReferenceSystem.fromEpsgId(31370)
    #     # CANVAS.setExtent(QgsRectangle(1469703, 6870031, 1506178, 6907693))
    #     CANVAS.setDestinationCrs(CRS)
    #     path = os.path.join(os.path.dirname(__file__), "themelayer_e2e_brdrq_params.geojson")
    #     themelayername = "themelayer_e2e"
    #     layer_theme = QgsVectorLayer(path, themelayername)
    #     undefined_crs = QgsCoordinateReferenceSystem(0)
    #     layer_theme.setCrs(undefined_crs)
    #     project.addMapLayer(layer_theme)
    #
    #     # Create and open the dialog
    #     brdrqplugin = BrdrQPlugin(IFACE)
    #     widget = brdrQDockWidgetFeatureAligner(brdrqplugin, None)
    #     widget._initialize()
    #     widget.startDock()
    #     layer_theme = get_layer_by_name(themelayername)
    #     assert layer_theme.name() == themelayername
    #     layers = project.mapLayers(validOnly=True)
    #     self.assertEqual(len(layers), 1)
    #     # kies themelayer in widget
    #     widget.mMapLayerComboBox.setLayer(None)
    #     widget.mMapLayerComboBox.setLayer(layer_theme)
    #     widget.close()


class TestFiscalParcelYearsNetwork(unittest.TestCase):
    """Needs network: the available ADPF years come from the real service."""

    def test_available_years_from_service(self):
        from ..brdrq_utils import fetch_available_adpf_years

        try:
            years = fetch_available_adpf_years(timeout=20)
        except ImportError as exc:  # brdr older than 0.20.0
            raise unittest.SkipTest(str(exc)) from exc
        except Exception as exc:
            raise unittest.SkipTest(f"Fiscal parcel service not reachable: {exc}") from exc
        self.assertTrue(years)
        self.assertEqual(years, sorted(years, reverse=True))
        self.assertGreaterEqual(years[0], 2023)
