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
