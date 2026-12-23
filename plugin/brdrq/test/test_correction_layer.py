"""CORRECTION layer from a RESULT with several geometry types [#327]."""

import unittest

from .utilities import get_qgis_app

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()


class TestCorrectionLayerMixedGeometry(unittest.TestCase):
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

    def test_correction_layer_result_without_metadata_field(self):
        """A RESULT without a brdr_metadata column (no feature evaluated, e.g.
        the GRB Updater with brdr_observations as metadata field) still gives
        a CORRECTION layer, with an empty brdr_metadata."""
        import tempfile

        from brdr.constants import METADATA_FIELD_NAME
        from qgis.core import QgsFeature, QgsField, QgsGeometry, QgsVectorLayer

        from ..brdrq_utils import (
            featurecollection_to_layer,
            generate_correction_layer,
            qgs_field_type_string,
            qt_value_to_python,
        )

        thematic = QgsVectorLayer("Polygon?crs=EPSG:31370", "thematic", "memory")
        provider = thematic.dataProvider()
        provider.addAttributes([QgsField("brdrq_id", qgs_field_type_string())])
        thematic.updateFields()
        feat = QgsFeature(thematic.fields())
        feat.setAttribute("brdrq_id", "1")
        feat.setGeometry(QgsGeometry.fromWkt("POLYGON((0 0,9 0,9 9,0 9,0 0))"))
        provider.addFeatures([feat])

        square = [[[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]]
        collection = self._mixed_result()
        collection["features"] = [
            self._result_feature("1", {"type": "Polygon", "coordinates": square})
        ]
        tempfolder = tempfile.mkdtemp(prefix="brdrq_test_nometa_")
        result = featurecollection_to_layer(
            "result_without_metadata", collection, None, True, None,
            tempfolder, add_to_project=False,
        )
        self.assertLess(result.fields().indexFromName(METADATA_FIELD_NAME), 0)
        correction = generate_correction_layer(
            thematic,
            result,
            correction_layer_name="CORRECTION_test_nometa",
            id_theme_brdrq_fieldname="brdrq_id",
            workfolder=tempfolder,
            add_metadata=True,
        )
        self.assertIsNotNone(correction)
        self.assertTrue(correction.isValid())
        values = [
            qt_value_to_python(f[METADATA_FIELD_NAME])
            for f in correction.getFeatures()
        ]
        self.assertEqual(values, [None])
        del correction, result


class TestCorrectionLayerRemoveExisting(unittest.TestCase):
    """generate_correction_layer only removes an existing project layer with
    the same name when remove_existing is set (LOAD_OUTPUT_LAYERS) [#331]."""

    def _run(self, name, remove_existing):
        import tempfile

        from qgis.core import (
            QgsFeature,
            QgsField,
            QgsGeometry,
            QgsProject,
            QgsVectorLayer,
        )

        from ..brdrq_utils import (
            featurecollection_to_layer,
            generate_correction_layer,
            qgs_field_type_string,
        )
        from brdr.constants import (
            EVALUATION_FIELD_NAME,
            ID_THEME_FIELD_NAME,
            SYMMETRICAL_AREA_CHANGE,
            SYMMETRICAL_AREA_PERCENTAGE_CHANGE,
        )

        thematic = QgsVectorLayer("Polygon?crs=EPSG:31370", "thematic", "memory")
        provider = thematic.dataProvider()
        provider.addAttributes([QgsField("brdrq_id", qgs_field_type_string())])
        thematic.updateFields()
        feat = QgsFeature(thematic.fields())
        feat.setAttribute("brdrq_id", "1")
        feat.setGeometry(QgsGeometry.fromWkt("POLYGON((0 0,9 0,9 9,0 9,0 0))"))
        provider.addFeatures([feat])

        result_fc = {
            "type": "FeatureCollection",
            "crs": {
                "type": "name",
                "properties": {"name": "urn:ogc:def:crs:EPSG::31370"},
            },
            "features": [
                {
                    "type": "Feature",
                    "properties": {
                        ID_THEME_FIELD_NAME: "1",
                        SYMMETRICAL_AREA_CHANGE: 0.0,
                        SYMMETRICAL_AREA_PERCENTAGE_CHANGE: 0.0,
                        EVALUATION_FIELD_NAME: "to_check_no_prediction",
                    },
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [
                            [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
                        ],
                    },
                }
            ],
        }

        project = QgsProject.instance()
        initial = set(project.mapLayers())
        existing = QgsVectorLayer("Polygon?crs=EPSG:31370", name, "memory")
        project.addMapLayer(existing)
        existing_id = existing.id()
        before = set(project.mapLayers())

        # Not removed afterwards: OGR keeps the GeoPackages open until QGIS
        # exits, and deleting them earlier crashed QGIS 4 at exit (CI).
        tempfolder = tempfile.mkdtemp(prefix="brdrq_test_331_")
        result = featurecollection_to_layer(
            "result_331", result_fc, None, True, None, tempfolder,
            add_to_project=False,
        )
        correction = generate_correction_layer(
            thematic,
            result,
            correction_layer_name=name,
            id_theme_brdrq_fieldname="brdrq_id",
            workfolder=tempfolder,
            remove_existing=remove_existing,
        )
        after = set(project.mapLayers())
        self.addCleanup(project.removeMapLayers, list(after - initial))
        self.assertTrue(correction.isValid())
        # generate_correction_layer never adds the layer itself.
        self.assertNotIn(correction.id(), after)
        return existing_id, before, after

    def test_not_loaded_keeps_existing_layer(self):
        existing_id, before, after = self._run(
            "CORRECTION_test_331_off", remove_existing=False
        )
        self.assertEqual(after, before)
        self.assertIn(existing_id, after)

    def test_loaded_removes_existing_layer(self):
        existing_id, before, after = self._run(
            "CORRECTION_test_331_on", remove_existing=True
        )
        self.assertEqual(after, before - {existing_id})


class TestResultLayerState(unittest.TestCase):
    """brdrq_state and brdrq_original_wkt in the RESULT layer [#212, #215]."""

    @staticmethod
    def _feature(theme_id, x, evaluation, change, pct, empty=False):
        from brdr.constants import (
            EVALUATION_FIELD_NAME,
            ID_THEME_FIELD_NAME,
            SYMMETRICAL_AREA_CHANGE,
            SYMMETRICAL_AREA_PERCENTAGE_CHANGE,
        )

        geometry = None if empty else {
            "type": "Polygon",
            "coordinates": [[[x, 0], [x + 9, 0], [x + 9, 9], [x, 9], [x, 0]]],
        }
        return {
            "type": "Feature",
            "properties": {
                ID_THEME_FIELD_NAME: theme_id,
                SYMMETRICAL_AREA_CHANGE: change,
                SYMMETRICAL_AREA_PERCENTAGE_CHANGE: pct,
                EVALUATION_FIELD_NAME: evaluation,
            },
            "geometry": geometry,
        }

    def test_result_state_equals_correction_state(self):
        import tempfile

        from brdr.constants import ID_THEME_FIELD_NAME
        from qgis.core import QgsFeature, QgsField, QgsGeometry, QgsVectorLayer

        from ..brdrq_utils import (
            BRDRQ_ORIGINAL_WKT_FIELDNAME,
            BRDRQ_STATE_FIELDNAME,
            add_state_fields_to_result_layer,
            featurecollection_to_layer,
            generate_correction_layer,
            qgs_field_type_string,
        )

        thematic = QgsVectorLayer("Polygon?crs=EPSG:31370", "thematic", "memory")
        provider = thematic.dataProvider()
        provider.addAttributes([QgsField("brdrq_id", qgs_field_type_string())])
        thematic.updateFields()
        wkts = {}
        features = []
        for i, x in enumerate((0, 20, 40, 60, 80), start=1):
            feat = QgsFeature(thematic.fields())
            feat.setAttribute("brdrq_id", str(i))
            geom = QgsGeometry.fromWkt(
                f"POLYGON(({x} 0,{x + 9} 0,{x + 9} 9,{x} 9,{x} 0))"
            )
            wkts[str(i)] = geom.asWkt()
            feat.setGeometry(geom)
            features.append(feat)
        provider.addFeatures(features)

        collection = {
            "type": "FeatureCollection",
            "crs": {
                "type": "name",
                "properties": {"name": "urn:ogc:def:crs:EPSG::31370"},
            },
            "features": [
                self._feature("1", 0, "to_check_no_prediction", 0.5, 1.0),
                self._feature("2", 20, "to_check_no_prediction", 5.0, 20.0),
                self._feature("3", 40, "no_change", 0.0, 0.0),
                self._feature("4", 60, "to_check_no_prediction", 0.0, 0.0),
                self._feature("5", 80, "to_check_no_prediction", 0.5, 1.0, empty=True),
            ],
        }
        # Not removed afterwards (OGR keeps the GeoPackages open, see #327).
        tempfolder = tempfile.mkdtemp(prefix="brdrq_test_212_")
        result = featurecollection_to_layer(
            "result_212", collection, None, True, None, tempfolder,
            add_to_project=False,
        )
        columns_before = result.fields().names()
        add_state_fields_to_result_layer(result, thematic, "brdrq_id")
        # appended after the existing columns
        self.assertEqual(
            result.fields().names(),
            columns_before + [BRDRQ_STATE_FIELDNAME, BRDRQ_ORIGINAL_WKT_FIELDNAME],
        )
        correction = generate_correction_layer(
            thematic,
            result,
            correction_layer_name="CORRECTION_test_212",
            id_theme_brdrq_fieldname="brdrq_id",
            workfolder=tempfolder,
        )
        correction_states = {
            f["brdrq_id"]: f[BRDRQ_STATE_FIELDNAME] for f in correction.getFeatures()
        }
        result_states = {}
        for f in result.getFeatures():
            theme_id = str(f[ID_THEME_FIELD_NAME])
            result_states[theme_id] = f[BRDRQ_STATE_FIELDNAME]
            self.assertEqual(f[BRDRQ_ORIGINAL_WKT_FIELDNAME], wkts[theme_id])
        self.assertEqual(result_states, correction_states)
        self.assertEqual(
            correction_states,
            {"1": "auto_updated", "2": "to_review", "3": "not_changed",
             "4": "not_changed", "5": "to_update"},
        )
        del correction, result
