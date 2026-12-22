import os
import unittest

import processing
from brdr.constants import EVALUATION_FIELD_NAME, METADATA_FIELD_NAME
from processing.core.Processing import Processing
from qgis.core import QgsMapLayer
from qgis.core import QgsProcessingFeatureSourceDefinition
from qgis.core import QgsProcessingParameterFolderDestination
from qgis.core import (
    QgsProject,
    QgsVectorLayer,
)
from qgis.gui import QgsMapCanvas

from .utilities import clear_settings_prefix, get_qgis_app, run_processing_or_skip
from ..brdrq_provider import BrdrQProvider

CANVAS: QgsMapCanvas
QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()

class TestAutoUpdateBorders(unittest.TestCase):
    def setUp(self):
        # Algorithms store their last parameters (e.g. LOAD_OUTPUT_LAYERS) as
        # defaults: start every test from the plugin defaults.
        clear_settings_prefix("brdrqautoupdateborders")
        self.provider = BrdrQProvider()
        QGISAPP.processingRegistry().addProvider(self.provider)

        # self.settings = QgsSettings()
        #
        # # Reset specifiek jouw plugin/provider settings
        # # Gebruik de juiste prefix die jouw algoritme gebruikt
        # prefix = "brdrqautoupdateborders/"
        #
        # for key in self.settings.allKeys():
        #     if key.startswith(prefix):
        #         self.settings.remove(key)
        # # Forceer het wegschrijven naar schijf/geheugen
        # self.settings.sync()

    def tearDown(self):
        QGISAPP.processingRegistry().removeProvider(self.provider)
        QgsProject.instance().clear()

    def test_autoupdateborders(self):

        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)
        output = run_processing_or_skip(
            "brdrqprovider:brdrqautoupdateborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "ENUM_REFERENCE": 0,
                "METADATA_FIELD": "",
                "RELEVANT_DISTANCE": 5,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "ENUM_OD_STRATEGY": 2,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "WORK_FOLDER": foldername,
                "REVIEW_PERCENTAGE": 10,
                "PREDICTION_STRATEGY": 1,
                "FULL_REFERENCE_STRATEGY": 2,
                "LOG_INFO": True,
            },
        )

        featurecount = layer_theme.featureCount()
        assert len(output)==5
        for o in output.values():
            assert isinstance(o,QgsVectorLayer)
            assert o.featureCount()==featurecount

    def test_autoupdateborders_without_correctionlayer(self):

        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)
        output = run_processing_or_skip(
            "brdrqprovider:brdrqautoupdateborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "ENUM_REFERENCE": 0,
                "METADATA_FIELD": "",
                "RELEVANT_DISTANCE": 5,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "ENUM_OD_STRATEGY": 2,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "WORK_FOLDER": foldername,
                "REVIEW_PERCENTAGE": 10,
                "GENERATE_CORRECTION_LAYER": False,
                "PREDICTION_STRATEGY": 1,
                "FULL_REFERENCE_STRATEGY": 2,
                "LOG_INFO": True,
            },
        )

        featurecount = layer_theme.featureCount()
        assert len(output)==5
        assert output["OUTPUT_CORRECTION"] is None
        for output_name in [
            "OUTPUT_RESULT",
            "OUTPUT_RESULT_DIFF",
            "OUTPUT_RESULT_DIFF_PLUS",
            "OUTPUT_RESULT_DIFF_MIN",
        ]:
            layer = output[output_name]
            assert isinstance(layer,QgsVectorLayer)
            assert layer.featureCount()==featurecount

    def test_autoupdateborders_not_changed_layer(self):
        """GENERATE_NOT_CHANGED_LAYER: NOT_CHANGED holds the unchanged and not evaluated features [#228]."""
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)
        parameters = {
            "INPUT_THEMATIC": themelayername,
            "COMBOBOX_ID_THEME": "theme_identifier",
            "ENUM_REFERENCE": 0,
            "METADATA_FIELD": "",
            "RELEVANT_DISTANCE": 5,
            "WORK_FOLDER": foldername,
            "REVIEW_PERCENTAGE": 10,
            "GENERATE_CORRECTION_LAYER": False,
            "LOG_INFO": False,
        }
        # off (default): outputs unchanged
        output = run_processing_or_skip(
            "brdrqprovider:brdrqautoupdateborders", dict(parameters)
        )
        assert "OUTPUT_NOT_CHANGED" not in output
        assert not QgsProject.instance().mapLayersByName("NOT_CHANGED")

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautoupdateborders",
            dict(parameters, GENERATE_NOT_CHANGED_LAYER=True),
        )
        assert len(output) == 6
        result = output["OUTPUT_RESULT"]
        not_changed = output["OUTPUT_NOT_CHANGED"]
        assert isinstance(not_changed, QgsVectorLayer)
        expected = {
            f["theme_identifier"]
            for f in result.getFeatures()
            if f["brdrq_state"] == "not_changed" or f[EVALUATION_FIELD_NAME] == "not_evaluated"
        }
        original = {f["theme_identifier"]: f for f in layer_theme.getFeatures()}
        assert {f["theme_identifier"] for f in not_changed.getFeatures()} == expected
        for feat in not_changed.getFeatures():
            orig = original[feat["theme_identifier"]]
            assert feat.geometry().equals(orig.geometry())
            for name in layer_theme.fields().names():
                assert feat[name] == orig[name]

        # Run again on the updated geometries: nothing changed any more, so
        # every input feature is in NOT_CHANGED.
        updated = QgsVectorLayer(result.source(), "updated_theme", "ogr")
        QgsProject.instance().addMapLayer(updated)
        output = run_processing_or_skip(
            "brdrqprovider:brdrqautoupdateborders",
            dict(
                parameters,
                INPUT_THEMATIC="updated_theme",
                GENERATE_NOT_CHANGED_LAYER=True,
            ),
        )
        assert updated.featureCount() > 0
        assert output["OUTPUT_NOT_CHANGED"].featureCount() == updated.featureCount()

    def test_autoupdateborders_selection(self):

        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)
        # make a selection of the first feature
        if (
            layer_theme and
            layer_theme.type() == QgsMapLayer.LayerType.VectorLayer and
            layer_theme.featureCount() > 0
        ):
            first_feature = next(layer_theme.getFeatures())  # Haalt de eerste feature op
            layer_theme.select(first_feature.id())
        source = QgsProcessingFeatureSourceDefinition(
            layer_theme.id(), selectedFeaturesOnly=True, featureLimit=-1
        )

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautoupdateborders",
            {
                "INPUT_THEMATIC": source,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "ENUM_REFERENCE": 0,
                "METADATA_FIELD": "",
                "RELEVANT_DISTANCE": 5,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "ENUM_OD_STRATEGY": 2,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "WORK_FOLDER": foldername,
                "REVIEW_PERCENTAGE": 10,
                "PREDICTION_STRATEGY": 1,
                "FULL_REFERENCE_STRATEGY": 2,
                "LOG_INFO": True,
            },
        )

        featurecount = layer_theme.featureCount()
        assert len(output)==5
        for o in output.values():
            assert isinstance(o,QgsVectorLayer)
            assert o.featureCount()==1

    def test_autoupdateborders_metadata(self):

        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_metadata.geojson")
        themelayername = "themelayer_test_metadata"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)
        output = run_processing_or_skip(
            "brdrqprovider:brdrqautoupdateborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "dossiernummer",
                "ENUM_REFERENCE": 0,
                "METADATA_FIELD": METADATA_FIELD_NAME,
                "RELEVANT_DISTANCE": 5,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "ENUM_OD_STRATEGY": 2,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "WORK_FOLDER": foldername,
                "REVIEW_PERCENTAGE": 10,
                "PREDICTION_STRATEGY": 1,
                "FULL_REFERENCE_STRATEGY": 2,
                "LOG_INFO": True,
            },
        )

        featurecount = layer_theme.featureCount()
        assert len(output)==5
        for o in output.values():
            assert isinstance(o,QgsVectorLayer)
            assert 0<o.featureCount()<=featurecount

    def test_autoupdateborders_null_metadata(self):
        # A NULL brdr_metadata value is treated as "no metadata".
        from qgis.core import QgsFeature

        from ..brdrq_utils import qt_value_to_python

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        source = QgsVectorLayer(path, "themelayer_source")
        layer_theme = QgsVectorLayer(
            "MultiPolygon?crs=EPSG:31370&field=theme_identifier:string"
            f"&field={METADATA_FIELD_NAME}:string",
            "themelayer_null_metadata",
            "memory",
        )
        assert layer_theme.isValid()
        features = []
        for source_feature in source.getFeatures():
            feature = QgsFeature(layer_theme.fields())
            feature.setGeometry(source_feature.geometry())
            feature.setAttributes([str(source_feature["theme_identifier"]), None])
            features.append(feature)
        assert layer_theme.dataProvider().addFeatures(features)
        assert all(
            qt_value_to_python(f[METADATA_FIELD_NAME]) is None
            for f in layer_theme.getFeatures()
        )
        QgsProject.instance().addMapLayer(layer_theme)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautoupdateborders",
            {
                "INPUT_THEMATIC": layer_theme.name(),
                "COMBOBOX_ID_THEME": "theme_identifier",
                "ENUM_REFERENCE": 0,
                "METADATA_FIELD": METADATA_FIELD_NAME,
                "RELEVANT_DISTANCE": 5,
                "WORK_FOLDER": QgsProcessingParameterFolderDestination(
                    name="brdrQ"
                ).generateTemporaryDestination(),
                "GENERATE_CORRECTION_LAYER": False,
                "LOG_INFO": False,
            },
        )
        result = output["OUTPUT_RESULT"]
        assert isinstance(result, QgsVectorLayer)
        assert result.featureCount() == layer_theme.featureCount()

    def test_autoupdateborders_dossier_test_geometrycollection_regression(self):
        """Run GRB Updater with the dataset from the GeometryCollection bug report."""

        foldername = QgsProcessingParameterFolderDestination(
            name="brdrQ"
        ).generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "dossier_test.geojson")
        themelayername = "dossier_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        self.assertTrue(layer_theme.isValid())
        # The checked-in regression fixture is a five-feature sample of the
        # original 2272-feature dossier dataset.
        self.assertEqual(layer_theme.featureCount(), 5)
        QgsProject.instance().addMapLayer(layer_theme)

        # The test is intentionally expected to complete without the
        # "GeometryCollection cannot be used" error reported for GRBUpdater.
        output = run_processing_or_skip(
            "brdrqprovider:brdrqautoupdateborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "gid",
                "ENUM_REFERENCE": 0,
                "METADATA_FIELD": "",
                "RELEVANT_DISTANCE": 5,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "ENUM_OD_STRATEGY": 2,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "WORK_FOLDER": foldername,
                "REVIEW_PERCENTAGE": 10,
                "PREDICTION_STRATEGY": 1,
                "FULL_REFERENCE_STRATEGY": 2,
                "LOG_INFO": True,
            },
        )
        featurecount = layer_theme.featureCount()

        assert len(output)==5
        for o in output.values():
            assert isinstance(o,QgsVectorLayer)
            assert 0<=o.featureCount()<=featurecount



class TestAutoUpdateBordersReferenceLayer(unittest.TestCase):
    """The chosen GRB reference layer is added to the result group [#322]."""

    def setUp(self):
        clear_settings_prefix("brdrqautoupdateborders")
        self.provider = BrdrQProvider()
        QGISAPP.processingRegistry().addProvider(self.provider)

    def tearDown(self):
        QGISAPP.processingRegistry().removeProvider(self.provider)
        QgsProject.instance().clear()

    def _run(self, load_output_layers):
        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        layer_theme = QgsVectorLayer(path, "themelayer_test")
        QgsProject.instance().addMapLayer(layer_theme)
        return run_processing_or_skip(
            "brdrqprovider:brdrqautoupdateborders",
            {
                "INPUT_THEMATIC": "themelayer_test",
                "COMBOBOX_ID_THEME": "theme_identifier",
                "ENUM_REFERENCE": 0,
                "METADATA_FIELD": "",
                "RELEVANT_DISTANCE": 5,
                "WORK_FOLDER": QgsProcessingParameterFolderDestination(
                    name="brdrQ"
                ).generateTemporaryDestination(),
                "GENERATE_CORRECTION_LAYER": False,
                "LOAD_OUTPUT_LAYERS": load_output_layers,
                "LOG_INFO": False,
            },
        )

    def test_reference_layer_in_result_group(self):
        self._run(True)
        root = QgsProject.instance().layerTreeRoot()
        groups = [g for g in root.findGroups() if g.name().startswith("brdrQ")]
        self.assertEqual(len(groups), 1)
        group = groups[0]
        reference_nodes = [
            n for n in group.findLayers() if n.name().startswith("ADP_")
        ]
        self.assertEqual(len(reference_nodes), 1)
        node = reference_nodes[0]
        self.assertTrue(node.isVisible())
        self.assertGreater(node.layer().featureCount(), 0)

    def test_no_reference_layer_without_load_output_layers(self):
        self._run(False)
        names = [lyr.name() for lyr in QgsProject.instance().mapLayers().values()]
        self.assertFalse([n for n in names if n.startswith(("ADP_", "brdrQ_"))])
        groups = QgsProject.instance().layerTreeRoot().findGroups()
        self.assertFalse([g for g in groups if g.name().startswith("brdrQ")])
