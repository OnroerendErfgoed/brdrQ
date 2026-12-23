"""SPIKE #376 (do not merge): the three stages of the bulk QgsTask prototype.

No timing assertions: only behaviour that must hold on every machine.
"""

import json
import os
import tempfile
import threading
import unittest

import processing
import shapely
from processing.core.Processing import Processing
from qgis.core import (
    QgsApplication,
    QgsFeature,
    QgsGeometry,
    QgsProcessingFeedback,
    QgsProject,
    QgsVectorLayer,
)
from qgis.PyQt.QtCore import QEventLoop, QTimer

from .utilities import clear_settings_prefix, get_qgis_app
from .. import brdrq_bulk_task as bt
from ..brdrq_provider import BrdrQProvider

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()

CELL = 20.0
X0, Y0 = 150000.0, 170000.0


def _box(x, y, w=CELL, h=CELL, dx=0.0, dy=0.0):
    return (
        f"POLYGON(({x + dx} {y},{x + w / 2} {y + dy},{x + w} {y},{x + w} {y + h},"
        f"{x} {y + h},{x} {y}))"
    )


def make_layers(n=6):
    """n thematic polygons that are slightly off their reference cell."""
    reference = QgsVectorLayer(
        "Polygon?crs=EPSG:31370&field=refid:string", "spike_ref", "memory"
    )
    theme = QgsVectorLayer(
        "Polygon?crs=EPSG:31370&field=tid:string", "spike_theme", "memory"
    )
    ref_features, theme_features = [], []
    for i in range(n):
        x, y = X0 + i * CELL, Y0
        f = QgsFeature(reference.fields())
        f.setGeometry(QgsGeometry.fromWkt(_box(x, y)))
        f.setAttributes([f"r{i}"])
        ref_features.append(f)
        t = QgsFeature(theme.fields())
        t.setGeometry(QgsGeometry.fromWkt(_box(x + 0.4, y + 0.3, dy=0.6)))
        t.setAttributes([f"t{i}"])
        theme_features.append(t)
    reference.dataProvider().addFeatures(ref_features)
    theme.dataProvider().addFeatures(theme_features)
    return theme, reference


def _normalized_wkt(geometry):
    g = QgsGeometry(geometry)
    g.convertToMultiType()
    g.normalize()
    return g.asWkt(2)


class TestBulkTaskSpike(unittest.TestCase):
    def setUp(self):
        clear_settings_prefix("brdrqautocorrectborders")
        self.provider = BrdrQProvider()
        QGISAPP.processingRegistry().addProvider(self.provider)
        self.theme, self.reference = make_layers()
        QgsProject.instance().addMapLayer(self.theme)
        QgsProject.instance().addMapLayer(self.reference)
        self.workfolder = tempfile.mkdtemp(prefix="brdrq_spike_")

    def tearDown(self):
        QGISAPP.processingRegistry().removeProvider(self.provider)
        QgsProject.instance().removeAllMapLayers()

    def test_flag_is_off_by_default(self):
        self.assertFalse(bt.spike_enabled())

    def test_algorithm_is_untouched(self):
        """Nothing in the plugin calls the prototype; the algorithm stays synchronous."""
        here = os.path.dirname(os.path.dirname(__file__))
        for name in os.listdir(here):
            if name.endswith(".py") and name != "brdrq_bulk_task.py":
                with open(os.path.join(here, name), encoding="utf-8") as handle:
                    self.assertNotIn("brdrq_bulk_task", handle.read(), name)

    def test_stage1_gives_plain_python(self):
        inp = bt.prepare_bulk_input(self.theme, "tid", self.reference, "refid", 2.0)
        self.assertEqual(len(inp.thematic), 6)
        self.assertEqual(len(inp.reference), 6)
        self.assertEqual(inp.crs, "EPSG:31370")
        for geometry in list(inp.thematic.values()) + list(inp.reference.values()):
            self.assertEqual(type(geometry).__module__.split(".")[0], "shapely")

    def test_stage2_matches_the_algorithm(self):
        res = processing.run(
            "brdrqprovider:brdrqautocorrectborders",
            {
                "INPUT_THEMATIC": self.theme,
                "COMBOBOX_ID_THEME": "tid",
                "ENUM_REFERENCE": 0,
                "INPUT_REFERENCE": self.reference,
                "COMBOBOX_ID_REFERENCE": "refid",
                "RELEVANT_DISTANCE": 2.0,
                "PREDICTIONS": 0,
                "WORK_FOLDER": self.workfolder,
                "LOAD_OUTPUT_LAYERS": False,
            },
            feedback=QgsProcessingFeedback(),
        )
        result_layer = QgsVectorLayer(res["OUTPUT_RESULT"], "expected", "ogr")
        self.assertTrue(result_layer.isValid())
        expected = {
            f["brdr_id"]: _normalized_wkt(f.geometry())
            for f in result_layer.getFeatures()
        }
        inp = bt.prepare_bulk_input(
            self.theme, "tid", self.reference, "refid", 2.0, batch_size=2
        )
        fcs = bt.compute_bulk(inp)
        got = {}
        for feature in fcs["result"]["features"]:
            geometry = QgsGeometry.fromWkt(
                shapely.from_geojson(json.dumps(feature["geometry"])).wkt
            )
            got[feature["properties"]["brdr_id"]] = _normalized_wkt(geometry)
        self.assertEqual(expected, got)

    def test_cancel_is_checked_between_batches(self):
        inp = bt.prepare_bulk_input(
            self.theme, "tid", self.reference, "refid", 2.0, batch_size=2
        )
        calls = []
        progress = []

        def is_canceled():
            calls.append(1)
            return len(calls) > 1  # let the first batch run, then cancel

        with self.assertRaises(bt.BulkCancelled):
            bt.compute_bulk(inp, is_canceled, progress.append)
        self.assertEqual(len(progress), 1)

    def test_task_runs_stage2_in_a_worker_thread_and_stage3_on_the_main_thread(self):
        finished = {}

        def on_done(task, ok):
            finished["ok"] = ok
            finished["thread"] = threading.current_thread()
            finished["task"] = task

        task, _inp = bt.make_bulk_task(
            self.theme, "tid", self.reference, "refid", 2.0, "_SPIKE", "brdrQ_spike",
            self.workfolder, on_done=on_done, batch_size=2,
        )
        loop = QEventLoop()
        QTimer.singleShot(120_000, loop.quit)  # failsafe only, not a timing assertion
        poll = QTimer()
        poll.setInterval(20)
        poll.timeout.connect(lambda: loop.quit() if finished else None)
        poll.start()
        QgsApplication.taskManager().addTask(task)
        loop.exec()
        poll.stop()
        self.assertTrue(finished.get("ok"), task.error)
        self.assertIs(finished["thread"], threading.main_thread())
        self.assertNotEqual(task.worker_thread, threading.main_thread().name)
        self.assertEqual(task.layers["result"].featureCount(), 6)
        self.assertIn("brdrq_state", task.layers["result"].fields().names())
        self.assertIsNotNone(task.layers["correction"])


if __name__ == "__main__":
    unittest.main()
