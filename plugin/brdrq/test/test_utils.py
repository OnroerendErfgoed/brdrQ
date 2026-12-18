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


class TestQtValueToPython(unittest.TestCase):
    """qt_value_to_python converts Qt attribute values to plain Python."""

    def test_none(self):
        from ..brdrq_utils import qt_value_to_python

        self.assertIsNone(qt_value_to_python(None))

    def test_null_qvariant(self):
        from qgis.PyQt.QtCore import QVariant

        from ..brdrq_utils import qt_value_to_python

        self.assertIsNone(qt_value_to_python(QVariant()))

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

        from qgis.PyQt.QtCore import QDate, QTime, QVariant

        from ..brdrq_utils import qt_value_to_python

        value = qt_value_to_python(
            {"a": [QDate(2020, 1, 2), QVariant()], "b": {"c": QTime(1, 2, 3)}}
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
