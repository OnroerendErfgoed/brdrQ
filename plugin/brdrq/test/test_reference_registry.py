import os
import unittest
from unittest import mock

from processing.core.Processing import Processing
from qgis.core import QgsProcessingException, QgsProcessingModelAlgorithm

from .test_utils import isolate_reference_settings
from .utilities import get_qgis_app
from .. import brdrq_reference_registry as registry
from .. import brdrq_utils as utils

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()
Processing.initialize()

# ENUM_REFERENCE_OPTIONS on `development` before the registry (brdr 0.20.0,
# ADPF years as "YYYY"). The stored index of a model/setting is the position.
EXPECTED_LEGACY_OPTIONS = [
    "LOCREF: define LOCAL REF LAYER and UNIQUE ID in the next 2 fields",
    "BE - GRB - ADP: administratief perceel",
    "BE - GRB - ANO: anomalie",
    "BE - GRB - Adres: adres",
    "BE - GRB - AdresLabel: adreslabel",
    "BE - GRB - GBA: gebouwaanhorigheid",
    "BE - GRB - GBG: gebouw aan de grond",
    "BE - GRB - GVL: gevellijn",
    "BE - GRB - GVP: gevelpunt",
    "BE - GRB - IngeschetstGebouw: ingeschetst gebouw",
    "BE - GRB - KNW: kunstwerk",
    "BE - GRB - LBZ: lokale bijhoudingszone",
    "BE - GRB - SBN: spoorbaan",
    "BE - GRB - SGBG: samengesteld gebouw",
    "BE - GRB - TRN: terrein",
    "BE - GRB - WBN: wegbaan",
    "BE - GRB - WGA: wegaanhorigheid",
    "BE - GRB - WGO: wegopdeling",
    "BE - GRB - WGR: gracht",
    "BE - GRB - WLAS: VHA-waterloopsegment",
    "BE - GRB - WLI: longitudinale weginrichting",
    "BE - GRB - WPI: puntvormige inrichting",
    "BE - GRB - WRI: putdeksel",
    "BE - GRB - WRL: spoorrail",
    "BE - GRB - WTI: transversale weginrichting",
    "BE - GRB - WTZ: watergang",
    "BE - GRB - Wegknoop: wegknoop",
    "BE - GRB - Wegsegment: wegsegment",
    "ADPF",  # slot 0 .. 4: the 5 most recent years
    "ADPF",
    "ADPF",
    "ADPF",
    "ADPF",
    "OSM - osm_buildings",
    "OSM - osm_landuse",
    "OSM - osm_streets",
    "BE - Cadastral Parcels",
    "NL - BRK - KadastraleGrens",
    "NL - BRK - Perceel",
    "NL - BRK - OpenbareRuimteNaam",
    "NL - BRK - Bebouwing",
    "NL - BRK - Nummeraanduidingreeks",
]

FIXTURE_MODEL = os.path.join(os.path.dirname(__file__), "model_reference_5.model3")


class IsolatedRegistryTestCase(unittest.TestCase):
    """In-memory settings (the real registry and WFS list stay untouched); the
    real reference options are rebuilt afterwards."""

    def setUp(self):
        isolate_reference_settings(self)
        utils.set_available_adpf_years([2026, 2025, 2024, 2023, 2022])


class TestLegacyBlock(IsolatedRegistryTestCase):
    def test_legacy_snapshot_equals_development_order(self):
        options = list(utils.ENUM_REFERENCE_OPTIONS)
        normalised = [
            "ADPF" if o.startswith(utils.ADPF_LABEL) else o for o in options
        ]
        self.assertEqual(normalised[: len(EXPECTED_LEGACY_OPTIONS)], EXPECTED_LEGACY_OPTIONS)
        self.assertEqual(len(registry.LEGACY_KEYS), len(EXPECTED_LEGACY_OPTIONS))
        self.assertEqual(len(set(registry.LEGACY_KEYS)), len(registry.LEGACY_KEYS))

    def test_legacy_keys_map_to_the_same_index(self):
        for index, key in enumerate(registry.LEGACY_KEYS):
            self.assertEqual(registry.key_of(index), key)
            self.assertEqual(registry.index_of(key), index)
            self.assertEqual(
                utils.reference_label_for_index(index), utils.ENUM_REFERENCE_OPTIONS[index]
            )
        self.assertEqual(registry.index_of("locref"), 0)
        self.assertEqual(registry.index_of("grb:GBA"), 5)
        self.assertEqual(registry.index_of("adpf:slot0"), 28)
        self.assertEqual(registry.index_of("be:cadastral_parcels"), 36)
        self.assertEqual(registry.index_of("nl:brk:nummeraanduidingreeks"), 41)

    def test_adpf_slot_zero_is_newest_year(self):
        self.assertEqual(
            registry.source_by_key("adpf:slot0").label, utils.ADPF_LABEL + "2026"
        )
        utils.set_available_adpf_years([2027, 2026, 2025, 2024, 2023, 2022])
        self.assertEqual(
            registry.source_by_key("adpf:slot0").label, utils.ADPF_LABEL + "2027"
        )
        self.assertEqual(registry.index_of("adpf:slot0"), 28)

    def test_older_adpf_years_are_appended_and_never_shift(self):
        n = len(registry.LEGACY_KEYS)
        utils.set_available_adpf_years(range(2026, 2019, -1))  # 2026..2020
        # slots 2026..2022; 2021 and 2020 are appended, oldest first
        self.assertEqual(registry.index_of("adpf:year2020"), n)
        self.assertEqual(registry.index_of("adpf:year2021"), n + 1)
        before = list(utils.ENUM_REFERENCE_OPTIONS)
        # a new year arrives and older years that were not known before show up
        utils.set_available_adpf_years(range(2027, 2017, -1))  # 2027..2018
        after = list(utils.ENUM_REFERENCE_OPTIONS)
        self.assertEqual(registry.index_of("adpf:year2020"), n)
        self.assertEqual(registry.index_of("adpf:year2021"), n + 1)
        # new ones go to the end, in the order first seen (ascending)
        self.assertEqual(registry.index_of("adpf:year2018"), n + 2)
        self.assertEqual(registry.index_of("adpf:year2019"), n + 3)
        self.assertEqual(registry.index_of("adpf:year2022"), n + 4)
        # every index outside the 5 ADPF slots keeps its option
        for index, label in enumerate(before):
            if not 28 <= index < 33:
                self.assertEqual(after[index], label)
        self.assertGreater(len(after), len(before))

    def test_grb_updater_list_is_the_frozen_grb_part(self):
        grb_keys = [k for k in registry.LEGACY_KEYS if k.startswith("grb:")]
        self.assertEqual(len(utils.GRB_TYPES), len(grb_keys))
        for key, label in zip(grb_keys, utils.GRB_TYPES):
            self.assertEqual(registry.source_by_key(key).label, label)
        self.assertEqual(utils.grb_label_for_index(0), utils.GRB_TYPES[0])
        with self.assertRaises(QgsProcessingException):
            utils.grb_label_for_index(len(utils.GRB_TYPES))

    def test_new_brdr_member_is_appended_after_the_block(self):
        registry.register_source("grb:NEWTYPE", "BE - GRB - NEWTYPE: new", "grb", "NEWTYPE")
        index = registry.index_of("grb:NEWTYPE")
        self.assertEqual(index, len(registry.LEGACY_KEYS))
        self.assertEqual(utils._grb_option_labels()[-1], "BE - GRB - NEWTYPE: new")


class TestExtensionBlock(IsolatedRegistryTestCase):
    def test_register_and_remove_never_change_an_existing_index(self):
        a = registry.register_source("wfs:aaa", "WFS - a", "wfs").index
        b = registry.register_source("wfs:bbb", "WFS - b", "wfs").index
        self.assertEqual((a, b), (len(registry.LEGACY_KEYS), len(registry.LEGACY_KEYS) + 1))
        legacy = {k: registry.index_of(k) for k in ("locref", "grb:GBA", "adpf:slot0")}
        self.assertTrue(registry.unregister_source("wfs:aaa"))
        c = registry.register_source("wfs:ccc", "WFS - c", "wfs").index
        self.assertEqual(c, b + 1)  # the index of the removed source is not reused
        self.assertEqual(registry.index_of("wfs:bbb"), b)
        for key, index in legacy.items():
            self.assertEqual(registry.index_of(key), index)
        # re-registering the removed key brings back its own index
        self.assertEqual(registry.register_source("wfs:aaa", "WFS - a", "wfs").index, a)

    def test_registry_is_persisted(self):
        index = registry.register_source("wfs:persist", "WFS - p", "wfs").index
        registry.clear_available_sources()  # like a new session
        self.assertEqual(registry.register_source("wfs:persist", "WFS - p", "wfs").index, index)
        self.assertEqual(registry.register_source("wfs:next", "WFS - n", "wfs").index, index + 1)

    def test_removed_source_raises_clear_message(self):
        index = registry.register_source("wfs:gone", "WFS - gone", "wfs").index
        registry.unregister_source("wfs:gone")
        for call in (
            lambda: registry.source_by_key("wfs:gone"),
            lambda: registry.index_of("wfs:gone"),
            lambda: registry.source_by_index(index),
        ):
            with self.assertRaises(QgsProcessingException) as ctx:
                call()
            self.assertIn("was removed or is not enabled", str(ctx.exception))
            self.assertIn("wfs:gone", str(ctx.exception))
        with self.assertRaises(QgsProcessingException):
            utils.reference_label_for_index(index)
        with self.assertRaises(QgsProcessingException):
            utils.reference_label_for_index(index + 100)  # never existed
        with self.assertRaises(QgsProcessingException):
            utils.reference_label_for_index("x")

    def test_builtin_sources_cannot_be_removed(self):
        with self.assertRaises(ValueError):
            registry.unregister_source("locref")

    def test_wfs_source_keeps_its_index_in_the_enum_and_is_refused_there(self):
        label = utils.add_user_wfs_reference("mine", "url=http://x", "gml_id")
        index = registry.index_of(registry.WFS_KEY_PREFIX + utils.get_user_wfs_references()[0]["id"])
        utils.refresh_reference_options(use_remote=False)
        self.assertIn("FeatureAligner only", utils.ENUM_REFERENCE_OPTIONS[index])
        with self.assertRaises(QgsProcessingException) as ctx:
            utils.reference_label_for_index(index)
        self.assertIn("FeatureAligner", str(ctx.exception))
        self.assertEqual(utils.get_reference_source_by_label(label).index, index)

    def test_user_wfs_gets_a_stable_key_and_a_tombstone(self):
        label = utils.add_user_wfs_reference("mine", "url=http://x", "gml_id")
        (entry,) = utils.get_user_wfs_references()
        key = utils.user_wfs_key(entry)
        index = registry.index_of(key)
        # saving the same name again keeps key and index
        utils.add_user_wfs_reference("mine", "url=http://y", "gml_id")
        (entry2,) = utils.get_user_wfs_references()
        self.assertEqual(utils.user_wfs_key(entry2), key)
        self.assertEqual(registry.index_of(key), index)
        self.assertEqual(utils.reference_key_for_label(label), key)
        self.assertTrue(utils.remove_user_wfs_reference("mine"))
        with self.assertRaises(QgsProcessingException):
            registry.index_of(key)
        self.assertTrue(registry.is_removed(key))
        utils.add_user_wfs_reference("other", "url=http://z", "gml_id")
        (entry3,) = utils.get_user_wfs_references()
        self.assertGreater(registry.index_of(utils.user_wfs_key(entry3)), index)

    def test_entries_of_an_older_version_get_an_id(self):
        import json

        utils.QgsSettings().setValue(
            utils.USER_WFS_SETTINGS_KEY,
            json.dumps([{"name": "old", "source": "url=http://x", "id_field": "fid"}]),
        )
        (entry,) = utils.get_user_wfs_references()
        self.assertTrue(entry["id"])
        self.assertEqual(utils.get_user_wfs_references()[0]["id"], entry["id"])


class TestLabelMigration(IsolatedRegistryTestCase):
    def test_label_of_an_older_version_becomes_a_key(self):
        default = utils.ENUM_REFERENCE_OPTIONS[0]
        cases = {
            "BE - GRB - GBG: gebouw aan de grond": "grb:GBG",
            utils.ADPF_LABEL + "2026": "adpf:slot0",
            utils.ADPF_LABEL + "2024": "adpf:slot2",
            "OSM - osm_streets": "osm:osm_streets",
            "BE - Cadastral Parcels": "be:cadastral_parcels",
            "NL - BRK - Perceel": "nl:brk:perceel",
            default: "locref",
        }
        for label, key in cases.items():
            self.assertEqual(utils.reference_key_for_label(label), key, label)
            self.assertEqual(
                utils.resolve_stored_reference_choice("", label, default), (label, key)
            )

    def test_unknown_label_falls_back_to_locref_with_warning(self):
        default = utils.ENUM_REFERENCE_OPTIONS[0]
        with mock.patch.object(utils, "_log_brdrq_warning") as warn:
            self.assertEqual(
                utils.resolve_stored_reference_choice("", "WFS - deleted", default),
                (default, "locref"),
            )
        warn.assert_called_once()

    def test_stored_key_wins_over_label(self):
        default = utils.ENUM_REFERENCE_OPTIONS[0]
        self.assertEqual(
            utils.resolve_stored_reference_choice("grb:GBG", "something else", default),
            ("BE - GRB - GBG: gebouw aan de grond", "grb:GBG"),
        )

    def test_removed_key_falls_back_with_warning(self):
        default = utils.ENUM_REFERENCE_OPTIONS[0]
        registry.register_source("wfs:gone", "WFS - gone", "wfs")
        registry.unregister_source("wfs:gone")
        with mock.patch.object(utils, "_log_brdrq_warning") as warn:
            self.assertEqual(
                utils.resolve_stored_reference_choice("wfs:gone", "WFS - gone", default),
                (default, "locref"),
            )
        warn.assert_called_once()

    def test_wfs_label_is_migrated_and_survives_a_rename_of_the_key_holder(self):
        label = utils.add_user_wfs_reference("mine", "url=http://x", "gml_id")
        default = utils.ENUM_REFERENCE_OPTIONS[0]
        got_label, key = utils.resolve_stored_reference_choice("", label, default)
        self.assertEqual(got_label, label)
        self.assertTrue(key.startswith("wfs:"))


class TestGetReferenceParams(IsolatedRegistryTestCase):
    def test_params_are_unchanged_for_every_kind(self):
        from brdr.be.grb.enums import GRBType

        label = "BE - GRB - GBG: gebouw aan de grond"
        self.assertEqual(
            utils.get_reference_params(label, None, None, "EPSG:31370"),
            (GRBType["GBG"], "GBG", "GBG"),
        )
        adpf = utils.ADPF_LABEL + "2025"
        self.assertEqual(
            utils.get_reference_params(adpf, None, None, "EPSG:31370"),
            (adpf, adpf, "2025"),
        )
        for label in ("OSM - osm_buildings", "BE - Cadastral Parcels", "NL - BRK - Perceel"):
            self.assertEqual(
                utils.get_reference_params(label, None, None, "EPSG:31370"),
                (label, label, label),
            )
        with self.assertRaises(QgsProcessingException):
            utils.get_reference_params(utils.ENUM_REFERENCE_OPTIONS[0], None, None, "EPSG:31370")
        with self.assertRaises(QgsProcessingException):
            utils.get_reference_params("WFS - nothing", None, None, "EPSG:31370")

    def test_option_dict_matches_the_enum_positions(self):
        self.assertEqual(
            list(utils.DICT_REFERENCE_OPTIONS.keys()), utils.ENUM_REFERENCE_OPTIONS
        )
        self.assertEqual(len(set(utils.ENUM_REFERENCE_OPTIONS)), len(utils.ENUM_REFERENCE_OPTIONS))


class TestModelFixture(IsolatedRegistryTestCase):
    def test_model_with_reference_index_5_resolves_to_the_same_source(self):
        model = QgsProcessingModelAlgorithm()
        self.assertTrue(model.fromFile(FIXTURE_MODEL))
        child = model.childAlgorithm("brdrqprovider:brdrqautocorrectborders_1")
        sources = child.parameterSources()["ENUM_REFERENCE"]
        self.assertEqual(sources[0].staticValue(), 5)  # the stored value is untouched
        stored = int(sources[0].staticValue())
        self.assertEqual(registry.key_of(stored), "grb:GBA")
        self.assertEqual(
            utils.reference_label_for_index(stored), "BE - GRB - GBA: gebouwaanhorigheid"
        )
        # the same source that index 5 gave before the registry
        self.assertEqual(utils.ENUM_REFERENCE_OPTIONS[stored], EXPECTED_LEGACY_OPTIONS[5])
        # and it is still index 5 after other sources were added/removed
        registry.register_source("wfs:x", "WFS - x", "wfs")
        registry.unregister_source("wfs:x")
        utils.set_available_adpf_years(range(2030, 2010, -1))
        self.assertEqual(utils.reference_label_for_index(stored), EXPECTED_LEGACY_OPTIONS[5])


if __name__ == "__main__":
    unittest.main()
