import os
import unittest

# sys.path.append("C:/Program Files/QGIS 3.38.1/apps/qgis/python/plugins")
from processing.core.Processing import Processing
from qgis.core import (
    QgsApplication,
    QgsProcessingAlgorithm,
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
        # do not write the UI level into the real QGIS profile
        patcher = mock.patch(BrdrQPlugin.__module__ + ".brdrq_config.ensure_defaults")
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
        tr = self.plugin.tr  # the texts are translated
        self.assertEqual(list(submenus), [tr("Generic"), tr("Flanders (GRB)")])
        self.assertEqual(
            _menu_texts(submenus[tr("Generic")]),
            [
                tr("FeatureAligner"),
                tr("Autocorrectborders (bulk)"),
                tr("Copy geometries"),
            ],
        )
        self.assertEqual(
            _menu_texts(submenus[tr("Flanders (GRB)")]), [tr("GRB Updater (Flanders)")]
        )
        # About stays directly in the brdrQ menu
        # (by object name: the text of Settings... is translated)
        top_level = [a.objectName() for a in brdrq.actions() if not a.menu()]
        self.assertEqual(top_level, ["brdrq_settings", "brdrq_info"])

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
        tr = self.plugin.tr
        self.assertEqual(display["brdrqautoupdateborders"], tr("Flanders (GRB)"))
        self.assertEqual(display["brdrqautocorrectborders"], tr("Generic"))

    def test_unload_removes_menus(self):
        self.plugin.unload()
        self.assertEqual(self.iface.vector.actions(), [])
        self.assertIsNone(self.plugin.provider)
        self.assertEqual(self.plugin.actions, [])


def _menu_action_names(menu):
    """objectNames of all actions in a menu, in menu order, submenus flattened."""
    names = []
    for action in menu.actions():
        if action.menu():
            names.extend(_menu_action_names(action.menu()))
        elif not action.isSeparator():
            names.append(action.objectName())
    return names


class TestToolbarParity(unittest.TestCase):
    """Every brdrQ menu entry has a toolbar button (same QAction), in menu order."""

    setUp = TestMenuStructure.setUp
    tearDown = TestMenuStructure.tearDown

    def test_every_menu_action_is_on_the_toolbar_in_menu_order(self):
        menu_names = _menu_action_names(self.plugin.brdrq_menu)
        toolbar_names = [a.objectName() for a in self.plugin.toolbar.actions()]
        self.assertEqual(
            menu_names,
            [
                "brdrq_featurealigner",
                "brdrq_autocorrectborders",
                "brdrq_copygeometries",
                "brdrq_autoupdateborders",
                "brdrq_settings",
                "brdrq_info",
            ],
        )
        self.assertEqual(toolbar_names, menu_names)

    def test_toolbar_buttons_are_the_menu_qactions(self):
        menu_actions = {}

        def collect(menu):
            for action in menu.actions():
                if action.menu():
                    collect(action.menu())
                else:
                    menu_actions[action.objectName()] = action

        collect(self.plugin.brdrq_menu)
        for action in self.plugin.toolbar.actions():
            self.assertIs(action, menu_actions[action.objectName()])


class TestGrbToolsSwitch(unittest.TestCase):
    """Settings > Show Flanders (GRB) tools, tested on the plugin object with a temp settings file."""

    def setUp(self):
        import tempfile
        from unittest import mock

        from qgis.PyQt.QtCore import QSettings

        from .. import brdrq_config

        self.config = brdrq_config
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.settings = QSettings(
            os.path.join(tmp.name, "t.ini"), QSettings.Format.IniFormat
        )
        # every config call without explicit settings uses the temp file
        patcher = mock.patch.object(
            brdrq_config, "_settings", lambda settings=None: settings or self.settings
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch(BrdrQPlugin.__module__ + ".refresh_reference_options")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.iface = FakeIface()
        self.plugin = BrdrQPlugin(self.iface)
        self.plugin.initGui()
        self.addCleanup(self._unload)

    def _unload(self):
        if self.plugin.toolbar is not None:
            self.plugin.unload()

    def _grb_state(self):
        action = self.plugin.action_autoupdateborders
        toolbar_buttons = [
            a for a in self.plugin.toolbar.actions() if a.objectName() == action.objectName()
        ]
        algorithm = [
            a for a in self.plugin.provider.algorithms()
            if a.name() == "brdrqautoupdateborders"
        ][0]
        hidden = bool(
            algorithm.flags() & QgsProcessingAlgorithm.Flag.FlagHideFromToolbox
        )
        return (
            self.plugin.menu_grb.menuAction().isVisible(),
            action.isVisible(),
            len(toolbar_buttons) == 1 and toolbar_buttons[0].isVisible(),
            not hidden,
        )

    def test_shown_by_default(self):
        self.assertEqual(self._grb_state(), (True, True, True, True))

    def test_switch_hides_and_shows_without_restart(self):
        self.config.set_show_grb_tools(False)
        self.assertEqual(self._grb_state(), (False, False, False, False))
        self.config.set_show_grb_tools(True)
        self.assertEqual(self._grb_state(), (True, True, True, True))

    def test_hidden_at_start_when_switched_off(self):
        self.plugin.unload()
        self.config.set_show_grb_tools(False)
        self.plugin = BrdrQPlugin(self.iface)
        self.plugin.initGui()
        self.assertEqual(self._grb_state(), (False, False, False, False))

    def test_algorithm_is_still_available_when_hidden(self):
        self.config.set_show_grb_tools(False)
        self.assertIsNotNone(
            QgsApplication.processingRegistry().algorithmById(
                "brdrqprovider:brdrqautoupdateborders"
            )
        )

    def test_settings_is_on_the_toolbar_with_icon_and_tooltip(self):
        toolbar = {a.objectName(): a for a in self.plugin.toolbar.actions()}
        action = toolbar["brdrq_settings"]
        self.assertFalse(action.icon().isNull())
        self.assertTrue(action.toolTip())

    def test_copygeometries_is_on_the_toolbar_with_icon_and_tooltip(self):
        toolbar = {a.objectName(): a for a in self.plugin.toolbar.actions()}
        action = toolbar["brdrq_copygeometries"]
        self.assertFalse(action.icon().isNull())
        self.assertTrue(action.toolTip())

    def test_settings_dialog_opens_from_the_plugin(self):
        from unittest import mock

        with mock.patch(BrdrQPlugin.__module__ + ".dialog_exec") as run:
            self.plugin.openSettings()
        run.assert_called_once()
        self.assertEqual(self.plugin.settings_dialog.objectName(), "brdrq_settings_dialog")
