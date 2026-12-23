import datetime
import json
import os
import re
import unittest

import processing
from brdr.constants import (
    EVALUATION_FIELD_NAME,
    ID_THEME_FIELD_NAME,
    METADATA_FIELD_NAME,
)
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
from ..brdrq_utils import qt_value_to_python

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


class TestAutoUpdateBordersMetadata(unittest.TestCase):
    """The brdr_metadata round trip of the GRB Updater with live GRB data [#334]."""

    PARAMS = {
        "ENUM_REFERENCE": 0,
        "RELEVANT_DISTANCE": 5,
        "THRESHOLD_OVERLAP_PERCENTAGE": 50,
        "ENUM_OD_STRATEGY": 2,
        "ENUM_SNAP_STRATEGY": 1,
        "ENUM_PROCESSOR": 0,
        "REVIEW_PERCENTAGE": 10,
        "PREDICTION_STRATEGY": 1,
        "FULL_REFERENCE_STRATEGY": 2,
        "LOG_INFO": False,
    }

    def setUp(self):
        clear_settings_prefix("brdrqautoupdateborders")
        self.provider = BrdrQProvider()
        QGISAPP.processingRegistry().addProvider(self.provider)

    def tearDown(self):
        QGISAPP.processingRegistry().removeProvider(self.provider)
        QgsProject.instance().clear()

    def _run(self, layer, id_field, metadata_field, feedback=None):
        QgsProject.instance().addMapLayer(layer)
        params = dict(
            self.PARAMS,
            INPUT_THEMATIC=layer.name(),
            COMBOBOX_ID_THEME=id_field,
            METADATA_FIELD=metadata_field,
            WORK_FOLDER=QgsProcessingParameterFolderDestination(
                name="brdrQ"
            ).generateTemporaryDestination(),
        )
        return run_processing_or_skip(
            "brdrqprovider:brdrqautoupdateborders", params, feedback
        )

    @staticmethod
    def _assert_no_blob_text(testcase, layer):
        """No field holds the repr of a bytes/QByteArray value (b'...')."""
        bad = re.compile(r"^(b['\"]|bytearray\(|QByteArray|<PyQt)")
        for feature in layer.getFeatures():
            for field in layer.fields():
                value = feature[field.name()]
                if isinstance(value, str):
                    testcase.assertIsNone(
                        bad.match(value),
                        f"{layer.name()}.{field.name()}: {value[:80]}",
                    )

    @staticmethod
    def _metadata_values(layer):
        """[(theme id, evaluation, parsed brdr_metadata or None)] of a layer."""
        rows = []
        for feature in layer.getFeatures():
            value = qt_value_to_python(feature[METADATA_FIELD_NAME])
            parsed = json.loads(value) if value not in (None, "") else None
            rows.append((feature[ID_THEME_FIELD_NAME], feature[EVALUATION_FIELD_NAME], parsed))
        return rows

    @staticmethod
    def _is_updated(evaluation):
        return not (
            evaluation.startswith("equality")
            or evaluation in ("no_change", "not_evaluated")
        )

    def _assert_actuation(self, metadata, new=False):
        """Provenance metadata: actuation with reference geometries and
        observations. New metadata (brdr 0.20) has a timezone-aware
        result_time; metadata that was only read back may be older."""
        self.assertIsInstance(metadata, dict)
        self.assertIn("actuation", metadata)
        self.assertTrue(metadata["actuation"]["reference_geometries"])
        self.assertTrue(metadata["observations"])
        if new:
            stamp = datetime.datetime.fromisoformat(
                metadata["actuation"]["result_time"]
            )
            self.assertIsNotNone(stamp.tzinfo)

    def test_result_has_metadata_content_and_survives_rerun(self):
        # Thematic layer with a JSON-typed brdr_metadata field (GeoJSON).
        path = os.path.join(os.path.dirname(__file__), "themelayer_metadata.geojson")
        layer_theme = QgsVectorLayer(path, "themelayer_meta_roundtrip")
        input_metadata = {
            f["dossiernummer"]: qt_value_to_python(f[METADATA_FIELD_NAME])
            for f in layer_theme.getFeatures()
        }
        output = self._run(layer_theme, "dossiernummer", METADATA_FIELD_NAME)

        # (a) the RESULT layer holds real metadata, not only the field.
        result = output["OUTPUT_RESULT"]
        self.assertGreaterEqual(result.fields().indexFromName(METADATA_FIELD_NAME), 0)
        rows = self._metadata_values(result)
        updated = [r for r in rows if self._is_updated(r[1])]
        self.assertTrue(updated, "no feature updated by the live GRB data")
        for key, evaluation, metadata in rows:
            self.assertIsNotNone(metadata, f"{key} ({evaluation}) has no metadata")
            self._assert_actuation(metadata)
        for key, evaluation, metadata in updated:
            self._assert_actuation(metadata, new=True)
            # New provenance: another actuation than the one that was read.
            self.assertNotEqual(
                metadata["actuation"]["id"], input_metadata[key]["actuation"]["id"]
            )

        # (b) the CORRECTION layer keeps the metadata of the RESULT. A JSON
        # field of the thematic layer took no text and lost it (NULL).
        correction = output["OUTPUT_CORRECTION"]
        metadata_by_id = {key: metadata for key, _, metadata in rows}
        corrections = {
            f["dossiernummer"]: qt_value_to_python(f[METADATA_FIELD_NAME])
            for f in correction.getFeatures()
        }
        self.assertEqual(set(corrections), set(metadata_by_id))
        for key, value in corrections.items():
            if isinstance(value, str):
                value = json.loads(value)
            self.assertEqual(value, metadata_by_id[key], key)

        # (c) no bytes text (b'...') in any output field.
        for layer in output.values():
            if isinstance(layer, QgsVectorLayer):
                self._assert_no_blob_text(self, layer)

        # (b) a second run on the RESULT layer reads the metadata back: the
        # updated features are now recognised as equal to the actual GRB.
        second = self._run(result, "dossiernummer", METADATA_FIELD_NAME)
        rows2 = {
            key: (evaluation, metadata)
            for key, evaluation, metadata in self._metadata_values(
                second["OUTPUT_RESULT"]
            )
        }
        self.assertEqual(set(rows2), set(metadata_by_id))
        for key, (evaluation, metadata) in rows2.items():
            self._assert_actuation(metadata)
        for key, evaluation, _ in updated:
            self.assertEqual(rows2[key][0], "equality_by_id", key)

    def test_result_metadata_from_text_field(self):
        """brdr_metadata in a text field (QGIS: always text): features that
        keep their metadata come back as text, updated ones as a new dict.
        Both end up as single-encoded JSON in the RESULT layer, also when the
        first row is plain text and when a feature has no metadata at all."""
        from qgis.core import QgsFeature

        path = os.path.join(os.path.dirname(__file__), "themelayer_metadata.geojson")
        source = QgsVectorLayer(path, "themelayer_meta_source")
        layer_theme = QgsVectorLayer(
            "MultiPolygon?crs=EPSG:31370&field=dossiernummer:string"
            f"&field={METADATA_FIELD_NAME}:string(0)",
            "themelayer_meta_text",
            "memory",
        )
        features = []
        for index, source_feature in enumerate(source.getFeatures()):
            feature = QgsFeature(layer_theme.fields())
            feature.setGeometry(source_feature.geometry())
            metadata = qt_value_to_python(source_feature[METADATA_FIELD_NAME])
            # The last feature has no metadata.
            text = None if index == source.featureCount() - 1 else json.dumps(metadata)
            feature.setAttributes([source_feature["dossiernummer"], text])
            features.append(feature)
        assert layer_theme.dataProvider().addFeatures(features)

        output = self._run(layer_theme, "dossiernummer", METADATA_FIELD_NAME)
        result = output["OUTPUT_RESULT"]
        for feature in result.getFeatures():
            value = qt_value_to_python(feature[METADATA_FIELD_NAME])
            if value is None:
                continue
            self.assertIsInstance(value, str)
            self.assertIsInstance(json.loads(value), dict, value[:80])
        with_metadata = [r for r in self._metadata_values(result) if r[2] is not None]
        self.assertGreaterEqual(len(with_metadata), source.featureCount() - 1)
        for layer in output.values():
            if isinstance(layer, QgsVectorLayer):
                self._assert_no_blob_text(self, layer)

    def test_metadata_text_of_older_files_is_read(self):
        """brdr_metadata text that was encoded twice, Python text and text cut
        off (Shapefile field): the first two are converted and used as the
        earlier alignment (same evaluation as plain JSON text), the last is
        reported and ignored; the user is told in the log."""
        from qgis.core import QgsFeature, QgsProcessingFeedback

        class Feedback(QgsProcessingFeedback):
            def __init__(self):
                super().__init__()
                self.warnings, self.infos = [], []

            def pushWarning(self, text):
                self.warnings.append(text)
                super().pushWarning(text)

            def pushInfo(self, text):
                self.infos.append(text)
                super().pushInfo(text)

        path = os.path.join(os.path.dirname(__file__), "themelayer_metadata.geojson")
        source = QgsVectorLayer(path, "themelayer_meta_source")
        source_features = list(source.getFeatures())
        texts = [
            json.dumps(qt_value_to_python(f[METADATA_FIELD_NAME]))
            for f in source_features
        ]

        def forms(kind):
            # feature 0: JSON text; 1: encoded twice; 2: Python text; 3: cut off
            def convert(index, text):
                if kind == "plain" or index == 0:
                    return text
                if index == 1:
                    return json.dumps(text)
                if index == 2:
                    return repr(json.loads(text))
                if index == 3:
                    return text[:254]
                return text
            return [convert(i, t) for i, t in enumerate(texts)]

        def run(kind):
            layer = QgsVectorLayer(
                "MultiPolygon?crs=EPSG:31370&field=dossiernummer:string"
                f"&field={METADATA_FIELD_NAME}:string(0)",
                f"themelayer_meta_{kind}",
                "memory",
            )
            features = []
            for source_feature, text in zip(source_features, forms(kind)):
                feature = QgsFeature(layer.fields())
                feature.setGeometry(source_feature.geometry())
                feature.setAttributes([source_feature["dossiernummer"], text])
                features.append(feature)
            assert layer.dataProvider().addFeatures(features)
            feedback = Feedback()
            output = self._run(layer, "dossiernummer", METADATA_FIELD_NAME, feedback)
            evaluations = {}
            for feature in output["OUTPUT_RESULT"].getFeatures():
                evaluations.setdefault(feature[ID_THEME_FIELD_NAME], []).append(
                    feature[EVALUATION_FIELD_NAME]
                )
            QgsProject.instance().clear()
            return evaluations, feedback

        plain, plain_feedback = run("plain")
        mixed, feedback = run("mixed")

        ids = [f["dossiernummer"] for f in source_features]
        for key in ids[:3]:
            self.assertEqual(mixed[key], plain[key], key)
        self.assertFalse(
            [w for w in plain_feedback.warnings if METADATA_FIELD_NAME in w]
        )
        self.assertTrue(
            any("2 value(s) were JSON text encoded more than once" in t for t in feedback.infos),
            feedback.infos,
        )
        self.assertTrue(
            any("1 value(s) are not valid brdr metadata" in w for w in feedback.warnings),
            feedback.warnings,
        )

    def test_result_metadata_without_input_metadata(self):
        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        layer_theme = QgsVectorLayer(path, "themelayer_meta_none")
        output = self._run(layer_theme, "theme_identifier", "")
        result = output["OUTPUT_RESULT"]
        self.assertGreaterEqual(result.fields().indexFromName(METADATA_FIELD_NAME), 0)
        rows = self._metadata_values(result)
        updated = [r for r in rows if self._is_updated(r[1])]
        if not updated:
            self.skipTest("no feature updated by the live GRB data")
        for key, evaluation, metadata in updated:
            self._assert_actuation(metadata, new=True)
        for layer in output.values():
            if isinstance(layer, QgsVectorLayer):
                self._assert_no_blob_text(self, layer)
