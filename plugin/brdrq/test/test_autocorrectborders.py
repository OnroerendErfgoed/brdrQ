import datetime
import json
import os
import re
import unittest
from unittest import mock

import processing
from processing.core.Processing import Processing
from qgis.core import (
    QgsProcessingException,
    QgsMapLayer,
    QgsFeature,
    QgsProcessingFeatureSourceDefinition,
)
from qgis.core import QgsProcessingParameterFolderDestination
from qgis.core import (
    QgsProject,
    QgsVectorLayer,
)
from qgis.core import QgsProcessingFeedback, QgsSettings
from qgis.PyQt.QtCore import QDate, QDateTime, QTime
from qgis.gui import QgsMapCanvas

from .utilities import (
    clear_settings_prefix,
    find_reference_option_index,
    get_qgis_app,
    run_processing_or_skip,
)
from ..brdrq_provider import BrdrQProvider
from ..brdrq_utils import (
    ENUM_REFERENCE_OPTIONS,
    attributes_to_python,
    qt_value_to_python,
)

class RecordingFeedback(QgsProcessingFeedback):
    """Processing feedback that records the info and warning messages."""

    def __init__(self):
        super().__init__()
        self.infos = []
        self.warnings = []

    def pushInfo(self, info):
        self.infos.append(info)
        super().pushInfo(info)

    def pushWarning(self, warning):
        self.warnings.append(warning)
        super().pushWarning(warning)


CANVAS: QgsMapCanvas
QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()

class TestAutoCorrectBorders(unittest.TestCase):
    def setUp(self):
        # Algorithms store their last parameters (e.g. LOAD_OUTPUT_LAYERS) as
        # defaults: start every test from the plugin defaults.
        clear_settings_prefix("brdrqautocorrectborders")
        self.provider = BrdrQProvider()
        QGISAPP.processingRegistry().addProvider(self.provider)

        # self.settings = QgsSettings()
        #
        # # Reset specifiek jouw plugin/provider settings
        # # Gebruik de juiste prefix die jouw algoritme gebruikt
        # prefix = "brdrqautocorrectborders"
        #
        # for key in self.settings.allKeys():
        #     if key.startswith(prefix):
        #         self.settings.remove(key)
        # # Forceer het wegschrijven naar schijf/geheugen
        # self.settings.sync()

    def tearDown(self):
        QGISAPP.processingRegistry().removeProvider(self.provider)
        QgsProject.instance().clear()

    def test_autocorrectborders(self):
        # See https://gis.stackexchange.com/a/276979/4972 for a list of algorithms
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 2,
                "ENUM_REFERENCE": 1,
                "INPUT_REFERENCE": None,
                "COMBOBOX_ID_REFERENCE": None,
                "WORK_FOLDER": foldername,
                "ENUM_OD_STRATEGY": 1,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "FULL_REFERENCE_STRATEGY": 2,
                "PREDICTION_STRATEGY": 0,
                "REVIEW_PERCENTAGE": 10,
                "ADD_METADATA": True,
                "STABILITY": True,
                "ADD_ATTRIBUTES": True,
                "SHOW_INTERMEDIATE_LAYERS": True,
                "PREDICTIONS": 0,
                "LOG_INFO": False,
            },
        )
        featurecount = layer_theme.featureCount()
        assert len(output)==5
        for o in output.values():
            assert isinstance(o,QgsVectorLayer)
            assert o.featureCount()==featurecount

    def test_autocorrectborders_reference_that_is_not_enabled_still_runs(self):
        """Switching a source off in the brdrQ Settings only filters the dialog: the
        stored index of a model/script keeps working in processing.run (#371)."""
        from .. import brdrq_config as config
        from .. import brdrq_reference_registry as registry
        from .test_utils import _FakeSettings

        _FakeSettings.store = {}
        patcher = mock.patch.object(config, "QgsSettings", _FakeSettings)
        patcher.start()
        self.addCleanup(patcher.stop)
        keys = [s.key for s in registry.all_sources()]
        config.set_reference_enabled([k for k in keys if not k.startswith("grb:")], keys)
        self.assertFalse(config.is_reference_enabled("grb:ADP"))
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()
        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 2,
                "ENUM_REFERENCE": registry.index_of("grb:ADP"),
                "WORK_FOLDER": foldername,
                "PREDICTIONS": 0,
                "LOG_INFO": False,
            },
        )
        assert isinstance(output["OUTPUT_RESULT"], QgsVectorLayer)
        assert output["OUTPUT_RESULT"].featureCount() == layer_theme.featureCount()

    def test_autocorrectborders_without_correctionlayer(self):
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        path = os.path.join(os.path.dirname(__file__), "referencelayer_test.geojson")
        referencelayername = "referencelayer_test"
        layer_reference = QgsVectorLayer(path, referencelayername)
        QgsProject.instance().addMapLayer(layer_reference)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 2,
                "ENUM_REFERENCE": 0,
                "INPUT_REFERENCE": referencelayername,
                "COMBOBOX_ID_REFERENCE": "CAPAKEY",
                "WORK_FOLDER": foldername,
                "ENUM_OD_STRATEGY": 1,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "FULL_REFERENCE_STRATEGY": 2,
                "PREDICTION_STRATEGY": 0,
                "REVIEW_PERCENTAGE": 10,
                "GENERATE_CORRECTION_LAYER": False,
                "ADD_METADATA": True,
                "STABILITY": True,
                "ADD_ATTRIBUTES": True,
                "SHOW_INTERMEDIATE_LAYERS": True,
                "PREDICTIONS": 0,
                "LOG_INFO": False,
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

    def _run_with_load_warnings(self, log_info):
        # brdr reports load-time warnings (Z/M dropped, ...) to its feedback
        # object: they must reach the user as ONE aggregated warning per kind,
        # also with LOG_INFO off [#364]. brdrQ drops Z/M before brdr sees the
        # data, so the warnings are injected into the load of brdr.
        from brdr.aligner import Aligner

        original_load = Aligner.load_thematic_data

        def load_with_warnings(aligner, loader):
            for n in range(1, 6):
                aligner.logger.feedback_warning(
                    "Z values dropped during loading: brdr works in 2D and its "
                    f"output is always 2D ({n} of 10 geometries had Z values, "
                    "0 had M values)."
                )
            aligner.logger.feedback_info("Aligner info message")
            return original_load(aligner, loader)

        foldername = QgsProcessingParameterFolderDestination(
            name="brdrQ"
        ).generateTemporaryDestination()
        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        layer_theme = QgsVectorLayer(path, "themelayer_test")
        QgsProject.instance().addMapLayer(layer_theme)
        path = os.path.join(os.path.dirname(__file__), "referencelayer_test.geojson")
        layer_reference = QgsVectorLayer(path, "referencelayer_test")
        QgsProject.instance().addMapLayer(layer_reference)

        feedback = RecordingFeedback()
        with mock.patch.object(Aligner, "load_thematic_data", load_with_warnings):
            processing.run(
                "brdrqprovider:brdrqautocorrectborders",
                {
                    "INPUT_THEMATIC": "themelayer_test",
                    "COMBOBOX_ID_THEME": "theme_identifier",
                    "RELEVANT_DISTANCE": 2,
                    "ENUM_REFERENCE": 0,
                    "INPUT_REFERENCE": "referencelayer_test",
                    "COMBOBOX_ID_REFERENCE": "CAPAKEY",
                    "WORK_FOLDER": foldername,
                    "ENUM_OD_STRATEGY": 1,
                    "ENUM_SNAP_STRATEGY": 1,
                    "ENUM_PROCESSOR": 0,
                    "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                    "FULL_REFERENCE_STRATEGY": 2,
                    "PREDICTION_STRATEGY": 0,
                    "REVIEW_PERCENTAGE": 10,
                    "ADD_METADATA": True,
                    "STABILITY": True,
                    "ADD_ATTRIBUTES": True,
                    "PREDICTIONS": 0,
                    "LOG_INFO": log_info,
                },
                feedback=feedback,
            )
        return feedback

    def test_autocorrectborders_aggregated_brdr_warnings(self):
        feedback = self._run_with_load_warnings(log_info=False)
        zm = [w for w in feedback.warnings if "Z/M values" in w]
        self.assertEqual(len(zm), 1, feedback.warnings)
        self.assertIn("5 message(s)", zm[0])
        # info messages of brdr stay out of the log without LOG_INFO
        self.assertFalse([i for i in feedback.infos if "Aligner info message" in i])

    def test_autocorrectborders_local_reference_other_crs(self):
        # A local reference layer in another CRS is reprojected to the CRS of
        # the thematic layer, so the result equals that of the same reference
        # in the thematic CRS.
        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        path = os.path.join(os.path.dirname(__file__), "referencelayer_test.geojson")
        layer_reference = QgsVectorLayer(path, "referencelayer_test")
        QgsProject.instance().addMapLayer(layer_reference)
        layer_reference_3812 = processing.run(
            "native:reprojectlayer",
            {
                "INPUT": layer_reference,
                "TARGET_CRS": "EPSG:3812",
                "OUTPUT": "memory:referencelayer_3812",
            },
        )["OUTPUT"]
        assert layer_reference_3812.crs().authid() == "EPSG:3812"
        QgsProject.instance().addMapLayer(layer_reference_3812)

        def result_areas(reference_layer):
            output = run_processing_or_skip(
                "brdrqprovider:brdrqautocorrectborders",
                {
                    "INPUT_THEMATIC": themelayername,
                    "COMBOBOX_ID_THEME": "theme_identifier",
                    "RELEVANT_DISTANCE": 2,
                    "ENUM_REFERENCE": 0,
                    "INPUT_REFERENCE": reference_layer,
                    "COMBOBOX_ID_REFERENCE": "CAPAKEY",
                    "WORK_FOLDER": QgsProcessingParameterFolderDestination(
                        name="brdrQ"
                    ).generateTemporaryDestination(),
                    "GENERATE_CORRECTION_LAYER": False,
                    "LOAD_OUTPUT_LAYERS": False,
                    "PREDICTIONS": 0,
                },
            )
            output_ref = output["OUTPUT_RESULT"]
            result = QgsVectorLayer(
                output_ref, output_ref.split("|layername=", 1)[1], "ogr"
            )
            assert result.isValid()
            assert result.crs().authid() == "EPSG:31370"
            return sorted(f.geometry().area() for f in result.getFeatures())

        areas_same_crs = result_areas(layer_reference)
        areas_other_crs = result_areas(layer_reference_3812)
        assert len(areas_same_crs) == len(areas_other_crs) == layer_theme.featureCount()
        for a, b in zip(areas_same_crs, areas_other_crs):
            # reprojection changes coordinates slightly; areas stay equal
            assert abs(a - b) < 1, (a, b)

    def test_autocorrectborders_qt_attribute_types(self):
        # Date, datetime, time, blob and NULL attributes are converted to
        # plain Python before they are passed to brdr (brdr is Qt-agnostic).
        import datetime

        from qgis.PyQt.QtCore import QByteArray, QDate, QDateTime, QTime
        from qgis.core import QgsFeature

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        source = QgsVectorLayer(path, "themelayer_source")
        layer_theme = QgsVectorLayer(
            "MultiPolygon?crs=EPSG:31370&field=theme_identifier:string"
            "&field=d:date&field=dt:datetime&field=t:time&field=b:binary"
            "&field=n:string&field=ni:integer",
            "themelayer_qt_types",
            "memory",
        )
        assert layer_theme.isValid()
        features = []
        for source_feature in source.getFeatures():
            feature = QgsFeature(layer_theme.fields())
            feature.setGeometry(source_feature.geometry())
            feature.setAttributes(
                [
                    str(source_feature["theme_identifier"]),
                    QDate(2024, 2, 29),
                    QDateTime(QDate(2024, 2, 29), QTime(13, 45, 30)),
                    QTime(8, 15, 5),
                    QByteArray(b"blob"),
                    None,
                    None,
                ]
            )
            features.append(feature)
        assert layer_theme.dataProvider().addFeatures(features)
        QgsProject.instance().addMapLayer(layer_theme)

        path = os.path.join(os.path.dirname(__file__), "referencelayer_test.geojson")
        layer_reference = QgsVectorLayer(path, "referencelayer_test")
        QgsProject.instance().addMapLayer(layer_reference)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": layer_theme.name(),
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 2,
                "ENUM_REFERENCE": 0,
                "INPUT_REFERENCE": layer_reference.name(),
                "COMBOBOX_ID_REFERENCE": "CAPAKEY",
                "WORK_FOLDER": QgsProcessingParameterFolderDestination(
                    name="brdrQ"
                ).generateTemporaryDestination(),
                "ADD_ATTRIBUTES": True,
                "GENERATE_CORRECTION_LAYER": False,
                "LOAD_OUTPUT_LAYERS": False,
                "PREDICTIONS": 0,
            },
        )
        output_ref = output["OUTPUT_RESULT"]
        result = QgsVectorLayer(
            output_ref, output_ref.split("|layername=", 1)[1], "ogr"
        )
        assert result.isValid()
        assert result.featureCount() == layer_theme.featureCount()
        for feature in result.getFeatures():
            values = attributes_to_python(feature)
            # GeoPackage stores dates and times in their own field types or as
            # ISO text, depending on the driver; compare the date/time part.
            assert str(values["d"]).startswith("2024-02-29"), values["d"]
            assert "2024-02-29" in str(values["dt"]), values["dt"]
            assert "13:45:30" in str(values["dt"]), values["dt"]
            assert str(values["t"]).startswith("08:15:05"), values["t"]
            # brdr's export writes a bytes column as text, str(b'blob'): by
            # design in brdr 0.20 (to_json_compatible, unknown types), the same
            # in 0.19 [#334]. Reported to brdr; not worked around here.
            assert values["b"] in (b"blob", "blob", "b'blob'"), values["b"]
            # NULL stays empty, never the text "NULL"
            assert values["n"] is None, values["n"]
            assert values["ni"] is None, values["ni"]
            assert isinstance(values["d"], (datetime.date, str))

    def test_autocorrectborders_without_loading_output_layers(self):
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        path = os.path.join(os.path.dirname(__file__), "referencelayer_test.geojson")
        referencelayername = "referencelayer_test"
        layer_reference = QgsVectorLayer(path, referencelayername)
        QgsProject.instance().addMapLayer(layer_reference)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 2,
                "ENUM_REFERENCE": 0,
                "INPUT_REFERENCE": referencelayername,
                "COMBOBOX_ID_REFERENCE": "CAPAKEY",
                "WORK_FOLDER": foldername,
                "ENUM_OD_STRATEGY": 1,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "FULL_REFERENCE_STRATEGY": 2,
                "PREDICTION_STRATEGY": 0,
                "REVIEW_PERCENTAGE": 10,
                "GENERATE_CORRECTION_LAYER": False,
                "LOAD_OUTPUT_LAYERS": False,
                "ADD_METADATA": True,
                "STABILITY": True,
                "ADD_ATTRIBUTES": True,
                "SHOW_INTERMEDIATE_LAYERS": False,
                "PREDICTIONS": 0,
                "LOG_INFO": False,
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
            output_ref = output[output_name]
            assert isinstance(output_ref, str)
            layer_name = output_ref.split("|layername=", 1)[1]
            layer = QgsVectorLayer(output_ref, layer_name, "ogr")
            assert layer.isValid()
            assert isinstance(layer,QgsVectorLayer)
            assert layer.featureCount()==featurecount
            assert QgsProject.instance().mapLayersByName(layer_name) == []

    def test_autocorrectborders_not_changed_layer(self):
        """GENERATE_NOT_CHANGED_LAYER: NOT_CHANGED holds the features with state not_changed [#228]."""
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        path = os.path.join(os.path.dirname(__file__), "referencelayer_test.geojson")
        referencelayername = "referencelayer_test"
        layer_reference = QgsVectorLayer(path, referencelayername)
        QgsProject.instance().addMapLayer(layer_reference)

        parameters = {
            "INPUT_THEMATIC": themelayername,
            "COMBOBOX_ID_THEME": "theme_identifier",
            "RELEVANT_DISTANCE": 2,
            "ENUM_REFERENCE": 0,
            "INPUT_REFERENCE": referencelayername,
            "COMBOBOX_ID_REFERENCE": "CAPAKEY",
            "WORK_FOLDER": foldername,
            "ENUM_OD_STRATEGY": 1,
            "ENUM_SNAP_STRATEGY": 1,
            "ENUM_PROCESSOR": 0,
            "THRESHOLD_OVERLAP_PERCENTAGE": 50,
            "FULL_REFERENCE_STRATEGY": 2,
            "PREDICTION_STRATEGY": 0,
            "REVIEW_PERCENTAGE": 10,
            "GENERATE_CORRECTION_LAYER": False,
            "PREDICTIONS": 0,
            "LOG_INFO": False,
        }
        # off (default): outputs unchanged
        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders", dict(parameters)
        )
        assert "OUTPUT_NOT_CHANGED" not in output
        assert not QgsProject.instance().mapLayersByName("NOT_CHANGED")

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            dict(parameters, GENERATE_NOT_CHANGED_LAYER=True),
        )
        assert len(output) == 6
        result = output["OUTPUT_RESULT"]
        not_changed = output["OUTPUT_NOT_CHANGED"]
        assert isinstance(not_changed, QgsVectorLayer)
        expected = {
            f["theme_identifier"]
            for f in result.getFeatures()
            if f["brdrq_state"] == "not_changed"
        }
        original = {f["theme_identifier"]: f for f in layer_theme.getFeatures()}
        assert {f["theme_identifier"] for f in not_changed.getFeatures()} == expected
        for feat in not_changed.getFeatures():
            orig = original[feat["theme_identifier"]]
            assert feat.geometry().equals(orig.geometry())
            for name in layer_theme.fields().names():
                assert feat[name] == orig[name]
        assert not_changed.name().startswith("NOT_CHANGED")

    def test_autocorrectborders_fiscal(self):
        # See https://gis.stackexchange.com/a/276979/4972 for a list of algorithms
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        fiscal_index = find_reference_option_index(
            ENUM_REFERENCE_OPTIONS,
            "Administratieve fiscale percelen: 2023",
        )

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 2,
                "ENUM_REFERENCE": fiscal_index,
                "INPUT_REFERENCE": None,
                "COMBOBOX_ID_REFERENCE": None,
                "WORK_FOLDER": foldername,
                "ENUM_OD_STRATEGY": 1,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "FULL_REFERENCE_STRATEGY": 2,
                "PREDICTION_STRATEGY": 0,
                "REVIEW_PERCENTAGE": 10,
                "ADD_METADATA": True,
                "STABILITY": True,
                "ADD_ATTRIBUTES": True,
                "SHOW_INTERMEDIATE_LAYERS": True,
                "PREDICTIONS": 0,
                "LOG_INFO": False,
            },
        )
        featurecount = layer_theme.featureCount()
        assert len(output)==5
        for o in output.values():
            assert isinstance(o,QgsVectorLayer)
            assert o.featureCount()==featurecount
    def test_autocorrectborders_osm(self):
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        osm_index = find_reference_option_index(
            ENUM_REFERENCE_OPTIONS,
            "OSM - osm_buildings",
        )

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 2,
                "ENUM_REFERENCE": osm_index,
                "INPUT_REFERENCE": None,
                "COMBOBOX_ID_REFERENCE": None,
                "WORK_FOLDER": foldername,
                "ENUM_OD_STRATEGY": 1,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "FULL_REFERENCE_STRATEGY": 2,
                "PREDICTION_STRATEGY": 0,
                "REVIEW_PERCENTAGE": 10,
                "ADD_METADATA": True,
                "STABILITY": True,
                "ADD_ATTRIBUTES": True,
                "SHOW_INTERMEDIATE_LAYERS": True,
                "PREDICTIONS": 0,
                "LOG_INFO": False,
            },
        )
        featurecount = layer_theme.featureCount()
        assert len(output)==5
        for o in output.values():
            assert isinstance(o,QgsVectorLayer)
            assert o.featureCount()==featurecount

    def test_autocorrectborders_selection(self):
        # See https://gis.stackexchange.com/a/276979/4972 for a list of algorithms
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        if (
            layer_theme and
            layer_theme.type() == QgsMapLayer.LayerType.VectorLayer and
            layer_theme.featureCount() > 0
        ):
            first_feature = next(
                layer_theme.getFeatures()
            )  # Haalt de eerste feature op
            layer_theme.select(first_feature.id())
        source = QgsProcessingFeatureSourceDefinition(
            layer_theme.id(), selectedFeaturesOnly=True, featureLimit=-1
        )

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": source,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 2,
                "ENUM_REFERENCE": 1,
                "INPUT_REFERENCE": None,
                "COMBOBOX_ID_REFERENCE": None,
                "WORK_FOLDER": foldername,
                "ENUM_OD_STRATEGY": 1,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "FULL_REFERENCE_STRATEGY": 2,
                "PREDICTION_STRATEGY": 0,
                "REVIEW_PERCENTAGE": 10,
                "ADD_METADATA": True,
                "STABILITY": True,
                "ADD_ATTRIBUTES": True,
                "SHOW_INTERMEDIATE_LAYERS": True,
                "PREDICTIONS": 0,
                "LOG_INFO": False,
            },
        )
        featurecount = layer_theme.featureCount()
        assert len(output)==5
        for o in output.values():
            assert isinstance(o,QgsVectorLayer)
            count = o.featureCount()
            # if count == -2:
            #     count = sum(1 for _ in o.getFeatures())
            assert count==1

    def test_autocorrectborders_local_referencelayer(self):
        # See https://gis.stackexchange.com/a/276979/4972 for a list of algorithms
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        path = os.path.join(os.path.dirname(__file__), "referencelayer_test.geojson")
        referencelayername = "referencelayer_test"
        layer_reference = QgsVectorLayer(path, referencelayername)
        QgsProject.instance().addMapLayer(layer_reference)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 2,
                "ENUM_REFERENCE": 0,
                "INPUT_REFERENCE": referencelayername,
                "COMBOBOX_ID_REFERENCE": "CAPAKEY",
                "WORK_FOLDER": foldername,
                "ENUM_OD_STRATEGY": 1,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "FULL_REFERENCE_STRATEGY": 2,
                "PREDICTION_STRATEGY": 0,
                "REVIEW_PERCENTAGE": 10,
                "ADD_METADATA": False,
                "STABILITY": True,
                "ADD_ATTRIBUTES": True,
                "SHOW_INTERMEDIATE_LAYERS": True,
                "PREDICTIONS": 0,
                "LOG_INFO": False,
            },
        )
        featurecount = layer_theme.featureCount()
        assert len(output)==5
        for o in output.values():
            assert isinstance(o,QgsVectorLayer)
            assert o.featureCount()==featurecount

    def test_autocorrectborders_predictions(self):
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()
        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 5,
                "ENUM_REFERENCE": 1,
                "INPUT_REFERENCE": None,
                "COMBOBOX_ID_REFERENCE": None,
                "WORK_FOLDER": foldername,
                "ENUM_OD_STRATEGY": 1,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "FULL_REFERENCE_STRATEGY": 2,
                "PREDICTION_STRATEGY": 2,
                "REVIEW_PERCENTAGE": 10,
                "ADD_METADATA": True,
                "STABILITY": True,
                "ADD_ATTRIBUTES": True,
                "SHOW_INTERMEDIATE_LAYERS": True,
                "PREDICTIONS": 1,
                "LOG_INFO": False,
            },
        )
        featurecount = layer_theme.featureCount()
        assert len(output)==5
        for o in output.values():
            assert isinstance(o,QgsVectorLayer)
            assert o.featureCount()==featurecount

    def test_autocorrectborders_no_metadata(self):
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()
        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "ENUM_REFERENCE": 1,
                "INPUT_REFERENCE": None,
                "COMBOBOX_ID_REFERENCE": None,
                "RELEVANT_DISTANCE": 3,
                "PREDICTIONS": 0,
                "PREDICTION_STRATEGY": 1,
                "FULL_REFERENCE_STRATEGY": 2,
                "ENUM_PROCESSOR": 0,
                "ENUM_OD_STRATEGY": 3,
                "ENUM_SNAP_STRATEGY": 1,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "WORK_FOLDER": "",
                "REVIEW_PERCENTAGE": 10,
                "ADD_METADATA": False,
                "ADD_ATTRIBUTES": False,
                "SHOW_INTERMEDIATE_LAYERS": False,
                "LOG_INFO": False,
            },
        )
        featurecount = layer_theme.featureCount()
        assert len(output)==5
        for o in output.values():
            assert isinstance(o,QgsVectorLayer)
            assert 0 < o.featureCount() <=featurecount

    def test_autocorrectborders_no_correctionlayer_created(self):
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()
        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 5,
                "ENUM_REFERENCE": 1,
                "INPUT_REFERENCE": None,
                "COMBOBOX_ID_REFERENCE": None,
                "WORK_FOLDER": foldername,
                "ENUM_OD_STRATEGY": 1,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 0,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "FULL_REFERENCE_STRATEGY": 2,
                "PREDICTION_STRATEGY": 0, #ALL
                "REVIEW_PERCENTAGE": 10,
                "ADD_METADATA": False,
                "STABILITY": True,
                "ADD_ATTRIBUTES": True,
                "SHOW_INTERMEDIATE_LAYERS": True,
                "PREDICTIONS": 1,
                "LOG_INFO": False,
            },
        )
        featurecount = layer_theme.featureCount()

        output_layers =list(output.values())
        assert len(output_layers)==5
        assert output_layers[0] is None #correction_layer is None
        for o in output_layers[1:]:
            assert isinstance(o,QgsVectorLayer)
            count = o.featureCount()
            if count == -1:
                count = sum(1 for _ in o.getFeatures())
            assert 0<count<=featurecount

    def test_autocorrectborders_wrong_input(self):
        with self.assertRaises(QgsProcessingException):
            foldername = QgsProcessingParameterFolderDestination(
                name="brdrQ"
            ).generateTemporaryDestination()
            path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
            themelayername = "themelayer_test"
            layer_theme = QgsVectorLayer(path, themelayername)
            QgsProject.instance().addMapLayer(layer_theme)
            processing.run(
                "brdrqprovider:brdrqautocorrectborders",
                {
                    "INPUT_THEMATIC": themelayername,
                    "COMBOBOX_ID_THEME": "theme_identifier",
                    "RELEVANT_DISTANCE": 2,
                    "ENUM_REFERENCE": 1,
                    "INPUT_REFERENCE": None,
                    "COMBOBOX_ID_REFERENCE": None,
                    "WORK_FOLDER": foldername,
                    "ENUM_OD_STRATEGY": 8,
                    "ENUM_SNAP_STRATEGY": 1,
                    "ENUM_PROCESSOR": 0,
                    "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                    "FULL_REFERENCE_STRATEGY": 2,
                    "PREDICTION_STRATEGY": 0,
                    "REVIEW_PERCENTAGE": 10,
                    "ADD_METADATA": True,
                    "STABILITY": True,
                    "ADD_ATTRIBUTES": True,
                    "SHOW_INTERMEDIATE_LAYERS": True,
                    "PREDICTIONS": 0,
                    "LOG_INFO": False,
                },
            )

    def test_autocorrectborders_boom(self):
        # See https://gis.stackexchange.com/a/276979/4972 for a list of algorithms
        foldername = QgsProcessingParameterFolderDestination(name="brdrQ").generateTemporaryDestination()

        path = os.path.join(os.path.dirname(__file__), "dossier_boom.geojson")
        themelayername = "themelayer_test"
        layer_theme = QgsVectorLayer(path, themelayername)
        QgsProject.instance().addMapLayer(layer_theme)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": themelayername,
                "COMBOBOX_ID_THEME": "dossiernummer",
                "RELEVANT_DISTANCE": 10,
                "ENUM_REFERENCE": 1,
                "INPUT_REFERENCE": None,
                "COMBOBOX_ID_REFERENCE": None,
                "WORK_FOLDER": foldername,
                "ENUM_OD_STRATEGY": 2,
                "ENUM_SNAP_STRATEGY": 1,
                "ENUM_PROCESSOR": 2,
                "THRESHOLD_OVERLAP_PERCENTAGE": 50,
                "FULL_REFERENCE_STRATEGY": 2,
                "PREDICTION_STRATEGY": 0,
                "REVIEW_PERCENTAGE": 10,
                "ADD_METADATA": True,
                "STABILITY": True,
                "ADD_ATTRIBUTES": True,
                "SHOW_INTERMEDIATE_LAYERS": True,
                "PREDICTIONS": 0,
                "LOG_INFO": True,
            },
        )
        featurecount = layer_theme.featureCount()
        assert len(output)==5
        for o in output.values():
            assert isinstance(o,QgsVectorLayer)
            assert 0 <= o.featureCount() <= featurecount

        # The main result retains the input record. Difference layers can be
        # empty when BRDR returns no added or removed geometry for this case.
        assert output["OUTPUT_RESULT"].featureCount() == featurecount


    def test_autocorrectborders_keeps_field_order(self):
        # The original columns keep the field order of the thematic layer
        # (not alphabetical) and the brdr_* columns come after them [#211].
        # Date and datetime values still come through [#58].
        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        source_layer = QgsVectorLayer(path, "themelayer_source")
        layer_theme = QgsVectorLayer(
            "Polygon?crs=EPSG:31370"
            "&field=zeta:string&field=alpha:integer&field=mid:date"
            "&field=stamp:datetime&field=theme_identifier:string",
            "themelayer_field_order",
            "memory",
        )
        features = []
        for i, source_feature in enumerate(source_layer.getFeatures()):
            feature = QgsFeature(layer_theme.fields())
            feature.setGeometry(source_feature.geometry())
            feature.setAttributes(
                [
                    f"z{i}",
                    i,
                    QDate(2020, 1, 2),
                    QDateTime(QDate(2021, 3, 4), QTime(5, 6, 7)),
                    source_feature["theme_identifier"],
                ]
            )
            features.append(feature)
        assert layer_theme.dataProvider().addFeatures(features)
        QgsProject.instance().addMapLayer(layer_theme)

        path = os.path.join(os.path.dirname(__file__), "referencelayer_test.geojson")
        layer_reference = QgsVectorLayer(path, "referencelayer_test")
        QgsProject.instance().addMapLayer(layer_reference)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": layer_theme,
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 2,
                "ENUM_REFERENCE": 0,
                "INPUT_REFERENCE": layer_reference,
                "COMBOBOX_ID_REFERENCE": "CAPAKEY",
                "WORK_FOLDER": QgsProcessingParameterFolderDestination(
                    name="brdrQ"
                ).generateTemporaryDestination(),
                "GENERATE_CORRECTION_LAYER": False,
                "LOAD_OUTPUT_LAYERS": False,
                "ADD_METADATA": True,
                "ADD_ATTRIBUTES": True,
                "PREDICTIONS": 0,
            },
        )
        original = ["zeta", "alpha", "mid", "stamp", "theme_identifier"]
        for output_name in ["OUTPUT_RESULT", "OUTPUT_RESULT_DIFF"]:
            output_ref = output[output_name]
            result = QgsVectorLayer(
                output_ref, output_ref.split("|layername=", 1)[1], "ogr"
            )
            assert result.isValid()
            names = [n for n in result.fields().names() if n != "fid"]
            assert names[: len(original)] == original, names
            if output_name == "OUTPUT_RESULT":
                # brdrq_state and brdrq_original_wkt come last, also without
                # CORRECTION layer [#212]
                assert names[-2:] == ["brdrq_state", "brdrq_original_wkt"], names
                names = names[:-2]
            assert all(n.startswith("brdr_") for n in names[len(original):]), names
            assert result.featureCount() == layer_theme.featureCount()
            for f in result.getFeatures():
                mid = f["mid"]
                stamp = f["stamp"]
                mid = mid.toPyDate() if isinstance(mid, QDate) else mid
                stamp = (
                    stamp.toPyDateTime() if isinstance(stamp, QDateTime) else stamp
                )
                assert str(mid).startswith("2020-01-02"), mid
                assert str(stamp).startswith("2021-03-04"), stamp

    def test_autocorrectborders_metadata_roundtrip(self):
        """brdr_metadata of the RESULT, DIFF and CORRECTION layers is real,
        valid JSON, the CORRECTION layer keeps the metadata of the RESULT
        (also when the thematic layer has a JSON brdr_metadata column), and
        no field holds the repr of a bytes value [#334]."""
        from brdr.constants import METADATA_FIELD_NAME

        path = os.path.join(os.path.dirname(__file__), "themelayer_test.geojson")
        source = QgsVectorLayer(path, "themelayer_source")
        layer_theme = QgsVectorLayer(
            "MultiPolygon?crs=EPSG:31370&field=theme_identifier:string"
            "&field=d:date&field=dt:datetime&field=t:time&field=n:string",
            "themelayer_meta_types",
            "memory",
        )
        features = []
        for source_feature in source.getFeatures():
            feature = QgsFeature(layer_theme.fields())
            feature.setGeometry(source_feature.geometry())
            feature.setAttributes(
                [
                    str(source_feature["theme_identifier"]),
                    QDate(2024, 2, 29),
                    QDateTime(QDate(2024, 2, 29), QTime(13, 45, 30)),
                    QTime(8, 15, 5),
                    None,
                ]
            )
            features.append(feature)
        assert layer_theme.dataProvider().addFeatures(features)
        QgsProject.instance().addMapLayer(layer_theme)
        layer_reference = QgsVectorLayer(
            os.path.join(os.path.dirname(__file__), "referencelayer_test.geojson"),
            "referencelayer_test",
        )
        QgsProject.instance().addMapLayer(layer_reference)

        output = run_processing_or_skip(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": layer_theme.name(),
                "COMBOBOX_ID_THEME": "theme_identifier",
                "RELEVANT_DISTANCE": 2,
                "ENUM_REFERENCE": 0,
                "INPUT_REFERENCE": layer_reference.name(),
                "COMBOBOX_ID_REFERENCE": "CAPAKEY",
                "WORK_FOLDER": QgsProcessingParameterFolderDestination(
                    name="brdrQ"
                ).generateTemporaryDestination(),
                "ADD_METADATA": True,
                "ADD_ATTRIBUTES": True,
                "PREDICTIONS": 0,
            },
        )

        def parsed_metadata(layer):
            rows = {}
            for feature in layer.getFeatures():
                value = qt_value_to_python(feature[METADATA_FIELD_NAME])
                assert isinstance(value, str) and value.strip(), layer.name()
                parsed = json.loads(value)
                assert isinstance(parsed, dict), value[:80]
                rows[feature["theme_identifier"]] = parsed
            return rows

        result = output["OUTPUT_RESULT"]
        by_id = parsed_metadata(result)
        assert len(by_id) == layer_theme.featureCount()
        for metadata in by_id.values():
            assert metadata["actuation"]["reference_geometries"]
            assert metadata["observations"]
            stamp = datetime.datetime.fromisoformat(
                metadata["actuation"]["result_time"]
            )
            assert stamp.tzinfo is not None
        diff = parsed_metadata(output["OUTPUT_RESULT_DIFF"])
        assert set(diff) == set(by_id)
        correction = output["OUTPUT_CORRECTION"]
        assert parsed_metadata(correction) == by_id

        bad = re.compile(r"^(b['\"]|bytearray\(|QByteArray|<PyQt)")
        for layer in output.values():
            if not isinstance(layer, QgsVectorLayer):
                continue
            for feature in layer.getFeatures():
                for field in layer.fields():
                    value = feature[field.name()]
                    if isinstance(value, str):
                        assert not bad.match(value), (
                            f"{layer.name()}.{field.name()}: {value[:60]}"
                        )
