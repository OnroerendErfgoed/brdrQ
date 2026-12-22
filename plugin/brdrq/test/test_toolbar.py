import os
import unittest

# sys.path.append("C:/Program Files/QGIS 3.38.1/apps/qgis/python/plugins")
from processing.core.Processing import Processing
from qgis.core import (
    QgsProject,
    QgsCoordinateReferenceSystem,
    QgsVectorLayer,
)
from qgis.gui import QgsMapCanvas

from .utilities import get_qgis_app
from ..brdrq_plugin import BrdrQPlugin

CANVAS: QgsMapCanvas
QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()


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

    def test_open_version(self):
        """Test the full workflow from opening the dialog to align features"""
        project = QgsProject.instance()
        CRS = QgsCoordinateReferenceSystem.fromEpsgId(31370)
        # CANVAS.setExtent(QgsRectangle(1469703, 6870031, 1506178, 6907693))
        CANVAS.setDestinationCrs(CRS)
        path = os.path.join(os.path.dirname(__file__), "themelayer_e2e.geojson")
        themelayername = "themelayer_e2e"
        layer_theme = QgsVectorLayer(path, themelayername)
        project.addMapLayer(layer_theme)
        # Create and open the dialog
        brdrqplugin = BrdrQPlugin(IFACE)
        brdrqplugin.openInfo()
        brdrqplugin.closeInfo()


class FakeIface:
    """Minimal iface that gives the plugin a window, a toolbar and a Vector menu."""

    def __init__(self):
        from qgis.PyQt.QtWidgets import QMainWindow, QMenu

        self.window = QMainWindow()
        self.vector = QMenu("Vector", self.window)

    def mainWindow(self):
        return self.window

    def addToolBar(self, name):
        return self.window.addToolBar(name)

    def vectorMenu(self):
        return self.vector

    def removeToolBarIcon(self, action):
        pass


def _menu_texts(menu):
    return [a.text() for a in menu.actions() if not a.isSeparator()]


class TestMenuStructure(unittest.TestCase):
    def setUp(self):
        from unittest import mock

        patcher = mock.patch(BrdrQPlugin.__module__ + ".refresh_reference_options")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.iface = FakeIface()
        self.plugin = BrdrQPlugin(self.iface)
        self.plugin.initGui()

    def tearDown(self):
        if self.plugin.toolbar is not None:
            self.plugin.unload()

    def test_menu_has_generic_and_grb_submenus(self):
        brdrq = self.plugin.brdrq_menu
        self.assertIn(brdrq.menuAction(), self.iface.vector.actions())
        submenus = {a.menu().title(): a.menu() for a in brdrq.actions() if a.menu()}
        self.assertEqual(list(submenus), ["Generic", "Flanders (GRB)"])
        self.assertEqual(
            _menu_texts(submenus["Generic"]),
            [
                "Feature Aligner (individual predictions)",
                "Autocorrectborders (bulk)",
                "Copy geometries to original layer",
            ],
        )
        self.assertEqual(
            _menu_texts(submenus["Flanders (GRB)"]), ["GRB Updater (bulk)"]
        )
        # About stays directly in the brdrQ menu
        top_level = [a.text() for a in brdrq.actions() if not a.menu()]
        self.assertEqual(top_level, ["About brdrQ"])

    def test_processing_groups_and_algorithm_ids(self):
        provider = self.plugin.provider
        groups = {a.name(): a.groupId() for a in provider.algorithms()}
        self.assertEqual(
            groups,
            {
                "brdrqautocorrectborders": "brdrq_generic",
                "brdrqcopygeometries": "brdrq_generic",
                "brdrqautoupdateborders": "brdrq_grb",
            },
        )
        display = {a.name(): a.group() for a in provider.algorithms()}
        self.assertEqual(display["brdrqautoupdateborders"], "brdrQ - Flanders (GRB)")
        self.assertEqual(display["brdrqautocorrectborders"], "brdrQ - Generic")

    def test_unload_removes_menus(self):
        self.plugin.unload()
        self.assertEqual(self.iface.vector.actions(), [])
        self.assertIsNone(self.plugin.provider)
        self.assertEqual(self.plugin.actions, [])
