"""brdrQ must use its own brdr installation, also when another plugin (such as
qpip) puts its own package folder with other versions on sys.path and in
PYTHONPATH."""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from .utilities import get_qgis_app
from .. import brdrq_module_importer as importer

QGISAPP, CANVAS, IFACE, PARENT = get_qgis_app()


def _fake_distribution(site_dir, name, version, requires=()):
    info = os.path.join(site_dir, f"{name}-{version}.dist-info")
    os.makedirs(info, exist_ok=True)
    lines = ["Metadata-Version: 2.1", f"Name: {name}", f"Version: {version}"]
    lines += [f"Requires-Dist: {r}" for r in requires]
    with open(os.path.join(info, "METADATA"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


class TestForeignPackageDirs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.profile = os.path.join(self.tmp, "profiles", "default")
        # The folder qpip uses: <profile>/python/dependencies/<python version>
        self.foreign = os.path.join(self.profile, "python", "dependencies", "3.12")
        self.own_site = os.path.join(self.tmp, "user_site")
        self.qgis_site = os.path.join(self.tmp, "qgis", "site-packages")
        for d in (self.foreign, self.own_site, self.qgis_site):
            os.makedirs(d)
        patcher = mock.patch.object(
            importer, "_qgis_profile_dir", return_value=os.path.normcase(self.profile)
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _with_sys_path(self, *paths):
        # Only these folders, so a real brdr installation does not interfere.
        patcher = mock.patch.object(sys, "path", list(paths))
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_detects_other_plugin_folder_but_not_own_or_qgis_folders(self):
        self.assertTrue(importer._is_foreign_package_dir(self.foreign))
        self.assertFalse(importer._is_foreign_package_dir(self.own_site))
        self.assertFalse(importer._is_foreign_package_dir(self.qgis_site))
        # brdrQ's own plugin folder (with libs and deps) is never foreign.
        for own in importer._own_dirs():
            self.assertFalse(importer._is_foreign_package_dir(own))

    def test_pip_does_not_see_other_plugin_folder(self):
        env = {"PYTHONPATH": os.pathsep.join([self.foreign, self.qgis_site])}
        self.assertEqual(importer._pip_env(env)["PYTHONPATH"], self.qgis_site)
        only_foreign = importer._pip_env({"PYTHONPATH": self.foreign})
        self.assertNotIn("PYTHONPATH", only_foreign)

    def test_in_process_pip_does_not_see_other_plugin_folder(self):
        self._with_sys_path(self.foreign, self.qgis_site)
        with importer._without_foreign_package_dirs():
            self.assertNotIn(self.foreign, sys.path)
            self.assertIn(self.qgis_site, sys.path)
        self.assertIn(self.foreign, sys.path)

    def test_numpy_pin_comes_from_qgis_not_from_other_plugin(self):
        _fake_distribution(self.foreign, "brdrqfakenumpy", "9.0.0")
        _fake_distribution(self.qgis_site, "brdrqfakenumpy", "1.0.0")
        self._with_sys_path(self.foreign, self.qgis_site)
        self.assertEqual(
            importer._qgis_distribution_version("brdrqfakenumpy"), "1.0.0"
        )

    def test_install_incomplete_when_requirement_only_in_other_plugin_folder(self):
        requires = ["brdrqfakegeo~=1.1", 'brdrqfakeplot~=3.0; extra == "viz"']
        _fake_distribution(self.own_site, "brdr", importer.brdr_version, requires)
        _fake_distribution(self.foreign, "brdrqfakegeo", "1.1.4")
        self._with_sys_path(self.own_site, self.foreign)
        reason = importer._brdr_install_incomplete()
        self.assertIsNotNone(reason)
        self.assertIn("brdrqfakegeo", reason)

        # Once pip installed it in brdrQ's own location, all is fine; the
        # optional extra is not needed.
        _fake_distribution(self.own_site, "brdrqfakegeo", "1.1.2")
        self.assertIsNone(importer._brdr_install_incomplete())

    def test_install_incomplete_when_qgis_version_too_old(self):
        # As pyogrio: QGIS 3.38 has 0.9, brdr 0.18 needs ~=0.12, and only the
        # other plugin's folder has a suitable version.
        requires = ["brdrqfakeogr~=0.12"]
        _fake_distribution(self.own_site, "brdr", importer.brdr_version, requires)
        _fake_distribution(self.foreign, "brdrqfakeogr", "0.13.0")
        _fake_distribution(self.qgis_site, "brdrqfakeogr", "0.9.0")
        self._with_sys_path(self.own_site, self.foreign, self.qgis_site)
        reason = importer._brdr_install_incomplete()
        self.assertIsNotNone(reason)
        self.assertIn("0.9.0", reason)

        _fake_distribution(self.own_site, "brdrqfakeogr", "0.13.0")
        self.assertIsNone(importer._brdr_install_incomplete())

    def test_platform_marker_that_does_not_apply_is_ignored(self):
        requires = ["brdrqfakewasm~=1.0; sys_platform == 'emscripten'"]
        _fake_distribution(self.own_site, "brdr", importer.brdr_version, requires)
        self._with_sys_path(self.own_site)
        self.assertIsNone(importer._brdr_install_incomplete())

    def test_install_incomplete_when_brdr_only_in_other_plugin_folder(self):
        _fake_distribution(self.foreign, "brdr", importer.brdr_version)
        _fake_distribution(self.own_site, "brdr", "0.0.1")
        self._with_sys_path(self.foreign, self.own_site)
        self.assertIsNotNone(importer._brdr_install_incomplete())


if __name__ == "__main__":
    unittest.main()
