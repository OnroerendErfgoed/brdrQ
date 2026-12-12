import unittest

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
