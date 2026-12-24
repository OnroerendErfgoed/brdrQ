# -*- coding: utf-8 -*-
"""The brdrQ Settings window (menu brdrQ > Settings...): General and Reference sources tabs."""

from qgis.PyQt.QtCore import QCoreApplication
from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from . import brdrq_config as config
from .brdrq_reference_sources_tab import ReferenceSourcesTab


def _tr(text):
    return QCoreApplication.translate("BrdrQSettingsDialog", text)


class BrdrQSettingsDialog(QDialog):
    """Global (profile) brdrQ settings. OK stores them, Cancel does not."""

    def __init__(self, parent=None, settings=None):
        super().__init__(parent)
        self._settings = settings  # None = the QGIS profile; tests pass a temp file
        self.setObjectName("brdrq_settings_dialog")
        self.setWindowTitle(_tr("brdrQ Settings"))
        self.setMinimumWidth(520)

        layout = QVBoxLayout(self)
        self.tabs = QTabWidget(self)
        layout.addWidget(self.tabs)

        # General tab
        general = QWidget(self.tabs)
        form = QFormLayout(general)

        self.combo_ui_level = QComboBox(general)
        self.combo_ui_level.addItem(_tr("Simple"), config.UI_LEVEL_SIMPLE)
        self.combo_ui_level.addItem(_tr("Advanced"), config.UI_LEVEL_ADVANCED)
        self.combo_ui_level.setToolTip(
            _tr("Simple shows the most used options, Advanced shows all of them.")
        )
        form.addRow(_tr("UI level"), self.combo_ui_level)

        self.check_grb_tools = QCheckBox(_tr("Show Flanders (GRB) tools"), general)
        self.check_grb_tools.setToolTip(
            _tr(
                "Shows the GRB Updater in the brdrQ menu, the toolbar and the "
                "Processing Toolbox. Switch it off outside Flanders."
            )
        )
        form.addRow(self.check_grb_tools)
        note = QLabel(
            _tr(
                "The GRB Updater is the only Flanders-specific tool. If the "
                "Processing Toolbox does not update, restart QGIS."
            ),
            general,
        )
        note.setWordWrap(True)
        form.addRow(note)

        self.check_confirm_save = QCheckBox(
            _tr("Ask for confirmation before saving a geometry in the FeatureAligner"),
            general,
        )
        self.check_confirm_save.setToolTip(
            _tr(
                "Saving writes to your layer and cannot be undone with Ctrl+Z. "
                "Switch it off to save without asking."
            )
        )
        form.addRow(self.check_confirm_save)
        self.tabs.addTab(general, _tr("General"))

        # Reference sources tab
        self.reference_tab = ReferenceSourcesTab(self.tabs, self._settings)
        self.tabs.addTab(self.reference_tab, _tr("Reference sources"))

        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

        self.load()

    def load(self):
        """Fill the widgets from the stored settings."""
        index = self.combo_ui_level.findData(config.get_ui_level(self._settings))
        self.combo_ui_level.setCurrentIndex(max(index, 0))
        self.check_grb_tools.setChecked(config.show_grb_tools(self._settings))
        self.check_confirm_save.setChecked(config.confirm_save(self._settings))

    def show_reference_sources(self):
        """Open the Reference sources tab (used by the FeatureAligner settings)."""
        self.tabs.setCurrentWidget(self.reference_tab)

    def save(self):
        """Store the widget values (emits the config change signal for changed values)."""
        self.reference_tab.save()
        config.set_ui_level(self.combo_ui_level.currentData(), self._settings)
        config.set_show_grb_tools(self.check_grb_tools.isChecked(), self._settings)
        config.set_confirm_save(self.check_confirm_save.isChecked(), self._settings)

    def accept(self):
        self.save()
        super().accept()
