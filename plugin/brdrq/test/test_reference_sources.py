"""Reference sources switched on/off in the brdrQ Settings (#371): configuration, the
Settings tab, the FeatureAligner list and the frozen indexes.

Settings live in an in-memory store (`isolate_reference_settings`); the real QGIS profile is
not touched. The Processing dialog widget has its own tests in test_reference_widget.py.
"""

import os
import tempfile
import unittest

from qgis.PyQt.QtCore import QSettings, Qt

from .test_utils import isolate_reference_settings
from .utilities import get_qgis_app
from .. import brdrq_config as config
from .. import brdrq_reference_registry as registry
from .. import brdrq_utils as utils
from ..brdrq_reference_sources_tab import ReferenceSourcesTab
from ..brdrq_settings_dialog import BrdrQSettingsDialog

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()


class ReferenceTestCase(unittest.TestCase):
    def setUp(self):
        isolate_reference_settings(self)
        utils.set_available_adpf_years([2026, 2025, 2024, 2023, 2022])
        self.seen = []
        config.config_signals().changed.connect(self.seen.append)
        self.addCleanup(config.config_signals().changed.disconnect, self.seen.append)

    def all_keys(self):
        return [s.key for s in registry.all_sources()]


class TestConfig(unittest.TestCase):
    """The stored choice, in a temporary settings file."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = os.path.join(self._tmp.name, "brdrq-test.ini")
        self.settings = QSettings(self.path, QSettings.Format.IniFormat)

    def test_new_install_has_everything_enabled(self):
        self.assertIsNone(config.reference_selection(self.settings))
        for key in ("locref", "grb:GBG", "adpf:slot0", "osm:osm_streets", "wfs:abc"):
            self.assertTrue(config.is_reference_enabled(key, self.settings))

    def test_stored_choice_round_trip(self):
        config.set_reference_enabled(
            ["grb:GBG"], ["grb:GBG", "grb:ADP", "osm:osm_streets"], self.settings
        )
        self.settings.sync()
        again = QSettings(self.path, QSettings.Format.IniFormat)
        self.assertTrue(config.is_reference_enabled("grb:GBG", again))
        self.assertFalse(config.is_reference_enabled("grb:ADP", again))
        self.assertFalse(config.is_reference_enabled("osm:osm_streets", again))

    def test_local_layer_cannot_be_switched_off(self):
        config.set_reference_enabled([], ["locref", "grb:GBG"], self.settings)
        self.assertTrue(config.is_reference_enabled("locref", self.settings))
        self.assertFalse(config.is_reference_enabled("grb:GBG", self.settings))

    def test_a_source_that_was_not_known_when_saving_is_enabled(self):
        config.set_reference_enabled(["grb:GBG"], ["grb:GBG", "grb:ADP"], self.settings)
        self.assertTrue(config.is_reference_enabled("grb:NEWTYPE", self.settings))
        self.assertTrue(config.is_reference_enabled("wfs:new", self.settings))

    def test_corrupt_value_means_everything_enabled(self):
        self.settings.setValue("brdrq/reference_enabled", "{not json")
        self.assertTrue(config.is_reference_enabled("grb:GBG", self.settings))
        self.settings.setValue("brdrq/reference_enabled", '{"a": 1}')
        self.assertTrue(config.is_reference_enabled("grb:GBG", self.settings))

    def test_change_signal_only_for_a_real_change(self):
        seen = []
        config.config_signals().changed.connect(seen.append)
        self.addCleanup(config.config_signals().changed.disconnect, seen.append)
        config.set_reference_enabled(["a"], ["a", "b"], self.settings)
        config.set_reference_enabled(["a"], ["a", "b"], self.settings)
        config.set_reference_enabled(["a", "b"], ["a", "b"], self.settings)
        self.assertEqual(seen, [config.REFERENCE_ENABLED_KEY] * 2)

    def test_the_choice_is_no_sign_of_earlier_use(self):
        config.set_reference_enabled(["a"], ["a"], self.settings)
        self.assertFalse(config.has_earlier_settings(self.settings))


class TestFrozenIndexes(ReferenceTestCase):
    def test_disabled_entries_keep_their_index_and_the_enum_stays_full(self):
        before = {s.key: s.index for s in registry.all_sources()}
        options = list(utils.ENUM_REFERENCE_OPTIONS)
        keys = self.all_keys()
        config.set_reference_enabled(
            [k for k in keys if not k.startswith(("grb:", "osm:"))], keys
        )
        self.assertEqual({s.key: s.index for s in registry.all_sources()}, before)
        self.assertEqual(utils.ENUM_REFERENCE_OPTIONS, options)
        offered = dict(utils.enabled_reference_choices())
        self.assertNotIn(registry.index_of("grb:GBG"), offered)
        self.assertNotIn(registry.index_of("osm:osm_streets"), offered)
        self.assertIn(registry.index_of("be:cadastral_parcels"), offered)
        self.assertIn(0, offered)
        # a disabled source still resolves for a stored index (model, script)
        gbg = registry.index_of("grb:GBG")
        self.assertEqual(utils.reference_label_for_index(gbg), options[gbg])

    def test_enabled_choices_are_in_index_order_and_skip_wfs(self):
        utils.add_user_wfs_reference("mine", "url=http://x", "gml_id")
        indexes = [i for i, _ in utils.enabled_reference_choices()]
        self.assertEqual(indexes, sorted(indexes))
        wfs_index = registry.index_of(registry.WFS_KEY_PREFIX + utils.get_user_wfs_references()[0]["id"])
        self.assertNotIn(wfs_index, indexes)

    def test_feature_aligner_labels_follow_the_choice(self):
        utils.add_user_wfs_reference("mine", "url=http://x", "gml_id")
        keys = self.all_keys()
        self.assertEqual(
            utils.get_reference_option_labels(enabled_only=True),
            utils.get_reference_option_labels(),
        )
        config.set_reference_enabled(
            [k for k in keys if not k.startswith(("nl:", "wfs:"))], keys
        )
        labels = utils.get_reference_option_labels(enabled_only=True)
        self.assertFalse([lab for lab in labels if lab.startswith("NL - BRK")])
        self.assertNotIn("WFS - mine", labels)
        self.assertIn("WFS - mine", utils.get_reference_option_labels())
        self.assertTrue(labels[0].startswith(utils.PREFIX_LOCAL_LAYER))


class TestSettingsTab(ReferenceTestCase):
    def leaf(self, tab, key):
        return next(i for i in tab._leaves() if i.data(0, Qt.ItemDataRole.UserRole) == key)

    def group(self, tab, title_start):
        return next(
            tab.tree.topLevelItem(i)
            for i in range(tab.tree.topLevelItemCount())
            if tab.tree.topLevelItem(i).text(0).startswith(title_start)
        )

    def test_all_sources_are_listed_by_provider_and_checked_by_default(self):
        tab = ReferenceSourcesTab()
        keys = [i.data(0, Qt.ItemDataRole.UserRole) for i in tab._leaves()]
        self.assertEqual(sorted(keys), sorted(self.all_keys()))
        enabled, known = tab.enabled_and_known_keys()
        self.assertEqual(sorted(enabled), sorted(keys))
        self.assertEqual(
            self.leaf(tab, "locref").flags() & Qt.ItemFlag.ItemIsUserCheckable,
            Qt.ItemFlag(0),
        )  # the local layer cannot be switched off
        for title in ("GRB Flanders", "ADPF", "OpenStreetMap", "Belgian", "Dutch"):
            self.assertGreater(self.group(tab, title).childCount(), 0, title)

    def test_group_checkbox_switches_all_its_sources(self):
        tab = ReferenceSourcesTab()
        self.group(tab, "GRB Flanders").setCheckState(0, Qt.CheckState.Unchecked)
        enabled, known = tab.enabled_and_known_keys()
        self.assertFalse([k for k in enabled if k.startswith("grb:")])
        self.assertIn("osm:osm_buildings", enabled)
        self.leaf(tab, "grb:GBG").setCheckState(0, Qt.CheckState.Checked)
        self.assertEqual(
            self.group(tab, "GRB Flanders").checkState(0), Qt.CheckState.PartiallyChecked
        )

    def test_save_stores_by_stable_key_and_emits_the_signal(self):
        tab = ReferenceSourcesTab()
        self.group(tab, "Dutch").setCheckState(0, Qt.CheckState.Unchecked)
        self.leaf(tab, "osm:osm_landuse").setCheckState(0, Qt.CheckState.Unchecked)
        tab.save()
        self.assertEqual(self.seen, [config.REFERENCE_ENABLED_KEY])
        self.assertFalse(config.is_reference_enabled("nl:brk:perceel"))
        self.assertFalse(config.is_reference_enabled("osm:osm_landuse"))
        self.assertTrue(config.is_reference_enabled("osm:osm_streets"))
        # reopening shows the stored choice
        again = ReferenceSourcesTab()
        self.assertEqual(
            self.leaf(again, "nl:brk:perceel").checkState(0), Qt.CheckState.Unchecked
        )
        self.assertEqual(
            self.leaf(again, "osm:osm_streets").checkState(0), Qt.CheckState.Checked
        )

    def test_saved_wfs_references_are_listed_and_can_be_removed_here(self):
        utils.add_user_wfs_reference("mine", "url=http://x", "gml_id")
        tab = ReferenceSourcesTab()
        (wfs_key,) = [
            i.data(0, Qt.ItemDataRole.UserRole)
            for i in tab._leaves()
            if str(i.data(0, Qt.ItemDataRole.UserRole)).startswith("wfs:")
        ]
        self.assertFalse(tab.pushButton_wfs_remove.isEnabled())
        tab.tree.setCurrentItem(self.leaf(tab, wfs_key))
        self.assertTrue(tab.pushButton_wfs_remove.isEnabled())
        # the choice made in the dialog before removing is kept
        self.leaf(tab, "osm:osm_streets").setCheckState(0, Qt.CheckState.Unchecked)
        tab.remove_wfs_reference()
        self.assertEqual(utils.get_user_wfs_references(), [])
        self.assertNotIn(wfs_key, [i.data(0, Qt.ItemDataRole.UserRole) for i in tab._leaves()])
        self.assertEqual(
            self.leaf(tab, "osm:osm_streets").checkState(0), Qt.CheckState.Unchecked
        )
        self.assertIn("Removed", tab.label_wfs_status.text())

    def test_add_without_a_wfs_layer_gives_a_message(self):
        tab = ReferenceSourcesTab()
        tab.add_wfs_reference()
        self.assertIn("WFS layer", tab.label_wfs_status.text())
        self.assertEqual(utils.get_user_wfs_references(), [])

    def test_settings_dialog_has_the_tab_and_ok_saves_it(self):
        dialog = BrdrQSettingsDialog()
        titles = [dialog.tabs.tabText(i) for i in range(dialog.tabs.count())]
        self.assertEqual(titles, ["General", "Reference sources"])
        dialog.show_reference_sources()
        self.assertIs(dialog.tabs.currentWidget(), dialog.reference_tab)
        self.group(dialog.reference_tab, "OpenStreetMap").setCheckState(
            0, Qt.CheckState.Unchecked
        )
        dialog.accept()
        self.assertFalse(config.is_reference_enabled("osm:osm_streets"))

    def test_cancel_does_not_store(self):
        dialog = BrdrQSettingsDialog()
        self.group(dialog.reference_tab, "OpenStreetMap").setCheckState(
            0, Qt.CheckState.Unchecked
        )
        dialog.reject()
        self.assertTrue(config.is_reference_enabled("osm:osm_streets"))


class TestFeatureAlignerSettings(ReferenceTestCase):
    def dialog(self):
        from ..brdrq_settings import brdrQSettings

        dialog = brdrQSettings()
        self.addCleanup(dialog.deleteLater)
        return dialog

    @staticmethod
    def items(dialog):
        combo = dialog.comboBox_referencelayer
        return [combo.itemText(i) for i in range(combo.count())]

    def test_list_shows_only_enabled_sources_after_ok(self):
        dialog = self.dialog()
        all_labels = self.items(dialog)
        self.assertEqual(all_labels, utils.get_reference_option_labels())
        keys = self.all_keys()
        config.set_reference_enabled(
            [k for k in keys if not k.startswith(("grb:", "adpf:"))], keys
        )  # emits changed: the open dialog follows
        labels = self.items(dialog)
        self.assertFalse([lab for lab in labels if "GRB - GBG" in lab])
        self.assertFalse([lab for lab in labels if lab.startswith(utils.ADPF_LABEL)])
        self.assertTrue(labels[0].startswith(utils.PREFIX_LOCAL_LAYER))
        self.assertIn("OSM - osm_streets", labels)
        # enabling again brings them back in the same order
        config.set_reference_enabled(keys, keys)
        self.assertEqual(self.items(dialog), all_labels)

    def test_chosen_source_that_is_switched_off_stays_selected_with_a_warning(self):
        dialog = self.dialog()
        combo = dialog.comboBox_referencelayer
        gbg = next(lab for lab in self.items(dialog) if "GRB - GBG" in lab)
        combo.setCurrentIndex(combo.findText(gbg))
        self.assertTrue(dialog.label_reference_warning.isHidden())
        keys = self.all_keys()
        config.set_reference_enabled([k for k in keys if k != "grb:GBG"], keys)
        self.assertEqual(combo.currentText(), gbg)  # not replaced
        self.assertFalse(dialog.label_reference_warning.isHidden())
        self.assertIn("Reference sources", dialog.label_reference_warning.text())
        self.assertEqual(self.items(dialog)[-1], gbg)  # at the end, LOCREF stays first
        # choosing an enabled source removes the warning
        combo.setCurrentIndex(0)
        self.assertTrue(dialog.label_reference_warning.isHidden())

    def test_manage_button_exists(self):
        dialog = self.dialog()
        self.assertTrue(dialog.pushButton_manage_references.toolTip())
        self.assertFalse(hasattr(dialog, "comboBox_wfs_saved"))  # moved to the Settings


if __name__ == "__main__":
    unittest.main()
