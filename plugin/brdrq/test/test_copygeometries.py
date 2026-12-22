"""Copy geometries from the CORRECTION layer to the original layer [#192]."""

import unittest

import processing
from processing.core.Processing import Processing
from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsFeature,
    QgsGeometry,
    QgsProcessingException,
    QgsProject,
    QgsVectorLayer,
)

from .utilities import get_qgis_app

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()

from ..brdrq_provider import BrdrQProvider  # noqa: E402

ALG = "brdrqprovider:brdrqcopygeometries"
SQUARE = "Polygon((0 0, 10 0, 10 10, 0 10, 0 0))"
MOVED = "Polygon((1 1, 11 1, 11 11, 1 11, 1 1))"


def make_layer(rows, geom_type="Polygon", crs="EPSG:31370", name="layer", with_state=False):
    fields = "field=id:string"
    if with_state:
        fields += "&field=brdrq_state:string"
    layer = QgsVectorLayer(f"{geom_type}?crs={crs}&{fields}", name, "memory")
    feats = []
    for row in rows:
        feat = QgsFeature(layer.fields())
        feat.setAttributes(list(row[:-1]))
        feat.setGeometry(QgsGeometry.fromWkt(row[-1]))
        feats.append(feat)
    layer.dataProvider().addFeatures(feats)
    QgsProject.instance().addMapLayer(layer)
    return layer


def wkt_by_id(layer):
    return {f["id"]: f.geometry().asWkt() for f in layer.getFeatures()}


class TestCopyGeometries(unittest.TestCase):
    def setUp(self):
        self.provider = BrdrQProvider()
        QGISAPP.processingRegistry().addProvider(self.provider)

    def tearDown(self):
        QGISAPP.processingRegistry().removeProvider(self.provider)
        QgsProject.instance().clear()

    def _run(self, original, correction, **extra):
        params = {
            "INPUT_ORIGINAL": original,
            "ID_FIELD": "id",
            "INPUT_CORRECTION": correction,
        }
        params.update(extra)
        return processing.run(ALG, params)

    def _layers(self):
        original = make_layer(
            [("1", SQUARE), ("2", SQUARE), ("3", SQUARE), ("4", SQUARE)], name="orig"
        )
        correction = make_layer(
            [
                ("1", "auto_updated", MOVED),
                ("2", "manual_updated", MOVED),
                ("3", "to_review", MOVED),
                ("9", "auto_updated", MOVED),
            ],
            name="CORRECTION",
            with_state=True,
        )
        return original, correction

    def test_default_states_edit_buffer_and_undo(self):
        original, correction = self._layers()
        result = self._run(original, correction)
        self.assertEqual(result["COPIED"], 2)
        # Edit buffer: layer is in edit mode, nothing committed
        self.assertTrue(original.isEditable())
        self.assertTrue(original.isModified())
        geoms = wkt_by_id(original)
        moved = QgsGeometry.fromWkt(MOVED).asWkt()
        square = QgsGeometry.fromWkt(SQUARE).asWkt()
        self.assertEqual(geoms["1"], moved)
        self.assertEqual(geoms["2"], moved)
        self.assertEqual(geoms["3"], square)  # to_review: unchanged
        self.assertEqual(geoms["4"], square)  # not in CORRECTION: unchanged
        self.assertEqual(len(geoms), 4)  # unmatched id 9 not added
        # one undo step restores the original
        original.undoStack().undo()
        self.assertEqual(set(wkt_by_id(original).values()), {square})
        original.rollBack()

    def test_selected_states(self):
        original, correction = self._layers()
        # options order: not_changed, auto_updated, manual_updated, to_review, ...
        result = self._run(original, correction, STATES=[3])
        self.assertEqual(result["COPIED"], 1)
        geoms = wkt_by_id(original)
        self.assertEqual(geoms["3"], QgsGeometry.fromWkt(MOVED).asWkt())
        self.assertEqual(geoms["1"], QgsGeometry.fromWkt(SQUARE).asWkt())
        original.rollBack()

    def test_duplicate_ids_are_skipped(self):
        original = make_layer([("1", SQUARE), ("1", SQUARE), ("2", SQUARE)], name="orig")
        correction = make_layer(
            [("1", "auto_updated", MOVED), ("2", "auto_updated", MOVED)],
            name="CORRECTION",
            with_state=True,
        )
        result = self._run(original, correction)
        self.assertEqual(result["COPIED"], 1)
        original.rollBack()

    def test_reprojects_correction_layer(self):
        original = make_layer([("1", SQUARE)], name="orig")
        crs_src = QgsCoordinateReferenceSystem("EPSG:31370")
        crs_dst = QgsCoordinateReferenceSystem("EPSG:3857")
        tr = QgsCoordinateTransform(crs_src, crs_dst, QgsProject.instance())
        geom = QgsGeometry.fromWkt(MOVED)
        geom.transform(tr)
        correction = make_layer(
            [("1", "auto_updated", geom.asWkt())],
            crs="EPSG:3857",
            name="CORRECTION",
            with_state=True,
        )
        self.assertEqual(self._run(original, correction)["COPIED"], 1)
        got = next(original.getFeatures()).geometry()
        expected = QgsGeometry.fromWkt(MOVED)
        self.assertLess(got.symDifference(expected).area(), 0.5)
        original.rollBack()

    def test_single_to_multi(self):
        original = make_layer(
            [("1", "MultiPolygon(((0 0, 10 0, 10 10, 0 10, 0 0)))")],
            geom_type="MultiPolygon",
            name="orig",
        )
        correction = make_layer(
            [("1", "auto_updated", MOVED)], name="CORRECTION", with_state=True
        )
        self.assertEqual(self._run(original, correction)["COPIED"], 1)
        geom = next(original.getFeatures()).geometry()
        self.assertTrue(geom.isMultipart())
        original.rollBack()

    def test_geometry_type_mismatch_raises(self):
        original = make_layer([("1", "Point(1 1)")], geom_type="Point", name="orig")
        correction = make_layer(
            [("1", "auto_updated", MOVED)], name="CORRECTION", with_state=True
        )
        with self.assertRaises(QgsProcessingException):
            self._run(original, correction)

    def test_missing_state_field_raises(self):
        original = make_layer([("1", SQUARE)], name="orig")
        correction = make_layer([("1", MOVED)], name="CORRECTION")
        with self.assertRaises(QgsProcessingException):
            self._run(original, correction)


if __name__ == "__main__":
    unittest.main()
