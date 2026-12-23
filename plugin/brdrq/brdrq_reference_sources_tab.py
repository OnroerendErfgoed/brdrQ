# -*- coding: utf-8 -*-
"""The "Reference sources" tab of the brdrQ Settings window.

Provider groups with a checkbox per source decide which reference sources are offered in the
reference list of the FeatureAligner and of Autocorrectborders. The choice is stored by
stable key (``brdrq/reference_enabled``, see ``brdrq_config``); switching a source off only
hides it from the lists, it never changes the stored index of a model or script.

The tab also holds the saved WFS references of the project's WFS layers ("My WFS layers"):
adding and removing a saved reference takes effect at once (it is stored in the profile, as
before in the FeatureAligner settings); the checkboxes are stored when the dialog is
accepted.
"""

from qgis.PyQt.QtCore import QCoreApplication, Qt
from qgis.PyQt.QtWidgets import (
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QFormLayout,
    QWidget,
)
from qgis.core import Qgis, QgsProject, QgsVectorLayer
from qgis.gui import QgsFieldComboBox, QgsMapLayerComboBox

from . import brdrq_config as config
from . import brdrq_reference_registry as registry
from . import brdrq_utils as utils
from .brdrq_help import apply_tooltips

KEY_ROLE = Qt.ItemDataRole.UserRole


def _tr(text):
    return QCoreApplication.translate("BrdrQReferenceSourcesTab", text)


def _groups():
    """(kind, group title) in the order of the reference list."""
    return (
        (registry.KIND_LOCREF, _tr("Local layer")),
        (registry.KIND_GRB, _tr("GRB Flanders (types)")),
        (registry.KIND_ADPF, _tr("ADPF (administrative fiscal parcels)")),
        (registry.KIND_OSM, _tr("OpenStreetMap (OSM)")),
        (registry.KIND_BE, _tr("Belgian cadastral parcels")),
        (registry.KIND_NL, _tr("Dutch cadastre (BRK)")),
        (registry.KIND_WFS, _tr("My WFS layers (FeatureAligner only)")),
    )


# Tooltips (glossary keys of brdrq_help) of the widgets of this tab.
REFERENCE_SOURCES_CONCEPTS = {
    "tree": "reference_sources",
    "mMapLayerComboBox_wfs": "wfs_layer",
    "mFieldComboBox_wfs": "wfs_id",
    "lineEdit_wfs_name": "wfs_name",
    "pushButton_wfs_add": "wfs_save",
    "pushButton_wfs_remove": "wfs_remove",
}


class ReferenceSourcesTab(QWidget):
    """Tree of the reference sources with checkboxes, plus the saved WFS references."""

    def __init__(self, parent=None, settings=None):
        super().__init__(parent)
        self._settings = settings  # None = the QGIS profile; tests pass a temp file
        self.setObjectName("brdrq_reference_sources_tab")

        layout = QVBoxLayout(self)
        intro = QLabel(
            _tr(
                "Choose which reference sources are offered in the reference list of "
                "the FeatureAligner and Autocorrectborders. A source that is switched "
                "off is only hidden from these lists: models and scripts that use it "
                "keep working."
            ),
            self,
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self.tree = QTreeWidget(self)
        self.tree.setObjectName("tree")
        self.tree.setHeaderHidden(True)
        self.tree.setMinimumHeight(220)
        layout.addWidget(self.tree, 1)

        self._build_wfs_box(layout)
        apply_tooltips(self, REFERENCE_SOURCES_CONCEPTS)
        self.load()

    # --- tree -----------------------------------------------------------------
    def _checked_keys_in_tree(self):
        """{key: checked} of the leaves that are in the tree now."""
        state = {}
        for item in self._leaves():
            state[item.data(0, KEY_ROLE)] = (
                item.checkState(0) == Qt.CheckState.Checked
            )
        return state

    def _leaves(self):
        for g in range(self.tree.topLevelItemCount()):
            group = self.tree.topLevelItem(g)
            if group.data(0, KEY_ROLE) is not None:
                yield group  # the local layer is a leaf of its own
            for c in range(group.childCount()):
                yield group.child(c)

    def _rebuild_tree(self, state=None):
        """Fill the tree from the registry. `state` ({key: checked}) keeps the choice
        the user made in this dialog; without it the stored choice is used."""
        self.tree.clear()
        sources = registry.all_sources()
        enabled_flag = Qt.ItemFlag.ItemIsEnabled
        user_flags = enabled_flag | Qt.ItemFlag.ItemIsUserCheckable
        for kind, title in _groups():
            members = [s for s in sources if s.kind == kind]
            if kind == registry.KIND_LOCREF:
                for source in members:
                    item = QTreeWidgetItem(
                        self.tree, [_tr("Local layer (always available)")]
                    )
                    item.setData(0, KEY_ROLE, source.key)
                    item.setFlags(enabled_flag)  # no checkbox that can be changed
                    item.setCheckState(0, Qt.CheckState.Checked)
                    item.setToolTip(0, source.label)
                continue
            if not members:
                empty = QTreeWidgetItem(self.tree, [f"{title}: {_tr('none')}"])
                empty.setFlags(enabled_flag)  # nothing to switch
                continue
            group = QTreeWidgetItem(self.tree, [title])
            group.setFlags(user_flags | Qt.ItemFlag.ItemIsAutoTristate)
            for source in members:
                child = QTreeWidgetItem(group, [source.label])
                child.setData(0, KEY_ROLE, source.key)
                child.setFlags(user_flags)
                if state is not None and source.key in state:
                    checked = state[source.key]
                else:
                    checked = config.is_reference_enabled(source.key, self._settings)
                child.setCheckState(
                    0, Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
                )
            group.setExpanded(kind not in (registry.KIND_GRB, registry.KIND_ADPF))

    def load(self):
        """Fill the tree from the stored choice."""
        self._rebuild_tree()
        self._reload_wfs_state()

    def enabled_and_known_keys(self):
        """(enabled keys, all keys shown) as they are in the tree now."""
        state = self._checked_keys_in_tree()
        return [k for k, on in state.items() if on], list(state)

    def save(self):
        """Store the checkboxes (emits the config change signal when the choice changed)."""
        enabled, known = self.enabled_and_known_keys()
        config.set_reference_enabled(enabled, known, self._settings)

    # --- saved WFS references ----------------------------------------------------
    def _build_wfs_box(self, layout):
        box = QGroupBox(_tr("Save a WFS layer as reference (FeatureAligner only)"), self)
        form = QFormLayout(box)
        self.mMapLayerComboBox_wfs = QgsMapLayerComboBox(box)
        self.mMapLayerComboBox_wfs.setAllowEmptyLayer(True)
        self.mMapLayerComboBox_wfs.setFilters(Qgis.LayerFilter.VectorLayer)
        self.mFieldComboBox_wfs = QgsFieldComboBox(box)
        self.lineEdit_wfs_name = QLineEdit(box)
        self.lineEdit_wfs_name.setPlaceholderText(_tr("Name of the reference option"))
        self.pushButton_wfs_add = QPushButton(_tr("Save as reference"), box)
        self.pushButton_wfs_remove = QPushButton(
            _tr("Remove selected WFS reference"), box
        )
        self.label_wfs_status = QLabel("", box)
        self.label_wfs_status.setWordWrap(True)
        form.addRow(_tr("WFS layer"), self.mMapLayerComboBox_wfs)
        form.addRow(_tr("WFS unique ID"), self.mFieldComboBox_wfs)
        form.addRow(_tr("WFS reference name"), self.lineEdit_wfs_name)
        form.addRow("", self.pushButton_wfs_add)
        form.addRow("", self.pushButton_wfs_remove)
        form.addRow(self.label_wfs_status)
        layout.addWidget(box)

        self._refresh_wfs_layer_filter()
        self.mMapLayerComboBox_wfs.layerChanged.connect(self._wfs_layer_changed)
        self.pushButton_wfs_add.clicked.connect(self.add_wfs_reference)
        self.pushButton_wfs_remove.clicked.connect(self.remove_wfs_reference)
        self.tree.currentItemChanged.connect(self._reload_wfs_state)
        QgsProject.instance().layersAdded.connect(self._refresh_wfs_layer_filter)
        QgsProject.instance().layersRemoved.connect(self._refresh_wfs_layer_filter)

    def _refresh_wfs_layer_filter(self, *_args):
        """Only WFS layers of the project are offered."""
        excepted = [
            layer
            for layer in QgsProject.instance().mapLayers().values()
            if not (
                isinstance(layer, QgsVectorLayer)
                and layer.providerType() == utils.WFS_PROVIDER
            )
        ]
        self.mMapLayerComboBox_wfs.setExceptedLayerList(excepted)

    def _wfs_layer_changed(self, layer=None):
        layer = self.mMapLayerComboBox_wfs.currentLayer()
        self.mFieldComboBox_wfs.setLayer(layer)
        if layer is not None:
            if not self.lineEdit_wfs_name.text().strip():
                self.lineEdit_wfs_name.setText(layer.name())
            # A WFS layer has the feature id (gml_id / fid) as first field.
            if layer.fields().count() > 0:
                self.mFieldComboBox_wfs.setField(layer.fields().at(0).name())

    def _selected_wfs_key(self):
        item = self.tree.currentItem()
        key = item.data(0, KEY_ROLE) if item is not None else None
        if key and str(key).startswith(registry.WFS_KEY_PREFIX):
            return key
        return None

    def _reload_wfs_state(self, *_args):
        self.pushButton_wfs_remove.setEnabled(self._selected_wfs_key() is not None)

    def add_wfs_reference(self):
        layer = self.mMapLayerComboBox_wfs.currentLayer()
        if layer is None or layer.providerType() != utils.WFS_PROVIDER:
            self.label_wfs_status.setText(
                _tr("Choose a WFS layer of the project first.")
            )
            return
        try:
            label = utils.add_user_wfs_reference(
                self.lineEdit_wfs_name.text() or layer.name(),
                layer.source(),
                self.mFieldComboBox_wfs.currentField(),
                layer.providerType(),
            )
        except ValueError as exc:
            self.label_wfs_status.setText(str(exc))
            return
        self._rebuild_tree(self._checked_keys_in_tree())
        self._reload_wfs_state()
        self.label_wfs_status.setText(
            _tr("Saved '{label}'. Press OK to use it.").format(label=label)
        )

    def remove_wfs_reference(self):
        key = self._selected_wfs_key()
        if key is None:
            return
        source = registry.available_source(key)
        name = source.param if source is not None else ""
        removed = utils.remove_user_wfs_reference(name)
        self._rebuild_tree(self._checked_keys_in_tree())
        self._reload_wfs_state()
        self.label_wfs_status.setText(
            _tr("Removed '{name}'.").format(name=name)
            if removed
            else _tr("'{name}' was not found.").format(name=name)
        )
