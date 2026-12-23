"""The reference choice of Autocorrectborders: dialog widget (enabled sources only) and
headless behaviour (full positional list, every index still accepted).

Everything runs against an in-memory settings store (`isolate_reference_settings`): the real
QGIS profile is not touched.
"""

import unittest

from processing.core.Processing import Processing
from qgis.PyQt.QtWidgets import QMainWindow
from qgis.core import (
    QgsApplication,
    QgsProcessingContext,
    QgsProcessingModelAlgorithm,
)

from .test_reference_registry import FIXTURE_MODEL
from .test_utils import isolate_reference_settings
from .utilities import get_qgis_app
from .. import brdrq_config as config
from .. import brdrq_reference_registry as registry
from .. import brdrq_utils as utils
from ..brdrq_provider import BrdrQProvider

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()

ALG_ID = "brdrqprovider:brdrqautocorrectborders"


def _algorithm_dialog_class():
    """The Python dialog that builds the parameter widgets (QGIS 3: AlgorithmDialog, QGIS 4:
    AlgorithmWidget)."""
    try:
        from processing.gui.AlgorithmDialog import AlgorithmDialog

        return AlgorithmDialog
    except ImportError:
        from processing.gui.algorithm_widget import AlgorithmWidget

        return AlgorithmWidget


def _all_keys():
    return [s.key for s in registry.all_sources()]


def _disable(*prefixes):
    """Enable every source except the ones whose key starts with a prefix."""
    keys = _all_keys()
    enabled = [k for k in keys if not k.startswith(prefixes)]
    config.set_reference_enabled(enabled, keys)


class ReferenceWidgetTestCase(unittest.TestCase):
    def setUp(self):
        isolate_reference_settings(self)
        utils.set_available_adpf_years([2026, 2025, 2024, 2023, 2022])
        self.provider = BrdrQProvider()
        QgsApplication.processingRegistry().addProvider(self.provider)
        self.addCleanup(QgsApplication.processingRegistry().removeProvider, self.provider)

    def algorithm(self):
        return QgsApplication.processingRegistry().createAlgorithmById(ALG_ID)

    def dialog(self, alg=None):
        self._alg = alg or self.algorithm()  # keep the C++ object alive
        parent = QMainWindow()  # QGIS 4 wants a main window as parent
        self.addCleanup(parent.deleteLater)
        dlg = _algorithm_dialog_class()(self._alg, False, parent)
        self.addCleanup(dlg.deleteLater)
        return dlg

    def wrapper(self, dlg):
        wrappers = getattr(dlg.mainWidget(), "wrappers", None)
        wrapper = wrappers.get("ENUM_REFERENCE") if isinstance(wrappers, dict) else None
        self.skip_if_not_ours(wrapper)
        return wrapper

    def skip_if_not_ours(self, wrapper):
        """Newer QGIS builds (QGIS master, the pyqgis4-checker image) no longer build the
        Processing dialogs from Python widget wrappers: the dialog then shows the standard
        full list (no filtering, nothing breaks). Nothing to test there."""
        if type(wrapper).__name__ != "ReferenceEnumWidgetWrapper":
            self.skipTest("this QGIS build does not use Python widget wrappers in dialogs")

    @staticmethod
    def items(wrapper):
        combo = wrapper.combobox
        return [(combo.itemData(i), combo.itemText(i)) for i in range(combo.count())]


class TestWidgetWrapperInDialog(ReferenceWidgetTestCase):
    def test_wrapper_is_used_and_everything_is_offered_by_default(self):
        wrapper = self.wrapper(self.dialog())
        self.assertEqual(type(wrapper).__name__, "ReferenceEnumWidgetWrapper")
        self.assertEqual(
            [index for index, _ in self.items(wrapper)],
            [i for i, _ in utils.enabled_reference_choices()],
        )
        self.assertEqual(wrapper.value(), 0)

    def test_only_enabled_sources_are_listed_and_return_the_frozen_index(self):
        _disable("grb:", "nl:")
        wrapper = self.wrapper(self.dialog())
        labels = [label for _, label in self.items(wrapper)]
        grb_labels = {s.label for s in registry.all_sources() if s.kind == "grb"}
        self.assertTrue(grb_labels)
        self.assertEqual([lab for lab in labels if lab in grb_labels], [])
        self.assertTrue(any(lab.startswith(utils.ADPF_LABEL) for lab in labels))
        self.assertFalse(any(label.startswith("NL - BRK") for label in labels))
        self.assertTrue(any(label.startswith("OSM") for label in labels))
        # the item data is the frozen index, not the position in the shorter list
        combo = wrapper.combobox
        position = combo.findText("OSM - osm_streets")
        self.assertGreater(position, 0)
        combo.setCurrentIndex(position)
        self.assertEqual(wrapper.value(), registry.index_of("osm:osm_streets"))
        self.assertEqual(
            wrapper.value(), utils.ENUM_REFERENCE_OPTIONS.index("OSM - osm_streets")
        )

    def test_the_option_list_of_the_parameter_stays_full_and_positional(self):
        before = list(utils.ENUM_REFERENCE_OPTIONS)
        _disable("grb:", "osm:", "nl:", "be:", "adpf:")
        alg = self.algorithm()
        definition = alg.parameterDefinition("ENUM_REFERENCE")
        self.assertEqual(definition.options(), before)
        self.assertEqual(utils.ENUM_REFERENCE_OPTIONS, before)

    def test_value_that_is_not_enabled_is_kept_with_a_warning(self):
        _disable("grb:")
        dlg = self.dialog()
        wrapper = self.wrapper(dlg)
        gba = registry.index_of("grb:GBA")
        wrapper.setValue(gba)
        self.assertEqual(wrapper.value(), gba)  # not replaced
        self.assertTrue(wrapper.combobox.currentText().startswith("\u26a0"))
        self.assertIn("GBA", wrapper.combobox.currentText())
        self.assertFalse(wrapper._warning_label.isHidden())
        self.assertIn("Reference sources", wrapper._warning_label.text())
        # choosing an enabled source hides the warning again
        wrapper.combobox.setCurrentIndex(wrapper.combobox.findData(0))
        self.assertEqual(wrapper.value(), 0)
        self.assertTrue(wrapper._warning_label.isHidden())

    def test_default_that_is_not_enabled_is_shown_with_a_warning(self):
        _disable("grb:")
        alg = self.algorithm()
        # the saved default of the tool (profile/project setting) is a disabled source
        alg.parameterDefinition("ENUM_REFERENCE").setDefaultValue(
            registry.index_of("grb:GBG")
        )
        wrapper = self.wrapper(self.dialog(alg))
        self.assertEqual(wrapper.value(), registry.index_of("grb:GBG"))
        self.assertFalse(wrapper._warning_label.isHidden())

    def test_index_of_a_source_that_does_not_exist_is_kept_too(self):
        wrapper = self.wrapper(self.dialog())
        wrapper.setValue(9999)
        self.assertEqual(wrapper.value(), 9999)
        self.assertFalse(wrapper._warning_label.isHidden())


class TestBatchDialog(ReferenceWidgetTestCase):
    def test_batch_dialog_uses_the_filtered_list_and_returns_the_frozen_index(self):
        try:
            from processing.gui.BatchAlgorithmDialog import BatchAlgorithmDialog
        except ImportError:
            self.skipTest("no Python batch dialog in this QGIS build")

        _disable("grb:")
        alg = self.algorithm()
        dlg = BatchAlgorithmDialog(alg)
        self.addCleanup(dlg.deleteLater)
        panel = dlg.mainWidget()
        panel.addRow()
        wrapper = panel.wrappers[0][panel.parameter_to_column["ENUM_REFERENCE"]]
        self.skip_if_not_ours(wrapper)
        grb_labels = {s.label for s in registry.all_sources() if s.kind == "grb"}
        labels = {label for _, label in self.items(wrapper)}
        self.assertFalse(labels & grb_labels)
        osm = wrapper.combobox.findText("OSM - osm_streets")
        wrapper.combobox.setCurrentIndex(osm)
        self.assertEqual(
            panel.valueForParameter(0, "ENUM_REFERENCE"), registry.index_of("osm:osm_streets")
        )


class TestHeadlessUnchanged(ReferenceWidgetTestCase):
    def test_every_index_is_accepted_when_not_enabled(self):
        _disable("grb:", "osm:", "nl:", "be:", "adpf:")
        alg = self.algorithm()
        gba = registry.index_of("grb:GBA")
        self.assertEqual(
            alg.parameterDefinition("ENUM_REFERENCE").options()[gba],
            utils.reference_label_for_index(gba),
        )
        ok, message = alg.checkParameterValues({"ENUM_REFERENCE": gba}, QgsProcessingContext())
        self.assertNotIn("ENUM_REFERENCE", message)
        # the label behind the stored index is resolved although it is not enabled
        self.assertEqual(
            utils.reference_label_for_index(gba), "BE - GRB - GBA: gebouwaanhorigheid"
        )

    def test_old_model_keeps_its_reference(self):
        _disable("grb:")
        model = QgsProcessingModelAlgorithm()
        self.assertTrue(model.fromFile(FIXTURE_MODEL))
        child = model.childAlgorithm("brdrqprovider:brdrqautocorrectborders_1")
        stored = int(child.parameterSources()["ENUM_REFERENCE"][0].staticValue())
        self.assertEqual(stored, 5)
        self.assertEqual(registry.key_of(stored), "grb:GBA")


class TestModelDesigner(ReferenceWidgetTestCase):
    def test_model_designer_shows_the_full_list(self):
        try:
            from processing.modeler.ModelerParametersDialog import (
                ModelerParametersDialog,
            )
        except ImportError:
            self.skipTest("no Python Model Designer dialog in this QGIS build")

        _disable("grb:")
        model = QgsProcessingModelAlgorithm()
        model.setName("t")
        alg = self.algorithm()
        dlg = ModelerParametersDialog(alg, model)
        self.addCleanup(dlg.deleteLater)
        wrapper = dlg.widget.widget.wrappers["ENUM_REFERENCE"]
        self.skip_if_not_ours(wrapper)
        data = [wrapper.combobox.itemData(i) for i in range(wrapper.combobox.count())]
        for index in range(len(utils.ENUM_REFERENCE_OPTIONS)):
            self.assertIn(index, data)
        wrapper.setValue(registry.index_of("grb:GBA"))
        self.assertEqual(wrapper.value(), registry.index_of("grb:GBA"))


if __name__ == "__main__":
    unittest.main()
