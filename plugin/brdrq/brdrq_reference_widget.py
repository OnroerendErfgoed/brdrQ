# -*- coding: utf-8 -*-
"""Dialog widget for the reference choice (``ENUM_REFERENCE``) of the Processing tools.

The Processing enum keeps its full, positional option list: the stored value of a model, a
script or a saved setting is an index into that list and must keep its meaning (see
``brdrq_reference_registry``). Only the *dialog* is filtered: this widget wrapper shows the
reference sources that are enabled in the brdrQ Settings (Reference sources). Every item
carries its frozen index as data, and the widget returns that index, so the parameter value
is the same as with the standard combobox.

* A value that is not enabled (a saved default, a model that was saved earlier) stays visible
  and selected, marked with a warning. It is never replaced silently.
* In the Model Designer the full list is shown (a model is not tied to the Settings of the
  machine it is edited on).
* ``processing.run`` and the Processing API do not use dialog widgets: they keep accepting
  every index.

The wrapper is hooked up with the parameter metadata (``widget_wrapper``); Processing imports
this module only when a dialog is built, so headless use never needs ``processing.gui``.
"""

from processing.gui.wrappers import DIALOG_MODELER, WidgetWrapper
from qgis.PyQt.QtCore import QCoreApplication
from qgis.PyQt.QtWidgets import QComboBox, QLabel, QVBoxLayout, QWidget
from qgis.core import QgsProcessingParameterDefinition, QgsProcessingParameterEnum

from . import brdrq_utils as utils

WARNING_PREFIX = "\u26a0 "


def _tr(text):
    return QCoreApplication.translate("BrdrQReferenceWidget", text)


class ReferenceEnumWidgetWrapper(WidgetWrapper):
    """Combobox with the enabled reference sources; items carry the frozen enum index."""

    def createWidget(self):
        self._warning_label = None
        self._warn_indexes = set()
        if self.dialogType == DIALOG_MODELER:
            return self._create_modeler_widget()
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        self.combobox = QComboBox(container)
        for index, label in utils.enabled_reference_choices():
            self.combobox.addItem(label, index)
        layout.addWidget(self.combobox)
        self._warning_label = QLabel(container)
        self._warning_label.setWordWrap(True)
        self._warning_label.setStyleSheet("color: #b45f06;")
        self._warning_label.setVisible(False)
        layout.addWidget(self._warning_label)
        self.combobox.currentIndexChanged.connect(self._update_warning)
        return container

    def _create_modeler_widget(self):
        """Model Designer: the full positional list, like the standard enum widget."""
        self.combobox = QComboBox()
        definition = self.parameterDefinition()
        if definition.flags() & QgsProcessingParameterDefinition.Flag.FlagOptional:
            self.combobox.addItem("[Not selected]", self.NOT_SET_OPTION)
        for i, option in enumerate(definition.options()):
            self.combobox.addItem(option, i)
        for value in self.dialog.getAvailableValuesOfType(QgsProcessingParameterEnum):
            self.combobox.addItem(self.dialog.resolveValueDescription(value), value)
        return self.combobox

    def _update_warning(self, *_args):
        if self._warning_label is None:
            return
        warn = self.combobox.currentData() in self._warn_indexes
        self._warning_label.setText(
            _tr(utils.NOT_ENABLED_REFERENCE_WARNING) if warn else ""
        )
        self._warning_label.setVisible(warn)

    def setValue(self, value):
        if isinstance(value, list):
            value = value[0] if value else None
        try:
            if value is None or value == "":
                return
            value = int(value)
        except (TypeError, ValueError):
            if self.dialogType == DIALOG_MODELER:
                self.setComboValue(value, combobox=self.combobox)
            return
        if self.dialogType == DIALOG_MODELER:
            self.setComboValue(value, combobox=self.combobox)
            return
        position = self.combobox.findData(value)
        if position < 0:
            # Not enabled (or not available): keep it visible and selected, with a warning.
            options = self.parameterDefinition().options()
            label = options[value] if 0 <= value < len(options) else f"#{value}"
            self.combobox.insertItem(0, WARNING_PREFIX + label, value)
            self._warn_indexes.add(value)
            position = 0
        self.combobox.setCurrentIndex(position)
        self._update_warning()

    def value(self):
        if self.dialogType == DIALOG_MODELER:
            return self.comboValue(combobox=self.combobox)
        return self.combobox.currentData()
