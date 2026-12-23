import os
import sys
import unittest
from unittest import mock

from processing.core.Processing import Processing
from qgis.gui import QgsMapCanvas

from .utilities import get_qgis_app
from ..brdrq_utils import get_workfolder

CANVAS: QgsMapCanvas
QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()


class TestUtils(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        print("setup TestClass")

    @classmethod
    def tearDownClass(cls) -> None:
        print("start tearDown TestClass")
        print("end tearDown TestClass")

    def test_workfolder(self):
        folderpath = os.path.dirname(__file__)
        foldername = "testfoldername"
        # workfolder = get_workfolder(folderpath, foldername, temporary =False)
        workfolder = get_workfolder(folderpath, foldername, temporary=True)

        # #folder_to_remove
        # folder_to_remove = os.path.join(folderpath, foldername)
        # print (folder_to_remove)
        # shutil.rmtree(folder_to_remove)
        assert True

    def test_run_in_batches_matches_single_evaluate(self):
        """Batched evaluate gives the same evaluation per feature as one call.

        brdr's evaluate(thematic_ids=...) also returns all other features as
        NOT_EVALUATED; run_in_batches must not let a later batch overwrite the
        results of an earlier one.
        """
        from brdr.aligner import Aligner
        from brdr.loader import DictLoader
        from shapely.geometry import box

        from ..brdrq_algorithm_common import run_in_batches

        thematic = {
            str(i): box(i * 10 + 0.3, 0.3, i * 10 + 8.7, 8.7) for i in range(4)
        }
        reference = {
            f"ref{i}": box(i * 10, 0, i * 10 + 9, 9) for i in range(4)
        }
        aligner = Aligner(crs="EPSG:31370")
        aligner.load_thematic_data(DictLoader(thematic))
        aligner.load_reference_data(DictLoader(reference))
        distances = [0, 0.5, 1]

        def evaluation_per_id(result):
            out = {}
            for tid, per_rd in result.results.items():
                props = [pr["properties"] for pr in per_rd.values()]
                out[tid] = sorted(
                    str(getattr(p.get("brdr_evaluation"), "value", p.get("brdr_evaluation")))
                    for p in props
                )
            return out

        single = aligner.evaluate(relevant_distances=distances)
        for in_batches in (True, False):
            common = sys.modules[run_in_batches.__module__]
            with self.subTest(PROCESS_IN_BATCHES=in_batches), mock.patch.object(
                common, "PROCESS_IN_BATCHES", in_batches
            ):
                batched = run_in_batches(
                    lambda ids: aligner.evaluate(
                        relevant_distances=distances, thematic_ids=ids
                    ),
                    list(thematic),
                    None,
                    1,
                )
                self.assertEqual(set(batched.results), set(thematic))
                self.assertEqual(
                    evaluation_per_id(batched), evaluation_per_id(single)
                )
                for evaluations in evaluation_per_id(batched).values():
                    self.assertNotIn("not_evaluated", evaluations)


class TestMixedGeometryLayers(unittest.TestCase):
    """featurecollection_to_layer with several geometry types [#327]."""

    @staticmethod
    def _result_feature(theme_id, geometry):
        from brdr.constants import (
            EVALUATION_FIELD_NAME,
            ID_THEME_FIELD_NAME,
            SYMMETRICAL_AREA_CHANGE,
            SYMMETRICAL_AREA_PERCENTAGE_CHANGE,
        )

        return {
            "type": "Feature",
            "properties": {
                ID_THEME_FIELD_NAME: theme_id,
                SYMMETRICAL_AREA_CHANGE: 0.0,
                SYMMETRICAL_AREA_PERCENTAGE_CHANGE: 0.0,
                EVALUATION_FIELD_NAME: "to_check_no_prediction",
            },
            "geometry": geometry,
        }

    def _mixed_result(self):
        square = [[[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]]
        return {
            "type": "FeatureCollection",
            "crs": {
                "type": "name",
                "properties": {"name": "urn:ogc:def:crs:EPSG::31370"},
            },
            "features": [
                self._result_feature(
                    "1", {"type": "Polygon", "coordinates": square}
                ),
                self._result_feature(
                    "2",
                    {"type": "LineString", "coordinates": [[20, 0], [30, 0]]},
                ),
                self._result_feature(
                    "3", {"type": "Point", "coordinates": [40, 0]}
                ),
            ],
        }

    def test_featurecollection_to_layer_returns_main_layer_for_mixed_types(self):
        import tempfile

        from qgis.core import Qgis

        from ..brdrq_utils import featurecollection_to_layer

        # Not removed afterwards: OGR keeps the GeoPackages open until QGIS
        # exits, and deleting them earlier crashed QGIS 4 at exit (CI).
        tempfolder = tempfile.mkdtemp(prefix="brdrq_test_327_")
        layer = featurecollection_to_layer(
            "mixed_result",
            self._mixed_result(),
            None,
            True,
            None,
            tempfolder,
            add_to_project=False,
        )
        self.assertIsNotNone(layer)
        self.assertTrue(layer.isValid())
        self.assertEqual(layer.name(), "mixed_result_MultiPolygon")
        self.assertEqual(layer.geometryType(), Qgis.GeometryType.Polygon)
        self.assertEqual(layer.featureCount(), 1)
        # The other geometry types are written to their own layers.
        written = sorted(os.listdir(tempfolder))
        for suffix in ("MultiLineString", "MultiPoint", "MultiPolygon"):
            self.assertIn(f"mixed_result_{suffix}.gpkg", written)
        del layer

    def test_featurecollection_to_layer_single_type_keeps_name(self):
        import tempfile

        from ..brdrq_utils import featurecollection_to_layer

        fc = self._mixed_result()
        fc["features"] = fc["features"][:1]
        # Not removed afterwards: OGR keeps the GeoPackages open until QGIS
        # exits, and deleting them earlier crashed QGIS 4 at exit (CI).
        tempfolder = tempfile.mkdtemp(prefix="brdrq_test_327_")
        layer = featurecollection_to_layer(
            "single_result", fc, None, True, None, tempfolder,
            add_to_project=False,
        )
        self.assertIsNotNone(layer)
        self.assertEqual(layer.name(), "single_result")
        self.assertEqual(layer.featureCount(), 1)
        del layer

    def test_warn_if_result_split(self):
        from ..brdrq_utils import warn_if_result_split

        feedback = mock.Mock()
        layer = mock.Mock()
        layer.name.return_value = "brdrQ_RESULT"
        warn_if_result_split(layer, "brdrQ_RESULT", feedback)
        feedback.pushWarning.assert_not_called()

        layer.name.return_value = "brdrQ_RESULT_MultiPolygon"
        warn_if_result_split(layer, "brdrQ_RESULT", feedback)
        feedback.pushWarning.assert_called_once()
        self.assertIn(
            "brdrQ_RESULT_MultiPolygon", feedback.pushWarning.call_args[0][0]
        )


class TestLoadOutputLayers(unittest.TestCase):
    """featurecollection_to_layer only touches the project when it loads the
    layer into it (LOAD_OUTPUT_LAYERS) [#331]."""

    @staticmethod
    def _featurecollection():
        square = [[[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]]
        return {
            "type": "FeatureCollection",
            "crs": {
                "type": "name",
                "properties": {"name": "urn:ogc:def:crs:EPSG::31370"},
            },
            "features": [
                {
                    "type": "Feature",
                    "properties": {"id": "1"},
                    "geometry": {"type": "Polygon", "coordinates": square},
                }
            ],
        }

    @staticmethod
    def _add_existing_layer(name):
        from qgis.core import QgsProject, QgsVectorLayer

        existing = QgsVectorLayer("Polygon?crs=EPSG:31370", name, "memory")
        QgsProject.instance().addMapLayer(existing)
        return existing.id()

    def _run(self, name, add_to_project):
        import tempfile

        from qgis.core import QgsProject

        from ..brdrq_utils import featurecollection_to_layer

        project = QgsProject.instance()
        initial = set(project.mapLayers())
        existing_id = self._add_existing_layer(name)
        before = set(project.mapLayers())
        # Not removed afterwards: OGR keeps the GeoPackages open until QGIS
        # exits, and deleting them earlier crashed QGIS 4 at exit (CI).
        tempfolder = tempfile.mkdtemp(prefix="brdrq_test_331_")
        layer = featurecollection_to_layer(
            name, self._featurecollection(), None, True, None, tempfolder,
            add_to_project=add_to_project,
        )
        after = set(project.mapLayers())
        self.addCleanup(project.removeMapLayers, list(after - initial))
        self.assertIsNotNone(layer)
        self.assertTrue(layer.isValid())
        return existing_id, before, after, layer

    def test_not_loaded_leaves_project_alone(self):
        existing_id, before, after, layer = self._run(
            "brdrq_test_331_off", add_to_project=False
        )
        self.assertEqual(after, before)
        self.assertIn(existing_id, after)
        self.assertNotIn(layer.id(), after)

    def test_loaded_replaces_layer_with_same_name(self):
        from qgis.core import QgsProject

        name = "brdrq_test_331_on"
        existing_id, before, after, layer = self._run(name, add_to_project=True)
        self.assertNotIn(existing_id, after)
        self.assertIn(layer.id(), after)
        self.assertEqual(
            [lyr.id() for lyr in QgsProject.instance().mapLayersByName(name)],
            [layer.id()],
        )


class TestReadMetadataValue(unittest.TestCase):
    """read_metadata_value: brdr_metadata of a layer for brdr, with a status."""

    DATA = {"a": 1, "b": {"c": None, "d": True}, "e": [1, 2]}

    def _read(self, value):
        from ..brdrq_utils import read_metadata_value

        return read_metadata_value(value)

    def test_valid_forms_are_unchanged(self):
        import json

        text = json.dumps(self.DATA)
        self.assertEqual(self._read(text), (text, "ok"))
        self.assertEqual(self._read(self.DATA), (self.DATA, "ok"))
        # Surrounding blanks are no problem for brdr either.
        self.assertEqual(self._read("  " + text + "\n"), ("  " + text + "\n", "ok"))

    def test_encoded_more_than_once(self):
        import json

        text = json.dumps(self.DATA)
        for form in (json.dumps(text), json.dumps(json.dumps(text))):
            self.assertEqual(self._read(form), (self.DATA, "repaired"))

    def test_python_text(self):
        self.assertEqual(self._read(repr(self.DATA)), (self.DATA, "repaired"))
        self.assertEqual(self._read(str(self.DATA)), (self.DATA, "repaired"))

    def test_empty(self):
        from qgis.core import NULL

        self.assertEqual(self._read(None), (None, "empty"))
        self.assertEqual(self._read(NULL), (None, "empty"))
        self.assertEqual(self._read(""), ("", "empty"))
        self.assertEqual(self._read("  "), ("  ", "empty"))
        self.assertEqual(self._read("{}"), ("{}", "empty"))
        self.assertEqual(self._read({}), ({}, "empty"))
        self.assertEqual(self._read('"{}"'), ('"{}"', "empty"))

    def test_invalid_is_returned_unchanged(self):
        import json

        text = json.dumps(self.DATA)
        for value in (
            "not json",
            text[:-3],  # cut off, e.g. by a Shapefile text field
            "[1, 2]",
            "123",
            '"just text"',
            "{'a': datetime.date(2024, 1, 1)}",
            "__import__('os').getcwd()",
            b"\x00\x01",
            12,
        ):
            with self.subTest(value=value):
                self.assertEqual(self._read(value), (value, "invalid"))


class TestQtValueToPython(unittest.TestCase):
    """qt_value_to_python converts Qt attribute values to plain Python."""

    def test_none(self):
        from ..brdrq_utils import qt_value_to_python

        self.assertIsNone(qt_value_to_python(None))

    def test_qgis_null(self):
        # qgis.core.NULL is a NULL QVariant on QGIS 3; on QGIS 4 it may be None.
        from qgis.core import NULL

        from ..brdrq_utils import qt_value_to_python

        self.assertIsNone(qt_value_to_python(NULL))

    def test_qvariant_with_value(self):
        from qgis.PyQt.QtCore import QVariant

        from ..brdrq_utils import qt_value_to_python

        self.assertEqual(qt_value_to_python(QVariant("abc")), "abc")

    def test_qdate(self):
        import datetime

        from qgis.PyQt.QtCore import QDate

        from ..brdrq_utils import qt_value_to_python

        value = qt_value_to_python(QDate(2024, 2, 29))
        self.assertIs(type(value), datetime.date)
        self.assertEqual(value, datetime.date(2024, 2, 29))
        self.assertIsNone(qt_value_to_python(QDate()))

    def test_qdatetime(self):
        import datetime

        from qgis.PyQt.QtCore import QDate, QDateTime, QTime

        from ..brdrq_utils import qt_value_to_python

        value = qt_value_to_python(
            QDateTime(QDate(2024, 2, 29), QTime(13, 45, 30))
        )
        self.assertIsInstance(value, datetime.datetime)
        self.assertEqual(
            value.replace(tzinfo=None), datetime.datetime(2024, 2, 29, 13, 45, 30)
        )
        self.assertIsNone(qt_value_to_python(QDateTime()))

    def test_qtime(self):
        import datetime

        from qgis.PyQt.QtCore import QTime

        from ..brdrq_utils import qt_value_to_python

        value = qt_value_to_python(QTime(8, 15, 5))
        self.assertIsInstance(value, datetime.time)
        self.assertEqual(value, datetime.time(8, 15, 5))
        self.assertIsNone(qt_value_to_python(QTime()))

    def test_qbytearray(self):
        from qgis.PyQt.QtCore import QByteArray

        from ..brdrq_utils import qt_value_to_python

        value = qt_value_to_python(QByteArray(b"\x00\x01abc"))
        self.assertIs(type(value), bytes)
        self.assertEqual(value, b"\x00\x01abc")
        self.assertIsNone(qt_value_to_python(QByteArray()))

    def test_list_and_map_recursive(self):
        import datetime

        from qgis.core import NULL
        from qgis.PyQt.QtCore import QDate, QTime

        from ..brdrq_utils import qt_value_to_python

        value = qt_value_to_python(
            {"a": [QDate(2020, 1, 2), NULL], "b": {"c": QTime(1, 2, 3)}}
        )
        self.assertEqual(
            value,
            {
                "a": [datetime.date(2020, 1, 2), None],
                "b": {"c": datetime.time(1, 2, 3)},
            },
        )
        self.assertEqual(qt_value_to_python((1, QDate(2020, 1, 2))), [1, datetime.date(2020, 1, 2)])

    def test_other_values_unchanged(self):
        from ..brdrq_utils import qt_value_to_python

        for value in ("text", "", 0, 3, 2.5, True, False):
            with self.subTest(value=value):
                self.assertEqual(qt_value_to_python(value), value)
                self.assertIs(type(qt_value_to_python(value)), type(value))

    def test_attributes_to_python_from_layer(self):
        """Values read from a real layer (NULL is a QVariant on QGIS 3, may be None on QGIS 4)."""
        import datetime

        from qgis.PyQt.QtCore import QByteArray, QDate, QDateTime, QTime
        from qgis.core import QgsFeature, QgsVectorLayer

        from ..brdrq_utils import attributes_to_python

        layer = QgsVectorLayer(
            "None?field=s:string&field=d:date&field=dt:datetime"
            "&field=t:time&field=b:binary&field=n:string&field=i:integer",
            "attrs",
            "memory",
        )
        self.assertTrue(layer.isValid())
        feature = QgsFeature(layer.fields())
        feature.setAttributes(
            [
                "x",
                QDate(2021, 5, 6),
                QDateTime(QDate(2021, 5, 6), QTime(7, 8, 9)),
                QTime(7, 8, 9),
                QByteArray(b"blob"),
                None,
                None,
            ]
        )
        layer.dataProvider().addFeatures([feature])
        stored = next(layer.getFeatures())
        attributes = attributes_to_python(stored)
        self.assertEqual(attributes["s"], "x")
        self.assertEqual(attributes["d"], datetime.date(2021, 5, 6))
        self.assertEqual(
            attributes["dt"].replace(tzinfo=None),
            datetime.datetime(2021, 5, 6, 7, 8, 9),
        )
        self.assertEqual(attributes["t"], datetime.time(7, 8, 9))
        self.assertEqual(attributes["b"], b"blob")
        self.assertIsNone(attributes["n"])
        self.assertIsNone(attributes["i"])


class TestMetadataToFieldValue(unittest.TestCase):
    """brdr_metadata written by the FeatureAligner (Save/Reset) [#329]."""

    @staticmethod
    def _aligned_metadata():
        """brdr metadata of a real (offline) alignment, as the FeatureAligner
        gets it with 'Add brdr_metadata?' on."""
        from brdr.aligner import Aligner
        from brdr.configs import AlignerConfig
        from brdr.loader import DictLoader
        from shapely.geometry import box

        config = AlignerConfig()
        config.log_metadata = True
        config.add_observations = True
        aligner = Aligner(crs="EPSG:31370", config=config)
        aligner.load_thematic_data(DictLoader({"1": box(0.3, 0.3, 8.7, 8.7)}))
        aligner.load_reference_data(DictLoader({"ref": box(0, 0, 9, 9)}))
        result = aligner.process(relevant_distances=[1])
        metadata = result.results["1"][1]["metadata"]
        return aligner, metadata

    def _write_and_read(self, value):
        """Write value in a brdr_metadata field of a layer and read it back
        the way AutoUpdateBorders does."""
        from brdr.constants import METADATA_FIELD_NAME
        from qgis.core import QgsFeature, QgsVectorLayer

        from ..brdrq_utils import qt_value_to_python

        layer = QgsVectorLayer(
            f"Polygon?crs=EPSG:31370&field={METADATA_FIELD_NAME}:string(0)",
            "metadata",
            "memory",
        )
        self.assertTrue(layer.isValid())
        layer.dataProvider().addFeatures([QgsFeature(layer.fields())])
        feat = next(layer.getFeatures())
        ix = layer.fields().indexOf(METADATA_FIELD_NAME)
        # Through the provider: an edit session is not available in every
        # QGIS 4 CI image ("layer not editable").
        self.assertTrue(
            layer.dataProvider().changeAttributeValues({feat.id(): {ix: value}})
        )
        stored = next(layer.getFeatures())
        return qt_value_to_python(stored.attribute(METADATA_FIELD_NAME))

    def test_empty_metadata_gives_null(self):
        from qgis.core import NULL

        from ..brdrq_utils import metadata_to_field_value

        for value in (None, {}, "", "  ", NULL):
            with self.subTest(value=value):
                field_value = metadata_to_field_value(value)
                self.assertEqual(field_value, NULL)
                self.assertNotEqual(field_value, "{}")
                self.assertIsNone(self._write_and_read(field_value))

    def test_json_string_kept(self):
        from ..brdrq_utils import metadata_to_field_value

        self.assertEqual(metadata_to_field_value('{"a": 1}'), '{"a": 1}')

    def test_dates_and_decimals(self):
        import datetime
        import json
        from decimal import Decimal

        from ..brdrq_utils import metadata_to_field_value

        value = metadata_to_field_value(
            {"d": datetime.date(2024, 1, 2), "x": Decimal("1.5"), "t": "é"}
        )
        self.assertEqual(json.loads(value), {"d": "2024-01-02", "x": 1.5, "t": "é"})

    def test_round_trip_save_to_autoupdate(self):
        """Saved metadata is read back by brdr (as in AutoUpdateBorders)."""
        import json

        from brdr.constants import METADATA_FIELD_NAME

        from ..brdrq_utils import metadata_to_field_value

        aligner, metadata = self._aligned_metadata()
        self.assertIsInstance(metadata, dict)
        self.assertIn("observations", metadata)

        read_back = self._write_and_read(metadata_to_field_value(metadata))
        self.assertIsInstance(read_back, str)
        self.assertEqual(json.loads(read_back), json.loads(json.dumps(metadata)))

        def base_observation(field_value):
            aligner.descriptor._base_observation_cache.clear()
            return aligner.descriptor.get_base_observation(
                feature_properties={METADATA_FIELD_NAME: field_value},
                metadata_field=METADATA_FIELD_NAME,
            )

        expected = base_observation(metadata)
        self.assertIsNotNone(expected)
        self.assertEqual(base_observation(read_back), expected)
        # The old Python repr (#329) could not be read by brdr.
        self.assertIsNone(base_observation(str(metadata)))


class TestUpdateSummary(unittest.TestCase):
    """Summary of a GRB update (AutoUpdateBorders) [#330]."""

    @staticmethod
    def _fc(*features):
        from brdr.constants import EVALUATION_FIELD_NAME, ID_THEME_FIELD_NAME

        return {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": None,
                    "properties": {
                        ID_THEME_FIELD_NAME: key,
                        EVALUATION_FIELD_NAME: evaluation,
                    },
                }
                for key, evaluation in features
            ],
        }

    def test_counts(self):
        from ..brdrq_algorithm_common import summarize_update_result

        summary = summarize_update_result(
            self._fc(
                ("a", "not_evaluated"),
                ("b", "no_change"),
                ("c", "equality_by_id"),
                ("d", "prediction_unique"),
                ("e", "to_check_no_prediction"),
                # Two predictions of one feature count once, as to check.
                ("f", "prediction_unique"),
                ("f", "to_check_prediction_multi"),
            )
        )
        self.assertEqual(
            summary,
            {
                "not_affected": 1,
                "no_change": 1,
                "updated": 2,
                "to_check": 2,
                "total": 6,
                "affected": 5,
            },
        )

    def test_empty_and_missing(self):
        from ..brdrq_algorithm_common import summarize_update_result

        for value in (None, {}, {"features": []}):
            with self.subTest(value=value):
                summary = summarize_update_result(value)
                self.assertEqual(summary["total"], 0)
                self.assertEqual(summary["affected"], 0)

    def test_messages(self):
        from ..brdrq_algorithm_common import (
            summarize_update_result,
            update_summary_messages,
        )

        nothing = update_summary_messages(
            summarize_update_result(
                self._fc(("a", "not_evaluated"), ("b", "no_change"))
            )
        )
        self.assertIn("1 affected by GRB changes, 1 not affected", nothing[0])
        self.assertTrue(any("nothing to update" in m for m in nothing))

        changed = update_summary_messages(
            summarize_update_result(self._fc(("a", "prediction_unique")))
        )
        self.assertIn("1 updated, 0 to check, 0 unchanged", changed[1])
        self.assertFalse(any("nothing to update" in m for m in changed))

    def _run_update(self, affected_ids):
        """Run brdr's GRB update offline: the actual GRB is replaced by a
        local reference equal to the thematic data, and the GRB change
        check returns ``affected_ids``."""
        from brdr.be.grb import grb
        from brdr.constants import METADATA_FIELD_NAME
        from brdr.loader import DictLoader
        from shapely.geometry import box, mapping

        thematic = {"1": box(0, 0, 10, 10), "2": box(20, 0, 30, 10)}
        fc = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": mapping(geom),
                    "properties": {
                        "theme_id": key,
                        METADATA_FIELD_NAME: {"last_version_date": "2024-01-01"},
                    },
                }
                for key, geom in thematic.items()
            ],
        }
        reference = {f"ref{k}": geom for k, geom in thematic.items()}
        with mock.patch.object(
            grb, "GRBActualLoader", lambda **kwargs: DictLoader(reference)
        ), mock.patch.object(
            grb, "get_affected_ids_by_grb_change", lambda **kwargs: affected_ids
        ):
            return grb.update_featurecollection_to_actual_grb(
                fc,
                id_theme_fieldname="theme_id",
                base_metadata_field=METADATA_FIELD_NAME,
                max_distance_for_actualisation=1,
                crs="EPSG:31370",
                max_workers=-1,
            )

    def test_brdr_returns_results_when_nothing_affected(self):
        """brdr 0.19 never returns None/{}: the old 'No changes found'
        branch was unreachable. The summary must detect it instead."""
        from ..brdrq_algorithm_common import summarize_update_result

        fcs = self._run_update(affected_ids=[])
        self.assertTrue(fcs)
        self.assertIn("result", fcs)
        summary = summarize_update_result(fcs["result"])
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["not_affected"], 2)
        self.assertEqual(summary["affected"], 0)

    def test_brdr_affected_but_unchanged(self):
        from ..brdrq_algorithm_common import summarize_update_result

        fcs = self._run_update(affected_ids=["1"])
        summary = summarize_update_result(fcs["result"])
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["not_affected"], 1)
        self.assertEqual(summary["no_change"], 1)
        self.assertEqual(summary["affected"], 1)
class TestReferenceFeaturesNearGeometry(unittest.TestCase):
    """FeatureAligner: a local reference layer in another CRS is reprojected to
    the thematic CRS, and only features near the thematic feature are loaded
    (#328)."""

    THEMATIC_CRS = "EPSG:31370"

    @staticmethod
    def _box(x, y, size=10):
        from qgis.core import QgsGeometry, QgsRectangle

        return QgsGeometry.fromRect(QgsRectangle(x, y, x + size, y + size))

    def _reference_layer(self, crs, boxes):
        """Memory layer in `crs` with the given 31370 boxes {id: geometry}."""
        from qgis.core import (
            QgsCoordinateReferenceSystem,
            QgsCoordinateTransform,
            QgsFeature,
            QgsField,
            QgsGeometry,
            QgsProject,
            QgsVectorLayer,
        )
        from ..qt_compat import qgs_field_type_string

        uri = f"Polygon?crs={crs}" if crs else "Polygon"
        layer = QgsVectorLayer(uri, "reference", "memory")
        layer.dataProvider().addAttributes([QgsField("ref_id", qgs_field_type_string())])
        layer.updateFields()
        transform = None
        if crs and crs != self.THEMATIC_CRS:
            transform = QgsCoordinateTransform(
                QgsCoordinateReferenceSystem(self.THEMATIC_CRS),
                QgsCoordinateReferenceSystem(crs),
                QgsProject.instance(),
            )
        features = []
        for ref_id, geom in boxes.items():
            geom = QgsGeometry(geom)
            if transform is not None:
                geom.transform(transform)
            feature = QgsFeature(layer.fields())
            feature.setGeometry(geom)
            feature.setAttribute("ref_id", ref_id)
            features.append(feature)
        layer.dataProvider().addFeatures(features)
        layer.updateExtents()
        return layer

    def _boxes(self):
        # Thematic feature at x0, y0; "near" touches it, "far" is 500 m away.
        x0, y0 = 150000, 200000
        thematic = self._box(x0, y0)
        boxes = {
            "near": self._box(x0 + 10.5, y0),
            "far": self._box(x0 + 500, y0),
        }
        return thematic, boxes

    def _check(self, reference_crs):
        from ..brdrq_utils import reference_features_near_geometry

        thematic, boxes = self._boxes()
        layer = self._reference_layer(reference_crs, boxes)
        self.assertEqual(layer.sourceCrs().authid(), reference_crs)
        result = reference_features_near_geometry(
            layer, "ref_id", thematic, self.THEMATIC_CRS, 2
        )
        # The extent/distance filter works in the thematic CRS.
        self.assertEqual(set(result), {"near"})
        # The geometry is back in the thematic CRS (round trip, < 5 cm).
        expected = boxes["near"]
        minx, miny, maxx, maxy = result["near"].bounds
        bbox = expected.boundingBox()
        for got, want in (
            (minx, bbox.xMinimum()),
            (miny, bbox.yMinimum()),
            (maxx, bbox.xMaximum()),
            (maxy, bbox.yMaximum()),
        ):
            self.assertAlmostEqual(got, want, delta=0.05)
        self.assertAlmostEqual(result["near"].area, 100, delta=0.5)

    def test_same_crs(self):
        self._check(self.THEMATIC_CRS)

    def test_reference_in_projected_crs_is_reprojected(self):
        self._check("EPSG:3812")

    def test_reference_in_geographic_crs_is_reprojected(self):
        self._check("EPSG:4326")

    def test_reference_without_crs_is_refused(self):
        from qgis.core import QgsCoordinateReferenceSystem, QgsProcessingException

        from ..brdrq_utils import reference_features_near_geometry

        thematic, boxes = self._boxes()
        layer = self._reference_layer(None, boxes)
        layer.setCrs(QgsCoordinateReferenceSystem())
        self.assertFalse(layer.sourceCrs().isValid())
        with self.assertRaises(QgsProcessingException):
            reference_features_near_geometry(
                layer, "ref_id", thematic, self.THEMATIC_CRS, 2
            )


class TestClassifyBrdrqStates(unittest.TestCase):
    """The pure state rules shared by RESULT and CORRECTION [#212]."""

    @staticmethod
    def _row(id_, evaluation="to_check_no_prediction", pct=0.0, change=0.5,
             empty=False, stability=None):
        from brdr.enums import Evaluation

        return {
            "id": id_,
            "evaluation": Evaluation(evaluation),
            "geometry_empty": empty,
            "stability_available": stability is not None,
            "stability": stability,
            "area_change": change,
            "area_percentage": pct,
        }

    def test_states_for_polygons(self):
        from ..brdrq_utils import classify_brdrq_states

        rows = [
            self._row("a"),
            self._row("b", pct=10.0),
            self._row("c", change=0.0),
            self._row("d", empty=True),
            self._row("e", evaluation="no_change"),
            self._row("f", stability=False),
            self._row("g", stability=True),
        ]
        self.assertEqual(
            classify_brdrq_states(rows, True, 5),
            ["auto_updated", "to_review", "not_changed", "to_update",
             "not_changed", "to_update", "auto_updated"],
        )

    def test_states_for_lines_use_stability(self):
        from ..brdrq_utils import classify_brdrq_states

        rows = [self._row("a", stability=True), self._row("b", stability=False)]
        self.assertEqual(
            classify_brdrq_states(rows, False, 5), ["to_review", "to_update"]
        )

    def test_several_rows_per_id(self):
        from ..brdrq_utils import classify_brdrq_states

        rows = [self._row("a"), self._row("a", change=0.0), self._row("b"),
                self._row("b", empty=True)]
        # one state per id: several predictions -> to_review, to_update wins
        self.assertEqual(
            classify_brdrq_states(rows, True, 5),
            ["to_review", "to_review", "to_update", "to_update"],
        )
        # PREDICTION_STRATEGY=ALL: every row its own state
        self.assertEqual(
            classify_brdrq_states(rows, True, 5, per_row=True),
            ["auto_updated", "not_changed", "auto_updated", "to_update"],
        )
class TestNotChangedLayer(unittest.TestCase):
    """The optional NOT_CHANGED output: thematic features with state not_changed [#228]."""

    _row = staticmethod(TestClassifyBrdrqStates._row)

    def test_split_not_changed_ids(self):
        from ..brdrq_utils import classify_brdrq_states, split_not_changed_ids

        rows = [
            self._row("a", change=0.0),
            self._row("b"),
            self._row("c", evaluation="no_change"),
            self._row("d", evaluation="not_evaluated", pct=50.0),
            self._row("e", change=0.0),
            self._row("e"),
        ]
        states = classify_brdrq_states(rows, True, 5)
        self.assertEqual(
            split_not_changed_ids(rows, states), (["a", "c"], ["b", "d", "e"])
        )
        # GRB Updater: features not affected by GRB changes are 'not changed' too
        self.assertEqual(
            split_not_changed_ids(rows, states, include_not_evaluated=True),
            (["a", "c", "d"], ["b", "e"]),
        )

    def test_not_changed_summary_message(self):
        from ..brdrq_utils import not_changed_summary_message

        self.assertEqual(
            not_changed_summary_message(3, 10),
            "Not changed: 3 of 10 features, changed: 7.",
        )

    def test_generate_not_changed_layer(self):
        from qgis.core import QgsFeature, QgsGeometry, QgsVectorLayer

        from ..brdrq_utils import generate_not_changed_layer

        def make(name, rows, extra):
            layer = QgsVectorLayer(
                "Polygon?crs=EPSG:31370&field=theme_id:string&" + extra, name, "memory"
            )
            for values, wkt in rows:
                feat = QgsFeature(layer.fields())
                feat.setAttributes(values)
                feat.setGeometry(QgsGeometry.fromWkt(wkt))
                layer.dataProvider().addFeature(feat)
            return layer

        square = "POLYGON((0 0,10 0,10 10,0 10,0 0))"
        shifted = "POLYGON((0 0,11 0,11 10,0 10,0 0))"
        thematic = make(
            "thematic",
            [(["1", "x"], square), (["2", "y"], square), (["3", "z"], square)],
            "field=name:string",
        )
        # field names of the RESULT layer as brdr writes them
        from brdr.constants import (
            EVALUATION_FIELD_NAME,
            ID_THEME_FIELD_NAME,
            SYMMETRICAL_AREA_CHANGE,
            SYMMETRICAL_AREA_PERCENTAGE_CHANGE,
        )

        result = QgsVectorLayer(
            "Polygon?crs=EPSG:31370"
            f"&field={ID_THEME_FIELD_NAME}:string"
            f"&field={EVALUATION_FIELD_NAME}:string"
            f"&field={SYMMETRICAL_AREA_CHANGE}:double"
            f"&field={SYMMETRICAL_AREA_PERCENTAGE_CHANGE}:double",
            "result",
            "memory",
        )
        for values, wkt in [
            (["1", "not_evaluated", 0.0, 0.0], square),
            (["2", "to_check_no_prediction", 10.0, 1.0], shifted),
            (["3", "no_change", 0.0, 0.0], square),
        ]:
            feat = QgsFeature(result.fields())
            feat.setAttributes(values)
            feat.setGeometry(QgsGeometry.fromWkt(wkt))
            result.dataProvider().addFeature(feat)

        workfolder = get_workfolder(os.path.dirname(__file__), "notchangedtest", temporary=True)
        layer, n_not_changed, n_thematic = generate_not_changed_layer(
            thematic, result, "theme_id", "NOT_CHANGED_test", workfolder,
            include_not_evaluated=True, remove_existing=False,
        )
        self.assertTrue(layer.isValid())
        self.assertEqual((n_not_changed, n_thematic), (2, 3))
        self.assertEqual(
            sorted((f["theme_id"], f["name"]) for f in layer.getFeatures()),
            [("1", "x"), ("3", "z")],
        )
        for feat in layer.getFeatures():
            self.assertEqual(feat.geometry().asWkt(), QgsGeometry.fromWkt(square).asWkt())
        self.assertNotIn("brdrq_state", layer.fields().names())


class TestLoadGrbReferenceLayer(unittest.TestCase):
    """load_grb_reference_layer adds the reference layer, or not [#322]."""

    @staticmethod
    def _aligner():
        from brdr.loader import DictLoader
        from shapely import wkt

        from ..brdrq_algorithm_common import build_aligner

        aligner = build_aligner(
            feedback=None, crs="EPSG:31370", processor=None,
            log_metadata=False, add_observations=False,
        )
        aligner.load_thematic_data(
            DictLoader({"1": wkt.loads("POLYGON((0 0,10 0,10 10,0 10,0 0))")})
        )
        return aligner

    @staticmethod
    def _loader_class():
        from brdr.loader import DictLoader
        from shapely import wkt

        class FakeGrbLoader(DictLoader):
            def __init__(self, grb_type, partition, aligner):
                super().__init__(
                    {"r1": wkt.loads("POLYGON((1 1,9 1,9 9,1 9,1 1))")}
                )

        return FakeGrbLoader

    def _run(self, add_to_project):
        import tempfile

        from qgis.core import QgsProject

        from ..brdrq_algorithm_common import load_grb_reference_layer

        project = QgsProject.instance()
        initial = set(project.mapLayers())
        layer = load_grb_reference_layer(
            self._aligner(), None, "brdrq_test_322_ref", None,
            tempfile.mkdtemp(prefix="brdrq_test_322_"),
            add_to_project=add_to_project,
            loader_class=self._loader_class(),
        )
        added = set(project.mapLayers()) - initial
        self.addCleanup(project.removeMapLayers, list(added))
        return layer, added

    def test_added_to_project(self):
        layer, added = self._run(True)
        self.assertEqual(layer.featureCount(), 1)
        self.assertEqual(added, {layer.id()})

    def test_not_added_to_project(self):
        layer, added = self._run(False)
        self.assertEqual(layer.featureCount(), 1)
        self.assertEqual(added, set())
class _FakeSettings:
    """In-memory QgsSettings: the tests must not touch the user's real settings."""

    store = {}

    def value(self, key, default=None):
        return self.store.get(key, default)

    def setValue(self, key, value):
        self.store[key] = value

    def allKeys(self):
        return list(self.store)

    def remove(self, key):
        self.store.pop(key, None)


def isolate_reference_settings(testcase):
    """Replace QgsSettings (also of the reference registry) by an in-memory
    store for the test, and rebuild the real reference options afterwards."""
    from .. import brdrq_config as config
    from .. import brdrq_reference_registry as registry
    from .. import brdrq_utils as u

    def restore():
        registry.clear_available_sources()
        u.refresh_reference_options(use_remote=False)

    _FakeSettings.store = {}
    testcase.addCleanup(restore)  # registered first: runs after the unpatching
    for module in (u, registry, config):
        patcher = mock.patch.object(module, "QgsSettings", _FakeSettings)
        patcher.start()
        testcase.addCleanup(patcher.stop)
    registry.clear_available_sources()
    u.refresh_reference_options(use_remote=False)


class TestUserWfsReferences(unittest.TestCase):
    def setUp(self):
        isolate_reference_settings(self)

    def _utils(self):
        from .. import brdrq_utils

        return brdrq_utils

    def test_builtin_option_indexes_do_not_change(self):
        u = self._utils()
        before = list(u.ENUM_REFERENCE_OPTIONS)
        u.add_user_wfs_reference("Parcels", "url='http://x'", "gml_id")
        u.add_user_wfs_reference("Roads", "url='http://y'", "fid")
        labels = u.get_reference_option_labels()
        self.assertEqual(labels[: len(before)], before)
        self.assertEqual(u.ENUM_REFERENCE_OPTIONS, before)
        self.assertEqual(list(u.DICT_REFERENCE_OPTIONS.keys()), before)
        self.assertEqual(labels[len(before):], ["WFS - Parcels", "WFS - Roads"])
        self.assertTrue(labels[0].startswith(u.PREFIX_LOCAL_LAYER))

    def test_roundtrip_persists_and_replaces_same_name(self):
        u = self._utils()
        u.add_user_wfs_reference("A", "src1", "id")
        u.add_user_wfs_reference("A", "src2", "id2")
        entries = u.get_user_wfs_references()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["source"], "src2")
        self.assertEqual(entries[0]["id_field"], "id2")
        self.assertEqual(entries[0]["provider"], "WFS")
        self.assertEqual(
            u.get_user_wfs_reference_by_label("WFS - A")["name"], "A"
        )
        self.assertIsNone(u.get_user_wfs_reference_by_label("WFS - B"))

    def test_remove(self):
        u = self._utils()
        u.add_user_wfs_reference("A", "src", "id")
        u.add_user_wfs_reference("B", "src", "id")
        self.assertTrue(u.remove_user_wfs_reference("A"))
        self.assertTrue(u.remove_user_wfs_reference("WFS - B"))
        self.assertFalse(u.remove_user_wfs_reference("A"))
        self.assertEqual(u.get_user_wfs_references(), [])

    def test_invalid_input_refused(self):
        u = self._utils()
        with self.assertRaises(ValueError):
            u.add_user_wfs_reference("  ", "src", "id")
        with self.assertRaises(ValueError):
            u.add_user_wfs_reference("A", "", "id")
        with self.assertRaises(ValueError):
            u.add_user_wfs_reference("A", "src", "NULL")
        self.assertEqual(u.get_user_wfs_references(), [])

    def test_corrupt_settings_give_empty_list(self):
        u = self._utils()
        _FakeSettings.store[u.USER_WFS_SETTINGS_KEY] = "{not json"
        self.assertEqual(u.get_user_wfs_references(), [])
        _FakeSettings.store[u.USER_WFS_SETTINGS_KEY] = '[{"name": "x"}, 5]'
        self.assertEqual(u.get_user_wfs_references(), [])

    def test_unreachable_service_gives_clear_message(self):
        from qgis.core import QgsProcessingException

        u = self._utils()
        entry = {
            "name": "Offline",
            "source": "pagingEnabled='disabled' typename='x:y' url='http://127.0.0.1:9/wfs' version='auto'",
            "provider": "WFS",
            "id_field": "gml_id",
        }
        with self.assertRaises(QgsProcessingException) as ctx:
            u.create_user_wfs_layer(entry)
        self.assertIn("WFS reference 'Offline' could not be loaded", str(ctx.exception))

    def test_missing_id_field_gives_clear_message(self):
        from qgis.core import QgsProcessingException, QgsVectorLayer

        u = self._utils()
        memory = QgsVectorLayer("Polygon?crs=EPSG:31370&field=a:string", "m", "memory")
        entry = {"name": "M", "source": "x", "provider": "memory", "id_field": "nope"}
        with mock.patch.object(u, "QgsVectorLayer", return_value=memory):
            with self.assertRaises(QgsProcessingException) as ctx:
                u.create_user_wfs_layer(entry)
        self.assertIn("has no field 'nope'", str(ctx.exception))


class TestFiscalParcelYears(unittest.TestCase):
    """The ADPF reference options are built from the available fiscal parcel
    years (brdr's get_available_fiscal_parcel_years), without network access
    in these tests."""

    def setUp(self):
        from .. import brdrq_utils as u

        self.u = u
        isolate_reference_settings(self)
        known = mock.patch.object(u, "_ADPF_KNOWN_YEARS", [])
        known.start()
        self.addCleanup(known.stop)
        # Put the module-level options back as they were after the test.
        self.addCleanup(lambda: u.set_available_adpf_years(u.get_available_adpf_years()))

    def _label(self, year):
        return self.u.ADPF_LABEL + str(year)

    def test_fallback_without_cache_or_network(self):
        u = self.u
        with mock.patch.object(u, "fetch_available_adpf_years") as fetch:
            u.refresh_reference_options(use_remote=False)
            fetch.assert_not_called()
        year = u.datetime.datetime.today().year
        self.assertEqual(
            u.ADPF_VERSIONS, [self._label(year - i) for i in range(u.ADPF_YEAR_COUNT)]
        )
        # no extra entries after the last built-in option
        self.assertFalse(u.ENUM_REFERENCE_OPTIONS[-1] in u.ADPF_VERSIONS)

    def test_older_years_are_appended_after_the_builtin_options(self):
        u = self.u
        u.set_available_adpf_years(range(2017, 2027))
        main = [self._label(y) for y in range(2026, 2021, -1)]
        extra = [self._label(y) for y in range(2017, 2022)]  # oldest first
        options = u.ENUM_REFERENCE_OPTIONS
        self.assertEqual(options[-len(extra):], extra)
        self.assertEqual(options[-len(extra) - 1], list(u.DICT_NL_TYPES)[-1])
        start = options.index(main[0])
        self.assertEqual(options[start:start + 5], main)
        self.assertEqual(options[0][:6], u.PREFIX_LOCAL_LAYER)
        self.assertEqual(sorted(u.ADPF_VERSIONS), sorted(main + extra))
        self.assertEqual(u.DICT_REFERENCE_OPTIONS[self._label(2017)], 2017)
        self.assertEqual(len(options), len(set(options)))

    def test_new_year_only_appends_at_the_end(self):
        u = self.u
        u.set_available_adpf_years(range(2017, 2027))
        before = list(u.ENUM_REFERENCE_OPTIONS)
        u.set_available_adpf_years(range(2017, 2028))
        after = list(u.ENUM_REFERENCE_OPTIONS)
        # everything outside the main year block keeps its index ...
        first_adpf = before.index(self._label(2026))
        self.assertEqual(before[:first_adpf], after[:first_adpf])
        self.assertEqual(before[first_adpf + 5:-5], after[first_adpf + 5:-6])
        # ... and the old extras keep theirs; the pushed-out year is added last
        self.assertEqual(after[-6:-1], before[-5:])
        self.assertEqual(after[-1], self._label(2022))

    def test_lookup_result_is_applied_and_cached(self):
        u = self.u
        u._on_adpf_years_finished(None, [2026, 2025, 2024, 2023, 2022, 2021, 2020])
        self.assertIn(self._label(2020), u.ENUM_REFERENCE_OPTIONS)
        self.assertEqual(_FakeSettings.store[u.ADPF_YEARS_SETTINGS_KEY],
                         "2020,2021,2022,2023,2024,2025,2026")
        # a next session starts from the cache, offline
        u._ADPF_KNOWN_YEARS.clear()
        u.refresh_reference_options(use_remote=False)
        self.assertIn(self._label(2020), u.ENUM_REFERENCE_OPTIONS)

    def test_failed_lookup_keeps_current_options(self):
        u = self.u
        u.refresh_reference_options(use_remote=False)
        before = list(u.ENUM_REFERENCE_OPTIONS)
        u._on_adpf_years_finished(RuntimeError("offline"))
        u._on_adpf_years_finished(None, [])
        self.assertEqual(u.ENUM_REFERENCE_OPTIONS, before)
        self.assertNotIn(u.ADPF_YEARS_SETTINGS_KEY, _FakeSettings.store)

    def test_few_years_are_padded_to_the_main_block(self):
        u = self.u
        u._on_adpf_years_finished(None, [2026, 2025])
        self.assertEqual(len(u.ADPF_VERSIONS), u.ADPF_YEAR_COUNT)

    def test_fetch_uses_brdr_function(self):
        import brdr.be.grb.utils as grb_utils

        with mock.patch.object(
            grb_utils, "get_available_fiscal_parcel_years",
            return_value=[2018, 2017, 2019], create=True,
        ) as func:
            self.assertEqual(self.u.fetch_available_adpf_years(3), [2019, 2018, 2017])
        func.assert_called_once_with(request_timeout=3)

    def test_request_is_asynchronous_and_done_once(self):
        u = self.u
        with mock.patch.object(u, "_ADPF_REMOTE_LOOKUP_DONE", False), mock.patch(
            "qgis.core.QgsApplication.taskManager"
        ) as manager, mock.patch.object(u, "fetch_available_adpf_years") as fetch:
            u.request_adpf_years_async()
            u.request_adpf_years_async()
            self.assertEqual(manager.return_value.addTask.call_count, 1)
            fetch.assert_not_called()  # runs later, in the task
        u._ADPF_PENDING_TASK = None

    def test_reference_params_for_an_older_year(self):
        u = self.u
        u.set_available_adpf_years(range(2017, 2027))
        params = u.get_reference_params(self._label(2018), None, None, None)
        self.assertEqual(params[2], "2018")


class TestMetadataRoundTrip(unittest.TestCase):
    """brdr_metadata end to end without network [#334]: brdr's GRB update
    (offline reference), the write to a layer and reading it back."""

    THEMATIC = {"1": (0, 0, 10, 10), "2": (20, 0, 30, 10), "3": (50, 0, 60, 10)}
    # Reference of "1" is shifted: only that feature is updated.
    REFERENCE = {"r1": (0.5, 0, 10.5, 10), "r2": (20, 0, 30, 10), "r3": (50, 0, 60, 10)}
    BASE = {"last_version_date": "2024-01-01"}

    def _update(self, metadata_by_id, order=("1", "2", "3"), affected=("1", "2")):
        from brdr.be.grb import grb
        from brdr.constants import METADATA_FIELD_NAME
        from brdr.loader import DictLoader
        from shapely.geometry import box, mapping

        fc = {
            "type": "FeatureCollection",
            "crs": {"type": "name", "properties": {"name": "EPSG:31370"}},
            "features": [
                {
                    "type": "Feature",
                    "geometry": mapping(box(*self.THEMATIC[key])),
                    "properties": {
                        "theme_id": key,
                        METADATA_FIELD_NAME: metadata_by_id.get(key),
                    },
                }
                for key in order
            ],
        }
        reference = {k: box(*v) for k, v in self.REFERENCE.items()}
        with mock.patch.object(
            grb, "GRBActualLoader", lambda **kwargs: DictLoader(reference)
        ), mock.patch.object(
            grb, "get_affected_ids_by_grb_change", lambda **kwargs: list(affected)
        ):
            return grb.update_featurecollection_to_actual_grb(
                fc,
                id_theme_fieldname="theme_id",
                base_metadata_field=METADATA_FIELD_NAME,
                max_distance_for_actualisation=2,
                crs="EPSG:31370",
                max_workers=-1,
            )

    @staticmethod
    def _to_layer(name, featurecollection):
        import tempfile

        from qgis.core import QgsVectorLayer

        from ..brdrq_utils import featurecollection_to_layer

        folder = tempfile.mkdtemp(prefix="brdrq_meta_")
        layer = featurecollection_to_layer(
            name, featurecollection, None, True, "group", folder, add_to_project=False
        )
        assert isinstance(layer, QgsVectorLayer) and layer.isValid()
        return layer

    def test_updated_features_have_metadata_content(self):
        import datetime

        from brdr.constants import METADATA_FIELD_NAME

        fcs = self._update({})
        rows = fcs["result"]["features"]
        updated = [
            r["properties"] for r in rows if r["properties"]["theme_id"] == "1"
        ]
        self.assertTrue(updated)
        for properties in updated:
            metadata = properties[METADATA_FIELD_NAME]
            self.assertIsInstance(metadata, dict)
            self.assertIn("actuation", metadata)
            self.assertTrue(metadata["actuation"]["reference_geometries"])
            self.assertTrue(metadata["observations"])
            # brdr 0.20: timestamps carry the UTC offset.
            stamp = datetime.datetime.fromisoformat(metadata["actuation"]["result_time"])
            self.assertIsNotNone(stamp.tzinfo)

    def test_metadata_survives_layer_roundtrip(self):
        """Dicts (updated) and JSON text (kept from the thematic field) in one
        column: after writing and reading back every value is single-encoded
        JSON text that parses to a dict, with the original base metadata
        unchanged. The unchanged feature comes first: brdr's GeoPackage
        writer then used to encode the whole column twice."""
        import json

        from brdr.constants import METADATA_FIELD_NAME

        base_text = json.dumps(self.BASE)
        fcs = self._update(
            {"1": base_text, "2": base_text, "3": base_text},
            order=("2", "1", "3"),
        )
        # brdr hands back dicts for updated rows and text for the rest.
        kinds = {
            type(f["properties"][METADATA_FIELD_NAME]).__name__
            for f in fcs["result"]["features"]
        }
        self.assertEqual(kinds, {"dict", "str"})

        layer = self._to_layer("RESULT_roundtrip", fcs["result"])
        values = {}
        for feature in layer.getFeatures():
            value = feature[METADATA_FIELD_NAME]
            self.assertIsInstance(value, str)
            parsed = json.loads(value)
            self.assertIsInstance(parsed, dict, value)
            values.setdefault(feature["theme_id"], []).append(parsed)
        self.assertEqual(values["2"], [self.BASE])
        self.assertEqual(values["3"], [self.BASE])
        for parsed in values["1"]:
            self.assertIn("actuation", parsed)

    def test_no_blob_text_in_output_fields(self):
        """No field of the written layer holds the repr of a bytes value."""
        import re

        fcs = self._update({"1": self.BASE})
        layer = self._to_layer("RESULT_blobs", fcs["result"])
        bad = re.compile(r"^(b['\"]|bytearray\(|QByteArray)")
        for feature in layer.getFeatures():
            for field in layer.fields():
                value = feature[field.name()]
                if isinstance(value, str):
                    self.assertIsNone(
                        bad.match(value), f"{field.name()}: {value[:60]}"
                    )

    def test_rerun_on_written_result(self):
        """The metadata read back from a written layer is accepted by brdr
        as base metadata: a second update keeps it and updates nothing."""
        import json

        from brdr.constants import METADATA_FIELD_NAME

        from ..brdrq_utils import attributes_to_python

        fcs = self._update({})
        layer = self._to_layer("RESULT_rerun", fcs["result"])
        first_by_id = {}
        for feature in layer.getFeatures():
            first_by_id.setdefault(feature["theme_id"], attributes_to_python(feature))
        metadata_by_id = {
            key: attrs[METADATA_FIELD_NAME] for key, attrs in first_by_id.items()
        }
        # Features without metadata (unchanged, no base metadata) stay NULL.
        self.assertIsNone(metadata_by_id["3"])
        self.assertIsInstance(json.loads(metadata_by_id["1"]), dict)

        second = self._update(metadata_by_id, affected=())
        evaluations = {}
        for row in second["result"]["features"]:
            properties = row["properties"]
            key = properties["theme_id"]
            evaluations.setdefault(key, []).append(
                properties["brdr_evaluation"].value
            )
            value = properties[METADATA_FIELD_NAME]
            if key == "1":
                self.assertIn(
                    "actuation", json.loads(value) if isinstance(value, str) else value
                )
            else:
                self.assertIsNone(value)
        # brdr uses the base metadata: the reference of feature 1 did not
        # change since it was recorded, so (at least) one prediction is
        # recognised as equal. Features 2 and 3 are untouched.
        self.assertIn("equality_by_id", evaluations["1"])
        for key in ("2", "3"):
            self.assertEqual(len(evaluations[key]), 1)
            self.assertIn(evaluations[key][0], ("not_evaluated", "no_change"))

    def _metadata_forms(self):
        """The metadata of feature 1 in the forms a layer can hold: {name: value}."""
        import json

        from brdr.constants import METADATA_FIELD_NAME

        metadata = next(
            f["properties"][METADATA_FIELD_NAME]
            for f in self._update({})["result"]["features"]
            if f["properties"]["theme_id"] == "1"
        )
        # Plain JSON types (brdr < 0.20 can hand over numpy floats, whose
        # repr is no Python literal).
        metadata = json.loads(json.dumps(metadata))
        text = json.dumps(metadata)
        return metadata, {
            "dict": metadata,
            "json_text": text,
            "double_encoded": json.dumps(text),
            "triple_encoded": json.dumps(json.dumps(text)),
            "python_text": repr(metadata),
        }

    def test_older_metadata_forms_are_used_as_base(self):
        """brdr_metadata that was written to a file can come back as JSON
        text encoded twice (brdr's GeoPackage writer before brdrQ 1.2) or as
        Python text. brdr ignores those; brdrQ converts them, so the earlier
        alignment is used: the unchanged reference is recognised."""
        from brdr.constants import METADATA_FIELD_NAME

        from ..brdrq_utils import read_metadata_value

        _, forms = self._metadata_forms()

        def evaluations(value):
            fcs = self._update({"1": value}, affected=())
            return [
                f["properties"]["brdr_evaluation"].value
                for f in fcs["result"]["features"]
                if f["properties"]["theme_id"] == "1"
            ]

        for name, raw in forms.items():
            value, status = read_metadata_value(raw)
            with self.subTest(form=name):
                self.assertIn("equality_by_id", evaluations(value))
                self.assertEqual(
                    status, "ok" if name in ("dict", "json_text") else "repaired"
                )
        # What brdr does with the unconverted text: no base observation, so
        # no recognition of the earlier alignment (and no message).
        for name in ("double_encoded", "triple_encoded", "python_text"):
            with self.subTest(raw=name):
                self.assertNotIn("equality_by_id", evaluations(forms[name]))

    def test_metadata_field_messages(self):
        """The GRB Updater tells what it did with the metadata field."""
        from brdr.aligner import Aligner
        from brdr.constants import METADATA_FIELD_NAME
        from brdr.loader import DictLoader
        from shapely.geometry import box

        from ..brdrq_algorithm_common import metadata_field_messages
        from ..brdrq_utils import read_metadata_value

        metadata, forms = self._metadata_forms()

        def messages(values, layer_fields=()):
            statuses, properties = [], {}
            for key, raw in values.items():
                value, status = read_metadata_value(raw)
                statuses.append(status)
                properties[key] = {METADATA_FIELD_NAME: value}
            aligner = Aligner(crs="EPSG:31370")
            aligner.load_thematic_data(
                DictLoader(
                    {key: box(i * 20, 0, i * 20 + 10, 10) for i, key in enumerate(values)},
                    data_dict_properties=properties,
                )
            )
            return metadata_field_messages(
                aligner, METADATA_FIELD_NAME, statuses, layer_fields
            )

        def text(msgs):
            return " | ".join(f"{level}: {t}" for level, t in msgs)

        # Valid metadata (no date inside): used, the date is reported.
        out = messages({"a": forms["json_text"], "b": forms["dict"]}, ["brdr_observations"])
        self.assertEqual([level for level, _ in out], ["info"])
        self.assertIn("no last_version_date for 2 of 2", out[0][1])
        self.assertIn("brdr_observations", out[0][1])
        # Without the observations field there is no hint.
        out = messages({"a": forms["json_text"]})
        self.assertNotIn("brdr_observations", out[0][1])
        # A date in the field: nothing to report.
        dated = dict(metadata, last_version_date="2024-01-01")
        self.assertEqual(messages({"a": dated, "b": dated}), [])
        # Converted text is reported.
        out = messages({"a": forms["double_encoded"], "b": forms["python_text"]})
        self.assertIn("2 value(s) were JSON text encoded more than once", text(out))
        # Text that is no JSON (cut off by a Shapefile field): warning, not used.
        out = messages({"a": forms["json_text"][:254], "b": forms["json_text"]})
        self.assertIn(("warning", out[0][1]), out)
        self.assertIn("1 value(s) are not valid brdr metadata", text(out))
        self.assertNotIn("no earlier alignment found", text(out))
        # JSON that is no brdr metadata (e.g. an old brdr version): warning.
        out = messages({"a": '{"formula": 1}', "b": forms["dict"]})
        self.assertIn("warning: " + METADATA_FIELD_NAME + ": 1 value(s) cannot be used", text(out))
        # Nothing usable at all.
        out = messages({"a": None, "b": ""})
        self.assertEqual(
            [level for level, _ in out], ["info"], text(out)
        )
        self.assertIn("no earlier alignment found", out[0][1])
        out = messages({"a": "not json", "b": None})
        self.assertIn("warning: " + METADATA_FIELD_NAME + ": no earlier alignment found", text(out))

    def test_metadata_to_field_value_from_brdr_result(self):
        """FeatureAligner path: the metadata of a real brdr result is written
        as JSON that parses back to the same data (no repr, no blobs)."""
        import json

        from brdr.aligner import Aligner
        from brdr.configs import AlignerConfig
        from brdr.loader import DictLoader
        from shapely.geometry import box

        from ..brdrq_utils import metadata_to_field_value

        config = AlignerConfig()
        config.log_metadata = True
        config.add_observations = True
        config.max_workers = -1
        aligner = Aligner(crs="EPSG:31370", config=config)
        aligner.load_thematic_data(DictLoader({"1": box(0, 0, 10, 10)}))
        aligner.load_reference_data(DictLoader({"r1": box(0.5, 0, 10.5, 10)}))
        aligner_result = aligner.evaluate(relevant_distances=[0.0, 1.0], max_predictions=1)
        results = aligner_result.get_results(aligner=aligner)
        metadata = results["1"][1.0]["metadata"]
        self.assertIn("actuation", metadata)
        text = metadata_to_field_value(metadata)
        self.assertIsInstance(text, str)
        self.assertEqual(json.loads(text), json.loads(json.dumps(metadata)))

    def test_json_typed_field_gets_a_dict(self):
        """A thematic layer with a JSON brdr_metadata field (GeoJSON/GeoPackage
        JSON column): QGIS turns a JSON text written into it into NULL, so
        the metadata is lost (CORRECTION layer, FeatureAligner Save)."""
        import json
        import tempfile

        from brdr.constants import METADATA_FIELD_NAME
        from qgis.core import QgsVectorLayer

        from ..brdrq_utils import (
            metadata_to_field_value,
            qt_value_to_python,
            save_layer_to_gpkg,
        )

        source = QgsVectorLayer(
            os.path.join(os.path.dirname(__file__), "themelayer_metadata.geojson"),
            "source",
        )
        self.assertTrue(source.isValid())
        res = save_layer_to_gpkg(
            source, os.path.join(tempfile.mkdtemp(), "x.gpkg"), "CORR"
        )
        layer = QgsVectorLayer(res[2] + "|layername=" + res[3], "corr", "ogr")
        ix = layer.fields().indexOf(METADATA_FIELD_NAME)
        field = layer.fields().field(ix)
        self.assertEqual(field.typeName().lower(), "json")
        feature = next(layer.getFeatures())
        data = {"actuation": {"result_time": "2026-12-22T23:00:47+01:00"}, "n": [1, 2]}

        # The problem: the text is dropped by QGIS.
        layer.dataProvider().changeAttributeValues(
            {feature.id(): {ix: json.dumps(data)}}
        )
        self.assertIsNone(
            qt_value_to_python(next(layer.getFeatures())[METADATA_FIELD_NAME])
        )
        # The fix: the value for the field is a dict (text or dict in).
        for value in (json.dumps(data), data):
            layer.dataProvider().changeAttributeValues(
                {feature.id(): {ix: metadata_to_field_value(value, field)}}
            )
            self.assertEqual(next(layer.getFeatures())[METADATA_FIELD_NAME], data)
        # Empty or invalid text: NULL, never an error.
        for value in (None, {}, "", "  ", "not json"):
            self.assertFalse(metadata_to_field_value(value, field))
        # Without a field (or with a text field) the value is text, as before.
        self.assertEqual(json.loads(metadata_to_field_value(data)), data)
        self.assertEqual(metadata_to_field_value('{"a": 1}'), '{"a": 1}')



class _RecordingFeedback:
    def __init__(self):
        self.infos = []
        self.warnings = []

    def pushInfo(self, text):
        self.infos.append(text)

    def pushWarning(self, text):
        self.warnings.append(text)


class TestBrdrWarningCollector(unittest.TestCase):
    ZM = (
        "Z values dropped during loading: brdr works in 2D and its output is "
        "always 2D (%d of 10 geometries had Z values, 0 had M values)."
    )

    def test_classify(self):
        from ..brdrq_algorithm_common import classify_brdr_warning

        self.assertEqual(classify_brdr_warning(self.ZM % 3), "zm_dropped")
        self.assertEqual(
            classify_brdr_warning(
                "Feature 'a' during loading: repaired Polygon to valid MultiPolygon; "
                "discarded nonmatching component types: none"
            ),
            "repaired",
        )
        self.assertEqual(
            classify_brdr_warning("Invalid geometry for feature 'a': boom"),
            "invalid_geometry",
        )
        self.assertIsNone(classify_brdr_warning("Aligner initialized"))
        self.assertIsNone(classify_brdr_warning("GRB downloaded: GRBType.ADP"))

    def test_aggregates_per_kind(self):
        from ..brdrq_algorithm_common import BrdrWarningCollector

        collector = BrdrWarningCollector()
        for n in range(1, 6):
            collector.pushInfo(self.ZM % n)
        collector.pushInfo("Aligner initialized")
        collector.pushInfo("Invalid geometry for feature 'x': boom")

        feedback = _RecordingFeedback()
        messages = collector.emit(feedback)
        # One message per kind, no message per feature, info is not a warning.
        self.assertEqual(len(messages), 2)
        self.assertEqual(feedback.warnings, messages)
        self.assertEqual(feedback.infos, [])
        zm = messages[0]
        self.assertIn("Z/M values", zm)
        self.assertIn("5 message(s)", zm)
        self.assertIn("(+2 more)", zm)
        self.assertEqual(zm.count("values dropped during"), 3)
        self.assertIn("1 message(s)", messages[1])
        # Emitting twice does not repeat the warnings.
        self.assertEqual(collector.emit(feedback), [])
        self.assertEqual(len(feedback.warnings), 2)

    def test_no_warnings_no_messages(self):
        from ..brdrq_algorithm_common import BrdrWarningCollector

        collector = BrdrWarningCollector()
        collector.pushInfo("Aligner initialized")
        feedback = _RecordingFeedback()
        self.assertEqual(collector.emit(feedback), [])
        self.assertEqual(feedback.warnings, [])

    def test_sink_gets_all_messages_and_push_warning(self):
        from ..brdrq_algorithm_common import BrdrWarningCollector

        sink = _RecordingFeedback()
        collector = BrdrWarningCollector(sink)
        collector.pushInfo("Aligner initialized")
        collector.pushInfo(self.ZM % 1)
        collector.pushWarning("something else")
        self.assertEqual(
            sink.infos, ["Aligner initialized", self.ZM % 1, "something else"]
        )
        feedback = _RecordingFeedback()
        messages = collector.emit(feedback)
        self.assertEqual(len(messages), 2)
        self.assertTrue(messages[1].startswith("brdr reported warnings"))

    def test_brdr_load_warning_reaches_collector(self):
        # Real brdr: the Z/M warning of a load goes to the feedback object
        # (brdr >= 0.20; older versions only log it).
        try:
            from brdr.logger import feedback_scope  # noqa: F401
        except ImportError:
            self.skipTest("brdr < 0.20 does not report load warnings to feedback")
        from brdr.aligner import Aligner
        from brdr.loader import DictLoader
        from shapely import wkt

        from ..brdrq_algorithm_common import BrdrWarningCollector

        collector = BrdrWarningCollector()
        aligner = Aligner(feedback=collector, crs="EPSG:31370")
        aligner.load_thematic_data(
            DictLoader(
                {
                    "a": wkt.loads("POLYGON Z ((0 0 1, 10 0 1, 10 10 1, 0 10 1, 0 0 1))"),
                    "b": wkt.loads("POLYGON ((20 0, 30 0, 30 10, 20 10, 20 0))"),
                }
            )
        )
        feedback = _RecordingFeedback()
        messages = collector.emit(feedback)
        self.assertEqual(len(messages), 1)
        self.assertIn("Z/M values", messages[0])
        self.assertIn("1 of 2 geometries had Z values", messages[0])
