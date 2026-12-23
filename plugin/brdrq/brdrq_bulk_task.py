# -*- coding: utf-8 -*-
"""
SPIKE (#376), DO NOT MERGE: prototype of option B, bulk alignment in a QgsTask.

Autocorrectborders without predictions, local reference layer, in three stages:

1. `prepare_bulk_input` (main thread): copy the QGIS features into plain Python
   (shapely geometries, ids, numbers). Nothing QGIS-related leaves this stage.
2. `compute_bulk` (worker thread): brdr `predict` in batches with cancel checks
   and progress. Must not touch the QGIS API (no layers, no project, no
   processing.run, no QgsNetworkAccessManager).
3. `write_bulk_results` (main thread, in `QgsTask.finished`): GeoPackage
   layers, state fields, CORRECTION layer, group and styling.

Nothing in the plugin calls this module: the Processing algorithms are
unchanged and stay synchronous (`processing.run`, Model Designer, headless).
"""
import os
import threading
import time
from dataclasses import dataclass, field

from brdr.aligner import AlignerResult
from brdr.enums import AlignerResultType, OpenDomainStrategy, SnapStrategy
from brdr.loader import DictLoader

from .brdrq_algorithm_common import (
    BATCH_SIZE_SINGLE,
    BrdrWarningCollector,
    IdChecker,
    build_aligner,
    build_processor,
    results_to_geojson,
)

SPIKE_ENV_FLAG = "BRDRQ_SPIKE_BULK_TASK"


def spike_enabled():
    """The prototype is off unless BRDRQ_SPIKE_BULK_TASK=1 (nothing calls it yet)."""
    return os.environ.get(SPIKE_ENV_FLAG) == "1"


class BulkCancelled(Exception):
    """Raised in the worker thread when the task was cancelled between batches."""


@dataclass
class BulkInput:
    """Everything stage 2 needs, as plain Python (no QGIS objects)."""

    crs: str
    id_field: str
    thematic: dict
    reference: dict
    relevant_distance: float
    processor: str = "AlignerGeometryProcessor"  # name of brdrq_utils.Processor
    od_strategy: str = "SNAP_ALL_SIDE"
    snap_strategy: str = "PREFER_VERTICES"
    multi_as_single_modus: bool = True
    correction_distance: float = 0.01
    threshold_overlap_percentage: int = 50
    batch_size: int = BATCH_SIZE_SINGLE
    add_metadata: bool = False
    problems: list = field(default_factory=list)


def _clean_geometry(geom):
    """QGIS geometry -> valid 2D shapely geometry (or None)."""
    from .brdrq_utils import geom_qgis_to_shapely

    if geom is None or geom.isNull() or geom.isEmpty():
        return None
    if not geom.isGeosValid():
        geom = geom.makeValid()
    geom.get().dropZValue()
    geom.get().dropMValue()
    return geom_qgis_to_shapely(geom)


def prepare_bulk_input(
    thematic_layer,
    id_field,
    reference_layer,
    reference_id_field,
    relevant_distance,
    is_canceled=lambda: False,
    **options,
):
    """Stage 1 (main thread): QGIS features -> BulkInput."""
    thematic = {}
    checker = IdChecker(id_field)
    for feature in thematic_layer.getFeatures():
        if is_canceled():
            raise BulkCancelled()
        id_theme = feature.attribute(id_field)
        if not checker.add(id_theme):
            continue
        thematic[id_theme] = _clean_geometry(feature.geometry())
    checker.raise_if_invalid("thematic layer")

    reference = {}
    ref_checker = IdChecker(reference_id_field)
    for feature in reference_layer.getFeatures():
        if is_canceled():
            raise BulkCancelled()
        id_reference = feature.attribute(reference_id_field)
        if not ref_checker.add(id_reference):
            continue
        reference[id_reference] = _clean_geometry(feature.geometry())
    problems = ref_checker.problems()
    return BulkInput(
        crs=thematic_layer.crs().authid(),
        id_field=id_field,
        thematic=thematic,
        reference=reference,
        relevant_distance=float(relevant_distance),
        problems=problems,
        **options,
    )


def compute_bulk(inp, is_canceled=lambda: False, set_progress=lambda pct: None):
    """
    Stage 2 (worker thread, or synchronously from a Processing algorithm):
    returns the dict of GeoJSON feature collections of `results_to_geojson`
    (empty when there are no results). Raises BulkCancelled.

    Only plain Python and brdr/shapely here: no QGIS API.
    """
    from .brdrq_utils import Processor, get_processor_by_id

    collector = BrdrWarningCollector(None)
    processor = build_processor(
        processor_enum=Processor[inp.processor],
        od_strategy=OpenDomainStrategy[inp.od_strategy],
        snap_strategy=SnapStrategy[inp.snap_strategy],
        multi_as_single_modus=inp.multi_as_single_modus,
        correction_distance=inp.correction_distance,
        threshold_overlap_percentage=inp.threshold_overlap_percentage,
        get_processor_by_id_fn=get_processor_by_id,
    )
    aligner = build_aligner(
        feedback=collector,
        crs=inp.crs,
        processor=processor,
        log_metadata=inp.add_metadata,
        add_observations=True,
    )
    aligner.load_thematic_data(DictLoader(inp.thematic, {}))
    aligner.name_thematic_id = inp.id_field
    aligner.load_reference_data(DictLoader(inp.reference))

    ids = list(aligner.thematic_data.features.keys())
    total = len(ids)
    merged = {}

    for start in range(0, total, inp.batch_size):
        if is_canceled():
            raise BulkCancelled()
        batch = ids[start:start + inp.batch_size]
        batch_results = aligner.predict(
            relevant_distances=[inp.relevant_distance], thematic_ids=batch
        ).results
        merged.update({tid: batch_results[tid] for tid in batch if tid in batch_results})
        set_progress(100.0 * (start + len(batch)) / max(total, 1))
    result = AlignerResult(merged)
    fcs = results_to_geojson(
        result,
        aligner,
        result_type=AlignerResultType.PROCESSRESULTS,
        add_metadata=inp.add_metadata,
        add_original_attributes=False,
    )
    fcs["_warnings"] = collector.summary_messages()
    return fcs



def write_bulk_results(
    fcs, thematic_layer, id_field, suffix, group, workfolder, add_to_project=True,
    review_percentage=10,
):
    """
    Stage 3 (main thread): feature collections -> layers. Returns
    {"result", "diff", "diff_plus", "diff_min", "correction"} (layers or None).
    """
    from qgis.core import QgsProject

    from .brdrq_utils import (
        add_state_fields_to_result_layer,
        featurecollection_to_layer,
        generate_correction_layer,
        move_to_group,
        remove_empty_features_from_diff_layers,
        set_layer_visibility,
    )

    layers = {}
    for key, name, geometry in (
        ("diff", "DIFF", "result_diff"),
        ("diff_plus", "DIFF_PLUS", "result_diff_plus"),
        ("diff_min", "DIFF_MIN", "result_diff_min"),
        ("result", "RESULT", "result"),
    ):
        layers[key] = featurecollection_to_layer(
            name + suffix, fcs[geometry], geometry, False, group, workfolder,
            add_to_project=add_to_project,
        )
    remove_empty_features_from_diff_layers(
        [layers["diff_min"], layers["diff_plus"], layers["diff"]]
    )
    add_state_fields_to_result_layer(
        layers["result"], thematic_layer, id_field, review_percentage=review_percentage
    )
    correction = generate_correction_layer(
        thematic_layer,
        layers["result"],
        id_theme_brdrq_fieldname=id_field,
        workfolder=workfolder,
        correction_layer_name="CORRECTION" + suffix,
        review_percentage=review_percentage,
        add_metadata=False,
        remove_existing=add_to_project,
    )
    if add_to_project:
        QgsProject.instance().addMapLayer(correction)
        set_layer_visibility(correction, True)
        move_to_group(correction, group)
    layers["correction"] = correction
    for layer in layers.values():
        if layer is not None:
            layer.reload()
            layer.triggerRepaint()
    return layers


def make_bulk_task(
    thematic_layer, id_field, reference_layer, reference_id_field, relevant_distance,
    suffix, group, workfolder, on_done=None, on_error=None, **options
):
    """
    Build (do not start) the QgsTask. Stage 1 runs here, on the calling (main)
    thread, before the task is created; add the task with
    `QgsApplication.taskManager().addTask(task)`.
    """
    from qgis.core import QgsTask

    inp = prepare_bulk_input(
        thematic_layer, id_field, reference_layer, reference_id_field,
        relevant_distance, **options,
    )

    class BulkAlignTask(QgsTask):
        def __init__(self):
            super().__init__("brdrQ: Autocorrectborders (spike)", QgsTask.Flag.CanCancel)
            self.fcs = None
            self.error = None
            self.compute_seconds = None
            self.write_seconds = None
            self.layers = None
            self.worker_thread = None

        def run(self):  # worker thread: no QGIS API below this line
            self.worker_thread = threading.current_thread().name
            t0 = time.perf_counter()
            try:
                self.fcs = compute_bulk(inp, self.isCanceled, self.setProgress)
            except BulkCancelled:
                return False
            except Exception as e:  # reported in finished()
                self.error = f"{type(e).__name__}: {e}"
                return False
            finally:
                self.compute_seconds = time.perf_counter() - t0
            return True

        def finished(self, ok):  # main thread
            if ok and self.fcs and "result" in self.fcs:
                t0 = time.perf_counter()
                self.layers = write_bulk_results(
                    self.fcs, thematic_layer, id_field, suffix, group, workfolder
                )
                self.write_seconds = time.perf_counter() - t0
            if on_error is not None and self.error:
                on_error(self.error)
            if on_done is not None:
                on_done(self, ok)

    return BulkAlignTask(), inp
