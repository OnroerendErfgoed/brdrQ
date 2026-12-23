"""Glossary, tooltips and help texts of the UI [#367]."""

import os
import re
import unittest

from processing.core.Processing import Processing
from qgis.PyQt import QtWidgets
from qgis.core import QgsProcessingParameterDefinition

from .utilities import get_qgis_app

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()

from .. import brdrq_help  # noqa: E402
from ..brdrq_plugin import BrdrQPlugin  # noqa: E402
from ..brdrq_provider import BrdrQProvider  # noqa: E402

DOCS_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs")
)
ALGORITHM_IDS = (
    "brdrqprovider:brdrqautocorrectborders",
    "brdrqprovider:brdrqautoupdateborders",
    "brdrqprovider:brdrqcopygeometries",
)


def docs_anchors(page):
    """Anchors ``{#name}`` of a docs page (``concepts`` or ``output-attributes``)."""
    with open(os.path.join(DOCS_DIR, page + ".qmd"), encoding="utf-8") as f:
        return set(re.findall(r"\{#([A-Za-z0-9_\-]+)\}", f.read()))


class TestGlossary(unittest.TestCase):
    def test_docs_links_resolve_to_an_anchor(self):
        for key in brdrq_help.concept_keys():
            target = brdrq_help.docs_target(key)
            if target is None:
                continue
            page, anchor = target.split("#")
            self.assertTrue(page.endswith(".html"), key)
            self.assertIn(
                anchor, docs_anchors(page[: -len(".html")]), f"{key}: {target}"
            )

    def test_docs_urls_use_the_docs_site(self):
        self.assertEqual(
            brdrq_help.docs_url("relevant_distance"),
            "https://onroerenderfgoed.github.io/brdrQ/concepts.html#relevant-distance",
        )
        self.assertIsNone(brdrq_help.docs_url("settings_ok"))

    def test_every_concept_has_a_text(self):
        for key in brdrq_help.concept_keys():
            self.assertTrue(brdrq_help.concept_text(key).strip(), key)

    def test_mappings_use_existing_concepts(self):
        keys = set(brdrq_help.concept_keys())
        for mapping in (
            brdrq_help.PARAMETER_CONCEPTS,
            brdrq_help.SETTINGS_DIALOG_CONCEPTS,
            brdrq_help.DOCK_CONCEPTS,
        ):
            self.assertLessEqual(set(mapping.values()), keys)

    def test_tooltip_is_rich_text_with_link_target(self):
        html = brdrq_help.tooltip_html("open_domain")
        self.assertTrue(html.startswith("<p"))
        self.assertIn("concepts.html#open-domain", html)
        self.assertNotIn("<a ", brdrq_help.tooltip_html("settings_ok"))

    def test_help_html_has_link(self):
        self.assertIn(
            "href='https://onroerenderfgoed.github.io/brdrQ/concepts.html#processor'",
            brdrq_help.help_html("processor"),
        )


class TestAlgorithmHelp(unittest.TestCase):
    def setUp(self):
        self.provider = BrdrQProvider()
        QGISAPP.processingRegistry().addProvider(self.provider)

    def tearDown(self):
        QGISAPP.processingRegistry().removeProvider(self.provider)

    def _algorithms(self):
        for algorithm_id in ALGORITHM_IDS:
            algorithm = QGISAPP.processingRegistry().createAlgorithmById(algorithm_id)
            self.assertIsNotNone(algorithm, algorithm_id)
            yield algorithm_id, algorithm

    def test_every_parameter_has_help(self):
        for algorithm_id, algorithm in self._algorithms():
            for parameter in algorithm.parameterDefinitions():
                if parameter.flags() & QgsProcessingParameterDefinition.Flag.FlagHidden:
                    continue
                self.assertTrue(
                    parameter.help().strip(), f"{algorithm_id}: {parameter.name()}"
                )

    def test_existing_boolean_help_is_kept(self):
        algorithm = QGISAPP.processingRegistry().createAlgorithmById(ALGORITHM_IDS[0])
        text = algorithm.parameterDefinition("PROCESS_IN_BATCHES").help()
        self.assertIn("Splits the thematic features into batches", text)
        self.assertIn("concepts.html#", text)

    def test_parameter_names_and_enum_options_unchanged(self):
        algorithm = QGISAPP.processingRegistry().createAlgorithmById(ALGORITHM_IDS[0])
        self.assertEqual(
            algorithm.parameterDefinition("PREDICTIONS").options(),
            ["NO_PREDICTIONS", "PREDICTIONS"],
        )
        self.assertIsNotNone(algorithm.parameterDefinition("RELEVANT_DISTANCE"))

    def test_short_help_explains_outputs(self):
        for algorithm_id, algorithm in self._algorithms():
            text = algorithm.shortHelpString()
            self.assertIn("CORRECTION", text, algorithm_id)
            self.assertIn("output-attributes.html", text, algorithm_id)
            self.assertIn("concepts.html#", text, algorithm_id)
        for algorithm_id, algorithm in self._algorithms():
            if algorithm_id.endswith("copygeometries"):
                continue
            self.assertIn("RESULT", algorithm.shortHelpString(), algorithm_id)
            self.assertIn("redictions", algorithm.shortHelpString(), algorithm_id)


class TestSettingsDialogTooltips(unittest.TestCase):
    @staticmethod
    def _input_widgets(dialog):
        """Input widgets and buttons of the dialog (labels, containers and the internal
        parts of composite widgets such as the line edit of a spin box excluded)."""
        kinds = (
            QtWidgets.QComboBox,
            QtWidgets.QAbstractSpinBox,
            QtWidgets.QCheckBox,
            QtWidgets.QLineEdit,
            QtWidgets.QAbstractButton,
        )
        composite = (QtWidgets.QComboBox, QtWidgets.QAbstractSpinBox)
        widgets = []
        for widget in dialog.findChildren(QtWidgets.QWidget):
            if not isinstance(widget, kinds):
                continue
            parent = widget.parentWidget()
            if isinstance(parent, composite):
                continue
            widgets.append(widget)
        return widgets

    def test_every_widget_has_a_tooltip(self):
        from ..brdrq_settings import brdrQSettings

        dialog = brdrQSettings()
        widgets = self._input_widgets(dialog)
        # the form really was found: the .ui widgets and the reference sources button are in it
        self.assertIn(dialog.comboBox_odstrategy, widgets)
        self.assertIn(dialog.pushButton_manage_references, widgets)
        for widget in widgets:
            self.assertTrue(
                widget.toolTip().strip(),
                f"no tooltip: {widget.objectName() or type(widget).__name__}",
            )


    def test_reference_sources_tab_widgets_have_tooltips(self):
        from ..brdrq_reference_sources_tab import ReferenceSourcesTab

        tab = ReferenceSourcesTab()
        widgets = self._input_widgets(tab)
        self.assertIn(tab.pushButton_wfs_add, widgets)
        self.assertTrue(tab.tree.toolTip().strip())
        for widget in widgets:
            self.assertTrue(
                widget.toolTip().strip(),
                f"no tooltip: {widget.objectName() or type(widget).__name__}",
            )


class TestDockTooltips(unittest.TestCase):
    def test_dock_widgets_have_glossary_tooltips(self):
        from ..brdrq_dockwidget_featurealigner import brdrQDockWidgetFeatureAligner

        widget = brdrQDockWidgetFeatureAligner(BrdrQPlugin(IFACE), None)
        for name in brdrq_help.DOCK_CONCEPTS:
            tooltip = getattr(widget, name).toolTip()
            self.assertIn("concepts.html#", tooltip, name)
