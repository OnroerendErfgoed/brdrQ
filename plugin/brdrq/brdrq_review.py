# -*- coding: utf-8 -*-
"""'Review in FeatureAligner': after a bulk run (Autocorrectborders, GRB Updater)
a message-bar button opens a feature of the RESULT in the FeatureAligner dock,
with the reference of the bulk run.

The decisions (which feature, which reference) are pure functions that can be
tested headless; `offer_review_button` is the thin GUI glue. It does nothing
without a QGIS interface (headless `processing.run`, models, tests) or when the
brdrQ plugin is not loaded, so the algorithms behave as before there.
"""

from dataclasses import dataclass
from typing import Optional

from brdr.constants import ID_THEME_FIELD_NAME
from qgis.PyQt.QtCore import QCoreApplication, QTimer
from qgis.core import (
    Qgis,
    QgsExpression,
    QgsFeatureRequest,
    QgsProject,
)

from . import brdrq_reference_registry as reference_registry
from .brdrq_utils import (
    BRDRQ_STATE_FIELDNAME,
    BrdrQState,
    get_reference_option_labels,
)

PLUGIN_KEY = "brdrq"
_CONTEXT = "brdrQReview"


def _tr(text):
    return QCoreApplication.translate(_CONTEXT, text)


# Features to check first, in this order (see BrdrQState and the docs).
TO_CHECK_STATES = (BrdrQState.TO_REVIEW.value, BrdrQState.TO_UPDATE.value)


@dataclass(frozen=True)
class ReviewReference:
    """The FeatureAligner reference that matches the one of the bulk run.
    `label` is None when there is no equivalent; `message` then says why."""

    label: Optional[str]
    key: Optional[str] = None
    layer_id: Optional[str] = None
    id_field: Optional[str] = None
    message: str = ""


def resolve_review_reference(
    reference_key, reference_layer=None, reference_id_field=None
):
    """FeatureAligner reference for the registry key of a bulk run.

    The FeatureAligner offers every source of the registry (same labels as the
    bulk tools), so the only cases without an equivalent are a source that is
    not available any more and a LOCREF run without a usable local layer. In
    those cases no reference is guessed: the message tells the user."""
    source = reference_registry.available_source(reference_key)
    if source is None or source.label not in get_reference_option_labels():
        return ReviewReference(
            None,
            reference_key,
            message=_tr(
                "The reference of this run ('{0}') is not available in the "
                "FeatureAligner; choose a reference in its settings."
            ).format(reference_key),
        )
    if source.kind == reference_registry.KIND_LOCREF:
        if reference_layer is None or not reference_id_field:
            return ReviewReference(
                None,
                reference_key,
                message=_tr(
                    "The local reference layer of this run is not available; "
                    "choose a reference in the FeatureAligner settings."
                ),
            )
        return ReviewReference(
            source.label,
            source.key,
            reference_layer.id(),
            str(reference_id_field),
        )
    return ReviewReference(source.label, source.key)


def pick_review_row(rows, selected_ids=()):
    """Index of the RESULT row to review, or None for an empty result.

    `rows`: iterable of (feature_id, state). Order of preference: the first
    selected RESULT feature (the user pointed at it), else the first feature
    with state `to_review`, else the first `to_update`, else the first row."""
    rows = list(rows)
    if not rows:
        return None
    selected = set(selected_ids or ())
    for i, (fid, _state) in enumerate(rows):
        if fid in selected:
            return i
    for wanted in TO_CHECK_STATES:
        for i, (_fid, state) in enumerate(rows):
            if str(state) == wanted:
                return i
    return 0


def pick_review_theme_id(result_layer, id_field=ID_THEME_FIELD_NAME):
    """Thematic id of the feature to review in a RESULT layer (None if empty).
    The RESULT always holds the thematic id in brdr's `theme_id` column."""
    if result_layer is None or not result_layer.isValid():
        return None
    names = result_layer.fields().names()
    if id_field not in names:
        return None
    request = QgsFeatureRequest().setFlags(QgsFeatureRequest.Flag.NoGeometry)
    request.setSubsetOfAttributes(
        [n for n in (id_field, BRDRQ_STATE_FIELDNAME) if n in names],
        result_layer.fields(),
    )
    features = list(result_layer.getFeatures(request))
    rows = [
        (f.id(), f.attribute(BRDRQ_STATE_FIELDNAME) if BRDRQ_STATE_FIELDNAME in names else None)
        for f in features
    ]
    index = pick_review_row(rows, result_layer.selectedFeatureIds())
    return None if index is None else features[index].attribute(id_field)


def find_feature_id(layer, id_field, theme_id):
    """QGIS feature id of the feature with `id_field` = `theme_id`, or None."""
    if layer is None or id_field not in layer.fields().names():
        return None
    request = QgsFeatureRequest(
        QgsExpression(QgsExpression.createFieldEqualityExpression(id_field, theme_id))
    ).setFlags(QgsFeatureRequest.Flag.NoGeometry)
    for feature in layer.getFeatures(request):
        return feature.id()
    return None


@dataclass(frozen=True)
class ReviewRequest:
    """What the button needs, by layer id (layers may be gone at click time)."""

    thematic_layer_id: str
    id_field: str
    result_layer_id: str
    reference: ReviewReference


def make_review_request(
    thematic_layer, id_field, result_layer, reference_key, reference_layer=None,
    reference_id_field=None,
):
    return ReviewRequest(
        thematic_layer.id(),
        str(id_field),
        result_layer.id(),
        resolve_review_reference(reference_key, reference_layer, reference_id_field),
    )


def _brdrq_plugin():
    try:
        from qgis.utils import plugins
    except ImportError:
        return None
    return plugins.get(PLUGIN_KEY)


def run_review(request, iface):
    """Open the FeatureAligner for `request` (the button action)."""
    bar = iface.messageBar()

    def warn(text):
        bar.pushMessage("brdrQ", text, level=Qgis.MessageLevel.Warning, duration=8)

    project = QgsProject.instance()
    thematic = project.mapLayer(request.thematic_layer_id)
    result = project.mapLayer(request.result_layer_id)
    plugin = _brdrq_plugin()
    if plugin is None or thematic is None:
        warn(_tr("The thematic layer of this run is no longer in the project."))
        return
    theme_id = pick_review_theme_id(result)
    if theme_id is None:
        warn(_tr("There is no RESULT feature to review (layer removed or empty)."))
        return
    feature_id = find_feature_id(thematic, request.id_field, theme_id)
    if feature_id is None:
        warn(_tr("Feature '{0}' was not found in the thematic layer.").format(theme_id))
        return
    reference = request.reference
    reference_layer = (
        project.mapLayer(reference.layer_id) if reference.layer_id else None
    )
    if reference.label is not None and reference.layer_id and reference_layer is None:
        reference = ReviewReference(
            None, reference.key,
            message=_tr("The local reference layer of this run is no longer in the project."),
        )
    note = plugin.review_in_featurealigner(
        thematic,
        feature_id,
        reference.label,
        reference_layer,
        reference.id_field,
    )
    if reference.label is None:
        warn(reference.message)
    elif note:
        warn(note)


def offer_review_button(iface, request, feedback=None):
    """Show 'Review in FeatureAligner' in the message bar. Returns False (and
    does nothing) without an interface or loaded plugin, or for an empty RESULT.
    Called from the algorithm (no-threading), the widget is created on the next
    event loop turn."""
    if iface is None or _brdrq_plugin() is None:
        return False
    try:
        from qgis.PyQt.QtWidgets import QPushButton

        def show():
            bar = iface.messageBar()
            button = QPushButton(_tr("Review in FeatureAligner"))
            button.clicked.connect(lambda _checked=False: run_review(request, iface))
            text = (
                _tr("Bulk run finished.")
                if request.reference.label is not None
                else _tr("Bulk run finished.") + " " + request.reference.message
            )
            item = bar.createMessage("brdrQ", text)
            item.layout().addWidget(button)
            bar.pushWidget(item, Qgis.MessageLevel.Success, 0)

        QTimer.singleShot(0, show)
        return True
    except Exception as exc:  # the run itself must never fail on this
        if feedback is not None:
            feedback.pushInfo(f"Review button not shown: {exc}")
        return False


def offer_review_after_run(
    thematic_layer, id_field, result_layer, reference_key,
    reference_layer=None, reference_id_field=None, feedback=None,
):
    """Entry point for the bulk algorithms (after the layers are loaded):
    builds the request and offers the button. Never raises."""
    try:
        from qgis.utils import iface

        if (
            iface is None
            or thematic_layer is None
            or result_layer is None
            or not result_layer.isValid()
            or result_layer.featureCount() == 0
            or QgsProject.instance().mapLayer(thematic_layer.id()) is None
        ):
            return False
        request = make_review_request(
            thematic_layer, id_field, result_layer, reference_key,
            reference_layer, reference_id_field,
        )
        return offer_review_button(iface, request, feedback)
    except Exception as exc:
        if feedback is not None:
            feedback.pushInfo(f"Review button not shown: {exc}")
        return False
