# -*- coding: utf-8 -*-
"""
Processing algorithm: copy the geometries of a brdrQ CORRECTION layer back to the
original thematic layer.

The CORRECTION layer (output of the bulk tools) holds the aligned geometry and a
``brdrq_state`` per feature. Features are matched with the original layer on the
thematic ID field; only features with one of the selected states get their geometry
copied. The changes go to the edit buffer of the original layer (undoable, not committed).
"""
from qgis.PyQt.QtCore import QCoreApplication
from qgis.core import (
    QgsCoordinateTransform,
    QgsGeometry,
    QgsWkbTypes,
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingOutputNumber,
    QgsProcessingParameterEnum,
    QgsProcessingParameterField,
    QgsProcessingParameterVectorLayer,
    QgsProcessing,
    QgsProject,
    NULL,
)

from .brdrq_help import apply_parameter_help, concept_links_html
from .brdrq_utils import BRDRQ_STATE_FIELDNAME, BrdrQState

MAX_LOGGED_IDS = 20
STATE_OPTIONS = [state.value for state in BrdrQState]
DEFAULT_STATES = [
    STATE_OPTIONS.index(BrdrQState.AUTO_UPDATED.value),
    STATE_OPTIONS.index(BrdrQState.MANUAL_UPDATED.value),
]


def _id_key(value):
    """Matching key for an ID value; None for an empty ID."""
    if value is None or value == NULL:
        return None
    text = str(value).strip()
    return text or None


def _short_list(ids):
    ids = sorted(ids)
    text = ", ".join(ids[:MAX_LOGGED_IDS])
    if len(ids) > MAX_LOGGED_IDS:
        text += ", ... (+%d more)" % (len(ids) - MAX_LOGGED_IDS)
    return text


def _read_ids(layer, id_field, state_field=None):
    """Return (key -> feature for unique ids, duplicate keys, number of empty ids)."""
    features = {}
    duplicates = set()
    empty = 0
    for feat in layer.getFeatures():
        key = _id_key(feat[id_field])
        if key is None:
            empty += 1
        elif key in features:
            duplicates.add(key)
        else:
            features[key] = feat
    return features, duplicates, empty


class CopyGeometriesProcessingAlgorithm(QgsProcessingAlgorithm):
    """Copy aligned geometries from a CORRECTION layer to the original layer."""

    INPUT_ORIGINAL = "INPUT_ORIGINAL"
    INPUT_CORRECTION = "INPUT_CORRECTION"
    ID_FIELD = "ID_FIELD"
    STATES = "STATES"
    COPIED = "COPIED"

    def flags(self):
        # Edits a project layer (edit buffer): must run in the main thread.
        return super().flags() | QgsProcessingAlgorithm.Flag.FlagNoThreading

    @staticmethod
    def tr(string):
        return QCoreApplication.translate("Processing", string)

    def createInstance(self):
        return CopyGeometriesProcessingAlgorithm()

    def name(self):
        return "brdrqcopygeometries"

    def displayName(self):
        return self.tr("Copy geometries")

    def shortDescription(self):
        return self.tr("Copy accepted geometries from a CORRECTION layer to the original layer.")

    def group(self):
        return self.tr("Generic")

    def groupId(self):
        return "brdrq_generic"

    def helpUrl(self):
        return "https://onroerenderfgoed.github.io/brdrQ/copygeometries.html"

    def shortHelpString(self):
        return (
            "<p>"
            + self.tr(
                "Copies the geometries of a brdrQ CORRECTION layer to the original thematic "
                "layer. Features are matched on the thematic ID; only features with a "
                "selected brdrq_state (default: auto_updated and manual_updated) are "
                "copied, all others stay unchanged."
            )
            + "</p><p><b>"
            + self.tr("Output")
            + "</b><br>"
            + self.tr(
                "No new layer: the changes are made in the edit buffer of the original "
                "layer. Review them and save, or undo (Ctrl+Z)."
            )
            + "</p><p><b>"
            + self.tr("When to use it")
            + "</b><br>"
            + self.tr(
                "After Autocorrectborders or the GRB Updater, when you have reviewed the "
                "CORRECTION layer and want to bring the accepted geometries back to your "
                "own layer."
            )
            + "</p><p><b>"
            + self.tr("More information")
            + "</b></p>"
            + concept_links_html(["state_fields", "output_layers"])
            + "<p><a href='https://onroerenderfgoed.github.io/brdrQ/copygeometries.html'>"
            + "https://onroerenderfgoed.github.io/brdrQ/copygeometries.html</a></p>"
        )

    def initAlgorithm(self, config=None):
        self.addParameter(
            QgsProcessingParameterVectorLayer(
                self.INPUT_ORIGINAL,
                self.tr("Original layer (target)"),
                [QgsProcessing.SourceType.TypeVectorAnyGeometry],
            )
        )
        self.addParameter(
            QgsProcessingParameterField(
                self.ID_FIELD,
                self.tr("Thematic ID (unique, same field name in both layers)"),
                parentLayerParameterName=self.INPUT_ORIGINAL,
            )
        )
        self.addParameter(
            QgsProcessingParameterVectorLayer(
                self.INPUT_CORRECTION,
                self.tr("CORRECTION layer (source)"),
                [QgsProcessing.SourceType.TypeVectorAnyGeometry],
            )
        )
        self.addParameter(
            QgsProcessingParameterEnum(
                self.STATES,
                self.tr("Copy features with state (%s)") % BRDRQ_STATE_FIELDNAME,
                options=STATE_OPTIONS,
                allowMultiple=True,
                defaultValue=DEFAULT_STATES,
            )
        )
        self.addOutput(
            QgsProcessingOutputNumber(self.COPIED, self.tr("Number of copied geometries"))
        )

        apply_parameter_help(self)

    def processAlgorithm(self, parameters, context, feedback):
        original = self.parameterAsVectorLayer(parameters, self.INPUT_ORIGINAL, context)
        correction = self.parameterAsVectorLayer(parameters, self.INPUT_CORRECTION, context)
        id_field = self.parameterAsString(parameters, self.ID_FIELD, context)
        state_idx = self.parameterAsEnums(parameters, self.STATES, context)
        if original is None:
            raise QgsProcessingException(self.tr("Original layer not found."))
        if correction is None:
            raise QgsProcessingException(self.tr("CORRECTION layer not found."))
        if original is correction or original.id() == correction.id():
            raise QgsProcessingException(
                self.tr("The original layer and the CORRECTION layer must be different layers.")
            )
        if not state_idx:
            raise QgsProcessingException(self.tr("Select at least one state to copy."))
        states = {STATE_OPTIONS[i] for i in state_idx}
        if original.fields().indexFromName(id_field) < 0:
            raise QgsProcessingException(
                self.tr("Field '%s' not found in the original layer.") % id_field
            )
        if correction.fields().indexFromName(id_field) < 0:
            raise QgsProcessingException(
                self.tr("Field '%s' not found in the CORRECTION layer.") % id_field
            )
        if correction.fields().indexFromName(BRDRQ_STATE_FIELDNAME) < 0:
            raise QgsProcessingException(
                self.tr("The CORRECTION layer has no '%s' field.") % BRDRQ_STATE_FIELDNAME
            )
        if original.geometryType() != correction.geometryType():
            raise QgsProcessingException(
                self.tr("The geometry types of the original layer and the CORRECTION layer differ.")
            )

        feedback.pushInfo("Reading IDs ...")
        orig_feats, orig_dups, orig_empty = _read_ids(original, id_field)
        corr_feats, corr_dups, corr_empty = _read_ids(correction, id_field)
        if orig_dups:
            feedback.pushWarning(
                "Duplicate IDs in the original layer (skipped): " + _short_list(orig_dups)
            )
        if corr_dups:
            feedback.pushWarning(
                "Duplicate IDs in the CORRECTION layer (skipped): " + _short_list(corr_dups)
            )
        if orig_empty or corr_empty:
            feedback.pushWarning(
                "Features without ID (skipped): %d in the original layer, %d in the CORRECTION layer"
                % (orig_empty, corr_empty)
            )

        transform = None
        if correction.crs() != original.crs():
            feedback.pushInfo(
                "Reprojecting from %s to %s"
                % (correction.crs().authid(), original.crs().authid())
            )
            transform = QgsCoordinateTransform(
                correction.crs(), original.crs(), QgsProject.instance()
            )

        was_editing = original.isEditable()
        if not was_editing and not original.startEditing():
            raise QgsProcessingException(self.tr("The original layer can not be edited."))

        copied = 0
        unmatched = set()
        skipped_state = 0
        skipped_other = set()
        total = max(len(corr_feats), 1)
        multi = QgsWkbTypes.isMultiType(original.wkbType())
        original.beginEditCommand("brdrQ: copy geometries")
        try:
            for i, (key, feat) in enumerate(corr_feats.items()):
                if feedback.isCanceled():
                    original.destroyEditCommand()
                    if not was_editing:
                        original.rollBack()
                    raise QgsProcessingException(self.tr("Canceled."))
                feedback.setProgress(100.0 * i / total)
                if key in corr_dups or str(feat[BRDRQ_STATE_FIELDNAME]) not in states:
                    skipped_state += 1
                    continue
                target = orig_feats.get(key)
                if target is None:
                    if key not in orig_dups:
                        unmatched.add(key)
                    continue
                if key in orig_dups:
                    continue
                geom = feat.geometry()
                if geom is None or geom.isNull() or geom.isEmpty():
                    skipped_other.add(key)
                    continue
                geom = QgsGeometry(geom)
                if transform is not None and geom.transform(transform) != 0:
                    skipped_other.add(key)
                    continue
                if geom.type() != original.geometryType():
                    skipped_other.add(key)
                    continue
                if multi != geom.isMultipart():
                    converted = geom.convertToType(original.geometryType(), multi)
                    if converted is None or converted.isNull():
                        skipped_other.add(key)
                        continue
                    geom = converted
                if original.changeGeometry(target.id(), geom):
                    copied += 1
                else:
                    skipped_other.add(key)
        except QgsProcessingException:
            raise
        except Exception:
            original.destroyEditCommand()
            raise
        original.endEditCommand()

        if unmatched:
            feedback.pushWarning(
                "IDs in the CORRECTION layer (selected states) not found in the original layer: "
                + _short_list(unmatched)
            )
        not_in_correction = set(orig_feats) - set(corr_feats) - orig_dups
        if not_in_correction:
            feedback.pushInfo(
                "IDs in the original layer without CORRECTION feature (unchanged): "
                + _short_list(not_in_correction)
            )
        if skipped_other:
            feedback.pushWarning(
                "Geometry not copied (empty, wrong type or reprojection failed): "
                + _short_list(skipped_other)
            )
        feedback.pushInfo(
            "Copied %d geometries (states: %s); %d features of the CORRECTION layer not copied because of their state or duplicate ID."
            % (copied, ", ".join(sorted(states)), skipped_state)
        )
        feedback.pushInfo(
            "Changes are in the edit buffer of '%s': review, then save or undo." % original.name()
        )
        feedback.setProgress(100)
        return {self.COPIED: copied}

