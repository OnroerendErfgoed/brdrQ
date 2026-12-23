"""Names, ids, parameters and enum options are a contract (stored in models and
settings): tool names may change, these may not [#368]. The tool names of the menu,
toolbar and Toolbox must also be the same."""

import unittest
from unittest import mock

from processing.core.Processing import Processing
from qgis.core import QgsProcessingParameterEnum

from .test_utils import isolate_reference_settings
from .utilities import get_qgis_app
from .. import brdrq_algorithm_autocorrectborders as autocorrect_module
from ..brdrq_plugin import BrdrQPlugin
from ..brdrq_provider import BrdrQProvider
from .test_toolbar import FakeIface

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()

# Snapshot taken on `development` before the rename: per algorithm id the group id,
# the parameters and outputs (name, type, order) and the option list of every enum
# (ENUM_REFERENCE is covered by test_reference_registry.py).
EXPECTED = {'brdrqautocorrectborders': {'enums': {'ENUM_OD_STRATEGY': ['EXCLUDE',
                                                            'AS_IS',
                                                            'SNAP_INNER_SIDE',
                                                            'SNAP_ALL_SIDE'],
                                       'ENUM_PROCESSOR': ['AlignerGeometryProcessor',
                                                          'NetworkGeometryProcessor',
                                                          'SnapGeometryProcessor',
                                                          'DieussaertGeometryProcessor'],
                                       'ENUM_SNAP_STRATEGY': ['ONLY_VERTICES',
                                                              'PREFER_VERTICES',
                                                              'PREFER_ENDS_AND_ANGLES',
                                                              'NO_PREFERENCE'],
                                       'FULL_REFERENCE_STRATEGY': ['ONLY_FULL_REFERENCE',
                                                                   'PREFER_FULL_REFERENCE',
                                                                   'NO_FULL_REFERENCE'],
                                       'PREDICTIONS': ['NO_PREDICTIONS', 'PREDICTIONS'],
                                       'PREDICTION_STRATEGY': ['ALL', 'BEST', 'ORIGINAL']},
                             'groupId': 'brdrq_generic',
                             'outputs': [['OUTPUT_RESULT', 'QgsProcessingOutputVectorLayer'],
                                         ['OUTPUT_RESULT_DIFF', 'QgsProcessingOutputVectorLayer'],
                                         ['OUTPUT_RESULT_DIFF_PLUS',
                                          'QgsProcessingOutputVectorLayer'],
                                         ['OUTPUT_RESULT_DIFF_MIN',
                                          'QgsProcessingOutputVectorLayer'],
                                         ['OUTPUT_CORRECTION', 'QgsProcessingOutputVectorLayer'],
                                         ['OUTPUT_NOT_CHANGED', 'QgsProcessingOutputVectorLayer']],
                             'params': [['INPUT_THEMATIC', 'QgsProcessingParameterFeatureSource'],
                                        ['COMBOBOX_ID_THEME', 'QgsProcessingParameterField'],
                                        ['ENUM_REFERENCE', 'QgsProcessingParameterEnum'],
                                        ['INPUT_REFERENCE', 'QgsProcessingParameterFeatureSource'],
                                        ['COMBOBOX_ID_REFERENCE', 'QgsProcessingParameterField'],
                                        ['RELEVANT_DISTANCE', 'QgsProcessingParameterNumber'],
                                        ['PREDICTIONS', 'QgsProcessingParameterEnum'],
                                        ['PREDICTION_STRATEGY', 'QgsProcessingParameterEnum'],
                                        ['FULL_REFERENCE_STRATEGY', 'QgsProcessingParameterEnum'],
                                        ['ENUM_PROCESSOR', 'QgsProcessingParameterEnum'],
                                        ['ENUM_OD_STRATEGY', 'QgsProcessingParameterEnum'],
                                        ['ENUM_SNAP_STRATEGY', 'QgsProcessingParameterEnum'],
                                        ['THRESHOLD_OVERLAP_PERCENTAGE',
                                         'QgsProcessingParameterNumber'],
                                        ['WORK_FOLDER', 'QgsProcessingParameterFile'],
                                        ['REVIEW_PERCENTAGE', 'QgsProcessingParameterNumber'],
                                        ['PROCESS_IN_BATCHES', 'QgsProcessingParameterBoolean'],
                                        ['GENERATE_CORRECTION_LAYER',
                                         'QgsProcessingParameterBoolean'],
                                        ['LOAD_OUTPUT_LAYERS', 'QgsProcessingParameterBoolean'],
                                        ['ADD_METADATA', 'QgsProcessingParameterBoolean'],
                                        ['ADD_ATTRIBUTES', 'QgsProcessingParameterBoolean'],
                                        ['SHOW_INTERMEDIATE_LAYERS',
                                         'QgsProcessingParameterBoolean'],
                                        ['LOG_INFO', 'QgsProcessingParameterBoolean'],
                                        ['GENERATE_NOT_CHANGED_LAYER',
                                         'QgsProcessingParameterBoolean']]},
 'brdrqautoupdateborders': {'enums': {'ENUM_OD_STRATEGY': ['EXCLUDE',
                                                           'AS_IS',
                                                           'SNAP_INNER_SIDE',
                                                           'SNAP_ALL_SIDE'],
                                      'ENUM_PROCESSOR': ['AlignerGeometryProcessor',
                                                         'NetworkGeometryProcessor',
                                                         'SnapGeometryProcessor',
                                                         'DieussaertGeometryProcessor'],
                                      'ENUM_SNAP_STRATEGY': ['ONLY_VERTICES',
                                                             'PREFER_VERTICES',
                                                             'PREFER_ENDS_AND_ANGLES',
                                                             'NO_PREFERENCE'],
                                      'FULL_REFERENCE_STRATEGY': ['ONLY_FULL_REFERENCE',
                                                                  'PREFER_FULL_REFERENCE',
                                                                  'NO_FULL_REFERENCE'],
                                      'PREDICTION_STRATEGY': ['ALL', 'BEST', 'ORIGINAL']},
                            'groupId': 'brdrq_grb',
                            'outputs': [['OUTPUT_RESULT', 'QgsProcessingOutputVectorLayer'],
                                        ['OUTPUT_RESULT_DIFF', 'QgsProcessingOutputVectorLayer'],
                                        ['OUTPUT_RESULT_DIFF_PLUS',
                                         'QgsProcessingOutputVectorLayer'],
                                        ['OUTPUT_RESULT_DIFF_MIN',
                                         'QgsProcessingOutputVectorLayer'],
                                        ['OUTPUT_CORRECTION', 'QgsProcessingOutputVectorLayer'],
                                        ['OUTPUT_NOT_CHANGED', 'QgsProcessingOutputVectorLayer']],
                            'params': [['INPUT_THEMATIC', 'QgsProcessingParameterFeatureSource'],
                                       ['COMBOBOX_ID_THEME', 'QgsProcessingParameterField'],
                                       ['ENUM_REFERENCE', 'QgsProcessingParameterEnum'],
                                       ['RELEVANT_DISTANCE', 'QgsProcessingParameterNumber'],
                                       ['PREDICTION_STRATEGY', 'QgsProcessingParameterEnum'],
                                       ['FULL_REFERENCE_STRATEGY', 'QgsProcessingParameterEnum'],
                                       ['ENUM_PROCESSOR', 'QgsProcessingParameterEnum'],
                                       ['ENUM_OD_STRATEGY', 'QgsProcessingParameterEnum'],
                                       ['ENUM_SNAP_STRATEGY', 'QgsProcessingParameterEnum'],
                                       ['THRESHOLD_OVERLAP_PERCENTAGE',
                                        'QgsProcessingParameterNumber'],
                                       ['METADATA_FIELD', 'QgsProcessingParameterField'],
                                       ['WORK_FOLDER', 'QgsProcessingParameterFile'],
                                       ['REVIEW_PERCENTAGE', 'QgsProcessingParameterNumber'],
                                       ['GENERATE_CORRECTION_LAYER',
                                        'QgsProcessingParameterBoolean'],
                                       ['LOAD_OUTPUT_LAYERS', 'QgsProcessingParameterBoolean'],
                                       ['LOG_INFO', 'QgsProcessingParameterBoolean'],
                                       ['GENERATE_NOT_CHANGED_LAYER',
                                        'QgsProcessingParameterBoolean']]},
 'brdrqcopygeometries': {'enums': {'STATES': ['not_changed',
                                              'auto_updated',
                                              'manual_updated',
                                              'to_review',
                                              'to_update',
                                              'none']},
                         'groupId': 'brdrq_generic',
                         'outputs': [['COPIED', 'QgsProcessingOutputNumber']],
                         'params': [['INPUT_ORIGINAL', 'QgsProcessingParameterVectorLayer'],
                                    ['ID_FIELD', 'QgsProcessingParameterField'],
                                    ['INPUT_CORRECTION', 'QgsProcessingParameterVectorLayer'],
                                    ['STATES', 'QgsProcessingParameterEnum']]}}


class TestToolNames(unittest.TestCase):
    def setUp(self):
        isolate_reference_settings(self)
        patcher = mock.patch.object(autocorrect_module, "refresh_reference_options")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.provider = BrdrQProvider()
        self.provider.loadAlgorithms()

    def test_ids_parameters_and_enum_order_are_unchanged(self):
        actual = {}
        for alg in self.provider.algorithms():
            actual[alg.name()] = {
                "groupId": alg.groupId(),
                # The position of a parameter in the dialog is not a contract
                # (it moves with the basic/advanced split, #373: see
                # test_parameter_levels.py); names and types are.
                "params": sorted(
                    [d.name(), type(d).__name__] for d in alg.parameterDefinitions()
                ),
                "outputs": [
                    [d.name(), type(d).__name__] for d in alg.outputDefinitions()
                ],
                "enums": {
                    d.name(): list(d.options())
                    for d in alg.parameterDefinitions()
                    if isinstance(d, QgsProcessingParameterEnum)
                    and d.name() != "ENUM_REFERENCE"
                },
            }
        expected = {
            name: dict(snapshot, params=sorted(snapshot["params"]))
            for name, snapshot in EXPECTED.items()
        }
        self.assertEqual(actual, expected)
        self.assertEqual(self.provider.id(), "brdrqprovider")

    def test_parameter_descriptions_are_plain_text(self):
        for alg in self.provider.algorithms():
            for param in alg.parameterDefinitions():
                text = param.description()
                self.assertNotIn("<", text, (alg.name(), param.name()))
                # no raw parameter names; field and layer names are fine
                for allowed in ("NOT_CHANGED", "brdrq_state"):
                    text = text.replace(allowed, "")
                self.assertNotIn("_", text, (alg.name(), param.name()))
                self.assertFalse(text.isupper(), (alg.name(), param.name()))

    def test_toolbox_names_match_the_menu_names(self):
        with mock.patch(BrdrQPlugin.__module__ + ".refresh_reference_options"), \
                mock.patch(BrdrQPlugin.__module__ + ".brdrq_config.ensure_defaults"):
            plugin = BrdrQPlugin(FakeIface())
            plugin.initGui()
        self.addCleanup(plugin.unload)
        menu_names = {
            a.objectName(): a.text()
            for a in plugin.actions
            if a.objectName().startswith("brdrq_")
        }
        display = {a.name(): a.displayName() for a in plugin.provider.algorithms()}
        self.assertEqual(
            display["brdrqautocorrectborders"], menu_names["brdrq_autocorrectborders"]
        )
        self.assertEqual(
            display["brdrqautoupdateborders"], menu_names["brdrq_autoupdateborders"]
        )
        self.assertEqual(
            display["brdrqcopygeometries"], menu_names["brdrq_copygeometries"]
        )
        groups = {a.name(): a.group() for a in plugin.provider.algorithms()}
        self.assertEqual(groups["brdrqautocorrectborders"], plugin.menu_generic.title())
        self.assertEqual(groups["brdrqautoupdateborders"], plugin.menu_grb.title())
        for alg in plugin.provider.algorithms():
            self.assertTrue(alg.shortDescription(), alg.name())
        for action in plugin.actions:
            self.assertTrue(action.toolTip(), action.objectName())


if __name__ == "__main__":
    unittest.main()
