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

    def test_correction_layer_from_mixed_result(self):
        """A mixed RESULT still gives a CORRECTION layer for every feature."""
        import tempfile

        from qgis.core import QgsFeature, QgsField, QgsGeometry, QgsVectorLayer

        from ..brdrq_utils import (
            BRDRQ_STATE_FIELDNAME,
            BrdrQState,
            featurecollection_to_layer,
            generate_correction_layer,
            qgs_field_type_string,
        )

        thematic = QgsVectorLayer("Polygon?crs=EPSG:31370", "thematic", "memory")
        provider = thematic.dataProvider()
        provider.addAttributes([QgsField("brdrq_id", qgs_field_type_string())])
        thematic.updateFields()
        features = []
        for i, x in enumerate((0, 20, 40), start=1):
            feat = QgsFeature(thematic.fields())
            feat.setAttribute("brdrq_id", str(i))
            feat.setGeometry(
                QgsGeometry.fromWkt(
                    f"POLYGON(({x} 0,{x + 9} 0,{x + 9} 9,{x} 9,{x} 0))"
                )
            )
            features.append(feat)
        provider.addFeatures(features)

        # Not removed afterwards: OGR keeps the GeoPackages open until QGIS
        # exits, and deleting them earlier crashed QGIS 4 at exit (CI).
        tempfolder = tempfile.mkdtemp(prefix="brdrq_test_327_")
        result = featurecollection_to_layer(
            "mixed_result", self._mixed_result(), None, True, None,
            tempfolder, add_to_project=False,
        )
        correction = generate_correction_layer(
            thematic,
            result,
            correction_layer_name="CORRECTION_test_327",
            id_theme_brdrq_fieldname="brdrq_id",
            workfolder=tempfolder,
        )
        self.assertIsNotNone(correction)
        self.assertTrue(correction.isValid())
        states = {
            f["brdrq_id"]: f[BRDRQ_STATE_FIELDNAME]
            for f in correction.getFeatures()
        }
        self.assertEqual(set(states), {"1", "2", "3"})
        self.assertNotEqual(states["1"], BrdrQState.TO_UPDATE.value)
        # Line/point results are not in the main (polygon) layer: those
        # features keep their geometry and are marked to update.
        self.assertEqual(states["2"], BrdrQState.TO_UPDATE.value)
        self.assertEqual(states["3"], BrdrQState.TO_UPDATE.value)
        del correction, result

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
