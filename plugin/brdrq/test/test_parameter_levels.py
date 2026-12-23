"""Basic / advanced / expert parameters of the Processing tools [#373].

Parameter names, enum options and defaults are a contract (stored in models and
settings); only the position and the "advanced" flag of a parameter may change.
No parameter is ever flagged hidden: see the spike in the pull request of #373
(a hidden parameter is dropped from a model step when that step is edited in the
Model Designer).
"""

import unittest
from unittest import mock

from processing.core.Processing import Processing
from qgis.core import QgsProcessingParameterDefinition as Definition

from .test_utils import isolate_reference_settings
from .utilities import get_qgis_app
from .. import brdrq_algorithm_autocorrectborders as autocorrect_module
from .. import brdrq_algorithm_autoupdateborders as autoupdate_module
from .. import brdrq_config as config
from ..brdrq_algorithm_common import (
    LEVEL_ADVANCED,
    LEVEL_BASIC,
    LEVEL_EXPERT,
    _add_parameter,
    describe_advanced_values,
)
from ..brdrq_provider import BrdrQProvider

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()

# (basic, advanced, expert) per tool, as in the table of the docs. The advanced
# and expert lists are in the order of the dialog.
LEVELS = {
    "brdrqautocorrectborders": (
        [
            "INPUT_THEMATIC",
            "COMBOBOX_ID_THEME",
            "ENUM_REFERENCE",
            "INPUT_REFERENCE",
            "COMBOBOX_ID_REFERENCE",
            "RELEVANT_DISTANCE",
            "PREDICTIONS",
        ],
        [
            "PREDICTION_STRATEGY",
            "FULL_REFERENCE_STRATEGY",
            "ENUM_PROCESSOR",
            "ENUM_OD_STRATEGY",
            "ENUM_SNAP_STRATEGY",
            "THRESHOLD_OVERLAP_PERCENTAGE",
            "REVIEW_PERCENTAGE",
            "GENERATE_CORRECTION_LAYER",
            "GENERATE_NOT_CHANGED_LAYER",
            "ADD_METADATA",
            "ADD_ATTRIBUTES",
            "LOAD_OUTPUT_LAYERS",
            "WORK_FOLDER",
        ],
        ["PROCESS_IN_BATCHES", "SHOW_INTERMEDIATE_LAYERS", "LOG_INFO"],
    ),
    "brdrqautoupdateborders": (
        [
            "INPUT_THEMATIC",
            "COMBOBOX_ID_THEME",
            "ENUM_REFERENCE",
            "RELEVANT_DISTANCE",
            "METADATA_FIELD",
        ],
        [
            "PREDICTION_STRATEGY",
            "FULL_REFERENCE_STRATEGY",
            "ENUM_PROCESSOR",
            "ENUM_OD_STRATEGY",
            "ENUM_SNAP_STRATEGY",
            "THRESHOLD_OVERLAP_PERCENTAGE",
            "REVIEW_PERCENTAGE",
            "GENERATE_CORRECTION_LAYER",
            "GENERATE_NOT_CHANGED_LAYER",
            "LOAD_OUTPUT_LAYERS",
            "WORK_FOLDER",
        ],
        ["LOG_INFO"],
    ),
    "brdrqcopygeometries": (
        ["INPUT_ORIGINAL", "ID_FIELD", "INPUT_CORRECTION", "STATES"],
        [],
        [],
    ),
}


def _dialog_params(alg):
    """Parameter definitions (no outputs) in the order of the dialog: the basic
    ones first, then the ones under "Advanced Parameters"."""
    return [d for d in alg.parameterDefinitions() if not d.isDestination()]


class FakeAlgorithm:
    """Collects what _add_parameter adds."""

    def __init__(self):
        self.added = []

    def addParameter(self, parameter):
        self.added.append(parameter)


class TestParameterLevels(unittest.TestCase):
    def setUp(self):
        isolate_reference_settings(self)
        patcher = mock.patch.object(autocorrect_module, "refresh_reference_options")
        patcher.start()
        self.addCleanup(patcher.stop)
        # built-in defaults, whatever is saved in the profile of the developer
        for module in (autocorrect_module, autoupdate_module):
            patcher = mock.patch.object(
                module, "read_setting", lambda prefix, key, fallback, scope="auto": fallback
            )
            patcher.start()
            self.addCleanup(patcher.stop)
        self.provider = BrdrQProvider()
        self.provider.loadAlgorithms()
        self.algs = {a.name(): a for a in self.provider.algorithms()}

    def _levels(self, alg):
        basic, advanced = [], []
        for d in _dialog_params(alg):
            if d.flags() & Definition.Flag.FlagAdvanced:
                advanced.append(d.name())
            else:
                basic.append(d.name())
        return basic, advanced

    def test_basic_and_advanced_parameters_per_tool(self):
        for name, (basic, advanced, expert) in LEVELS.items():
            with self.subTest(tool=name):
                actual_basic, actual_advanced = self._levels(self.algs[name])
                self.assertEqual(actual_basic, basic)
                self.assertEqual(actual_advanced, advanced + expert)

    def test_every_parameter_has_a_level(self):
        for name, (basic, advanced, expert) in LEVELS.items():
            with self.subTest(tool=name):
                names = [d.name() for d in _dialog_params(self.algs[name])]
                self.assertCountEqual(names, basic + advanced + expert)

    def test_basic_parameters_come_first_in_the_definitions(self):
        for name, (basic, advanced, expert) in LEVELS.items():
            with self.subTest(tool=name):
                names = [d.name() for d in _dialog_params(self.algs[name])]
                self.assertEqual(names, basic + advanced + expert)

    def test_no_parameter_is_hidden_in_either_ui_level(self):
        # Spike of #373: FlagHidden drops the stored value from a model step
        # that is edited in the Model Designer, so it must not be used.
        for level in (config.UI_LEVEL_SIMPLE, config.UI_LEVEL_ADVANCED):
            with mock.patch.object(config, "get_ui_level", return_value=level):
                provider = BrdrQProvider()
                provider.loadAlgorithms()
                for alg in provider.algorithms():
                    for d in alg.parameterDefinitions():
                        with self.subTest(ui_level=level, param=d.name()):
                            self.assertFalse(d.flags() & Definition.Flag.FlagHidden)

    def test_add_parameter_levels(self):
        from qgis.core import QgsProcessingParameterBoolean

        for kwargs, advanced in (
            ({}, False),
            ({"advanced": True}, True),
            ({"level": LEVEL_BASIC}, False),
            ({"level": LEVEL_ADVANCED}, True),
            ({"level": LEVEL_EXPERT}, True),
            ({"level": LEVEL_BASIC, "advanced": True}, False),
        ):
            with self.subTest(kwargs=kwargs):
                fake = FakeAlgorithm()
                _add_parameter(fake, QgsProcessingParameterBoolean("X", "x"), **kwargs)
                flags = fake.added[0].flags()
                self.assertEqual(bool(flags & Definition.Flag.FlagAdvanced), advanced)
                self.assertFalse(flags & Definition.Flag.FlagHidden)
        with self.assertRaises(ValueError):
            _add_parameter(
                FakeAlgorithm(), QgsProcessingParameterBoolean("X", "x"), level="x"
            )

    def test_defaults_are_unchanged(self):
        # a promoted parameter keeps its default
        defs = {d.name(): d for d in self.algs["brdrqautocorrectborders"].parameterDefinitions()}
        self.assertEqual(defs["PREDICTIONS"].defaultValue(), 0)
        self.assertEqual(defs["ENUM_OD_STRATEGY"].defaultValue(), 3)
        self.assertEqual(defs["PROCESS_IN_BATCHES"].defaultValue(), False)

    def test_describe_advanced_values(self):
        alg = self.algs["brdrqautocorrectborders"].create()
        text = describe_advanced_values(alg, autocorrect_module.AutocorrectBordersProcessingAlgorithm.SETTINGS)
        self.assertIn("ENUM_OD_STRATEGY=SNAP_ALL_SIDE", text)
        self.assertIn("PREDICTION_STRATEGY=BEST", text)
        self.assertIn("THRESHOLD_OVERLAP_PERCENTAGE=50", text)
        self.assertIn("LOG_INFO=False", text)
        # basic parameters are not listed
        for basic in ("RELEVANT_DISTANCE", "PREDICTIONS=", "INPUT_THEMATIC"):
            self.assertNotIn(basic, text)
        alg.default_od_strategy = 1
        self.assertIn(
            "ENUM_OD_STRATEGY=AS_IS",
            describe_advanced_values(
                alg, autocorrect_module.AutocorrectBordersProcessingAlgorithm.SETTINGS
            ),
        )

    def test_updater_lists_its_advanced_values(self):
        alg = self.algs["brdrqautoupdateborders"].create()
        text = describe_advanced_values(
            alg, autoupdate_module.AutoUpdateBordersProcessingAlgorithm.SETTINGS
        )
        self.assertIn("FULL_REFERENCE_STRATEGY=NO_FULL_REFERENCE", text)
        self.assertNotIn("METADATA_FIELD", text)


if __name__ == "__main__":
    unittest.main()
