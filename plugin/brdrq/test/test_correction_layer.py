"""CORRECTION layer from a RESULT with several geometry types [#327].

Not in the CI smoke set: in the QGIS 4 Linux CI container the test process
crashes at exit after generate_correction_layer (#340).
Run it locally with the QGIS interpreter (see CLAUDE.md).
"""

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
