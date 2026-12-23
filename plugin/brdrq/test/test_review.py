import unittest
from unittest import mock

from qgis.core import QgsFeature, QgsGeometry, QgsVectorLayer

from .test_utils import isolate_reference_settings
from .utilities import get_qgis_app
from .. import brdrq_review as review
from .. import brdrq_reference_registry as registry
from .. import brdrq_utils as utils

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()


def memory_layer(rows, id_field="theme_id"):
    """rows: (id value, brdrq_state)"""
    layer = QgsVectorLayer(
        f"Polygon?crs=EPSG:31370&field={id_field}:string&field=brdrq_state:string",
        "RESULT",
        "memory",
    )
    features = []
    for theme_id, state in rows:
        feature = QgsFeature(layer.fields())
        feature.setAttributes([theme_id, state])
        feature.setGeometry(QgsGeometry.fromWkt("POLYGON((0 0,1 0,1 1,0 0))"))
        features.append(feature)
    layer.dataProvider().addFeatures(features)
    return layer


class TestPickReviewRow(unittest.TestCase):
    def test_empty(self):
        self.assertIsNone(review.pick_review_row([]))

    def test_selected_wins(self):
        rows = [(1, "to_review"), (2, "auto_updated"), (3, "to_update")]
        self.assertEqual(review.pick_review_row(rows, [2]), 1)

    def test_first_to_review_then_to_update_then_first(self):
        self.assertEqual(
            review.pick_review_row([(1, "auto_updated"), (2, "to_update"), (3, "to_review")]), 2
        )
        self.assertEqual(
            review.pick_review_row([(1, "auto_updated"), (2, "to_update")]), 1
        )
        self.assertEqual(
            review.pick_review_row([(1, "auto_updated"), (2, "not_changed")]), 0
        )

    def test_selection_outside_result_is_ignored(self):
        self.assertEqual(review.pick_review_row([(1, "none"), (2, "to_review")], [99]), 1)


class TestPickFromLayers(unittest.TestCase):
    def test_theme_id_of_first_to_review(self):
        layer = memory_layer([("a", "auto_updated"), ("b", "to_review"), ("c", "to_review")])
        self.assertEqual(review.pick_review_theme_id(layer, "theme_id"), "b")

    def test_selected_feature(self):
        layer = memory_layer([("a", "auto_updated"), ("b", "to_review"), ("c", "not_changed")])
        layer.selectByIds([[f.id() for f in layer.getFeatures() if f["theme_id"] == "c"][0]])
        self.assertEqual(review.pick_review_theme_id(layer, "theme_id"), "c")

    def test_no_state_column_and_missing_id_field(self):
        layer = QgsVectorLayer("Polygon?crs=EPSG:31370&field=theme_id:string", "R", "memory")
        feature = QgsFeature(layer.fields())
        feature.setAttributes(["x"])
        layer.dataProvider().addFeatures([feature])
        self.assertEqual(review.pick_review_theme_id(layer, "theme_id"), "x")
        self.assertIsNone(review.pick_review_theme_id(layer, "nope"))
        self.assertIsNone(review.pick_review_theme_id(None, "theme_id"))

    def test_find_feature_id(self):
        layer = memory_layer([("a", ""), ("b", "")])
        fid = review.find_feature_id(layer, "theme_id", "b")
        self.assertEqual(layer.getFeature(fid)["theme_id"], "b")
        self.assertIsNone(review.find_feature_id(layer, "theme_id", "zzz"))


class TestResolveReference(unittest.TestCase):
    def setUp(self):
        isolate_reference_settings(self)

    def test_registry_source_has_equivalent(self):
        for key in ("grb:GBG", "adpf:slot0", "osm:osm_buildings", "be:cadastral_parcels"):
            ref = review.resolve_review_reference(key)
            self.assertEqual(ref.label, registry.source_by_key(key).label)
            self.assertIn(ref.label, utils.get_reference_option_labels())
            self.assertIsNone(ref.layer_id)

    def test_locref_needs_layer_and_field(self):
        layer = memory_layer([("a", "")])
        ref = review.resolve_review_reference("locref", layer, "theme_id")
        self.assertEqual(ref.label, registry.source_by_key("locref").label)
        self.assertEqual((ref.layer_id, ref.id_field), (layer.id(), "theme_id"))
        for args in ((None, "theme_id"), (layer, None), (layer, "")):
            ref = review.resolve_review_reference("locref", *args)
            self.assertIsNone(ref.label)
            self.assertIn("local reference layer", ref.message)

    def test_unavailable_key_is_not_guessed(self):
        ref = review.resolve_review_reference("wfs:gone")
        self.assertIsNone(ref.label)
        self.assertIn("wfs:gone", ref.message)


class TestOfferWithoutInterface(unittest.TestCase):
    def test_no_iface_does_nothing(self):
        layer = memory_layer([("a", "to_review")])
        with mock.patch("qgis.utils.iface", None):
            self.assertFalse(
                review.offer_review_after_run(layer, "theme_id", layer, "grb:GBG")
            )
        self.assertFalse(review.offer_review_button(None, mock.Mock()))

    def test_plugin_not_loaded_does_nothing(self):
        with mock.patch.object(review, "_brdrq_plugin", return_value=None):
            self.assertFalse(review.offer_review_button(mock.Mock(), mock.Mock()))


class TestRunReview(unittest.TestCase):
    def setUp(self):
        isolate_reference_settings(self)

    def test_opens_plugin_with_feature_and_reference(self):
        from qgis.core import QgsProject

        thematic = memory_layer([("a", ""), ("b", "")])
        result = memory_layer([("a", "auto_updated"), ("b", "to_review")], "brdr_id")
        QgsProject.instance().addMapLayers([thematic, result])
        self.addCleanup(QgsProject.instance().removeMapLayers, [thematic.id(), result.id()])
        request = review.make_review_request(thematic, "theme_id", result, "grb:GBG")
        plugin = mock.Mock()
        plugin.review_in_featurealigner.return_value = ""
        iface = mock.Mock()
        with mock.patch.object(review, "_brdrq_plugin", return_value=plugin):
            review.run_review(request, iface)
        args = plugin.review_in_featurealigner.call_args[0]
        self.assertIs(args[0], thematic)
        self.assertEqual(thematic.getFeature(args[1])["theme_id"], "b")
        self.assertEqual(args[2], registry.source_by_key("grb:GBG").label)
        iface.messageBar().pushMessage.assert_not_called()

    def test_no_equivalent_reference_says_so(self):
        from qgis.core import QgsProject

        thematic = memory_layer([("a", "")])
        result = memory_layer([("a", "to_review")], "brdr_id")
        QgsProject.instance().addMapLayers([thematic, result])
        self.addCleanup(QgsProject.instance().removeMapLayers, [thematic.id(), result.id()])
        request = review.make_review_request(thematic, "theme_id", result, "locref")
        plugin = mock.Mock()
        plugin.review_in_featurealigner.return_value = ""
        iface = mock.Mock()
        with mock.patch.object(review, "_brdrq_plugin", return_value=plugin):
            review.run_review(request, iface)
        self.assertIsNone(plugin.review_in_featurealigner.call_args[0][2])
        iface.messageBar().pushMessage.assert_called_once()

    def test_removed_layers_warn(self):
        thematic = memory_layer([("a", "")])
        result = memory_layer([("a", "to_review")], "brdr_id")
        request = review.make_review_request(thematic, "theme_id", result, "grb:GBG")
        iface = mock.Mock()
        with mock.patch.object(review, "_brdrq_plugin", return_value=mock.Mock()):
            review.run_review(request, iface)  # not in the project
        iface.messageBar().pushMessage.assert_called_once()


class TestDockReview(unittest.TestCase):
    def test_dock_opens_feature_with_reference(self):
        from qgis.core import QgsProject
        from ..brdrq_plugin import BrdrQPlugin

        isolate_reference_settings(self)
        thematic = memory_layer([("a", ""), ("b", "")])
        QgsProject.instance().addMapLayer(thematic)
        self.addCleanup(QgsProject.instance().removeMapLayers, [thematic.id()])
        fid = review.find_feature_id(thematic, "theme_id", "b")
        plugin = BrdrQPlugin(IFACE)
        label = registry.source_by_key("grb:GBG").label
        note = plugin.review_in_featurealigner(thematic, fid, label)
        dock = plugin.dockwidget_featurealigner
        self.addCleanup(dock.deleteLater)
        self.assertEqual(note, "")
        self.assertEqual(dock.layer.id(), thematic.id())
        self.assertEqual(dock.reference_choice, label)
        self.assertEqual([f["theme_id"] for f in dock.listed_features], ["b"])


if __name__ == "__main__":
    unittest.main()
