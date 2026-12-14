import contextlib
import glob
import importlib
import importlib.machinery
import importlib.metadata
import importlib.util
import io
import json
import os
import platform
import queue
import re
import shutil
import site
# subprocess runs the local Python interpreter to probe it and to pip-install brdr
import subprocess  # nosec B404
import sys
import sysconfig
import tempfile
import threading
import time

try:  # shipped with pip and QGIS; only the install check needs it
    from packaging.requirements import InvalidRequirement, Requirement
except ImportError:  # pragma: no cover
    InvalidRequirement = ValueError
    Requirement = None

from .qt_compat import (
    dialog_exec,
    qmessagebox_ok_button,
    qmessagebox_warning_icon,
    qt_application_modal,
)

# helper function to find embedded python
# path in windows. Based on
# https://github.com/qgis/QGIS/issues/45646


brdr_version = "0.19.0"
BRDR_GITHUB_ARCHIVE_URL = (
    "https://github.com/OnroerendErfgoed/brdr/archive/refs/tags/"
    f"{brdr_version}.zip"
)
BRDR_RESTART_REQUIRED_FLAG = "_brdrq_brdr_restart_required"

# Install target for dependencies:
# False: only missing or too old packages; Windows: the user site,
#        macOS/Linux: the plugin's deps folder. Fallback: the libs folder.
# True: brdr with all its dependencies, into the plugin's libs folder.
INSTALL_DEPENDENCIES_IN_PLUGIN_DIR = False
# pip is stopped when it shows no new output for this long (a stalled
# download), or when installing one package takes longer than this in total.
# The user can also cancel from the progress dialog at any moment.
PIP_IDLE_TIMEOUT_SECONDS = 600
PIP_INSTALL_TIMEOUT_SECONDS = 1800


class _PipInstallAborted(RuntimeError):
    """pip was stopped by a time limit or by the user."""


class _PipInstallTimeout(_PipInstallAborted):
    """Raised when pip does not finish within the configured time limits."""


class _PipInstallCancelled(_PipInstallAborted):
    """Raised when the user cancels the installation."""


class _InstallProgress:
    """Modal busy dialog shown while pip runs, so QGIS does not look frozen."""

    def __init__(self):
        self.dialog = None
        self.package = ""
        self._app = None

    def show(self, package):
        self.package = package
        if self.dialog is None:
            try:
                from qgis.PyQt.QtWidgets import QApplication, QProgressDialog
            except ImportError:
                return
            self._app = QApplication.instance()
            if self._app is None:
                return
            dialog = QProgressDialog()
            dialog.setWindowTitle("brdrQ: installing Python packages")
            dialog.setRange(0, 0)  # busy indicator: pip reports no percentage
            dialog.setMinimumDuration(0)
            dialog.setAutoClose(False)
            dialog.setAutoReset(False)
            dialog.setCancelButtonText("Cancel")
            dialog.setWindowModality(qt_application_modal())
            dialog.setMinimumWidth(520)
            self.dialog = dialog
        self.update("Starting pip...")
        self.dialog.show()
        self.process_events()

    def update(self, status):
        if self.dialog is None:
            return
        if len(status) > 100:
            status = status[:97] + "..."
        self.dialog.setLabelText(
            f"brdrQ is installing the Python packages it needs: {self.package}\n\n"
            "This happens only once (and after an update of brdrQ) and can take "
            "several minutes, depending on the internet connection.\n\n"
            f"{status}"
        )

    def process_events(self):
        if self._app is not None:
            self._app.processEvents()

    def cancelled(self):
        return self.dialog is not None and self.dialog.wasCanceled()

    def close(self):
        if self.dialog is not None:
            self.dialog.close()
            self.dialog.deleteLater()
            self.dialog = None
            self.process_events()


_PROGRESS = _InstallProgress()


def find_python():
    if sys.platform == "win32":
        for path in sys.path:
            assumed_path = os.path.join(path, "python.exe")
            if os.path.isfile(assumed_path):
                print(f"assumed path: {assumed_path}")
                return assumed_path
        raise Exception("Python executable not found")

    # QGIS launchers on macOS and Linux can be reported as sys.executable.
    # Find a runnable Python with a compatible ABI; pip installs packages
    # into the plugin's libs directory on these platforms.
    # The result is a "pip launcher" (see _pip_command): an interpreter path,
    # a command prefix that runs pip from a wheel, or IN_PROCESS_PIP.
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    candidates = _python_candidates(version)

    runtime_probe = (
        "import importlib.util, json, platform, sys, sysconfig; "
        "print(json.dumps({"
        "'version': [sys.version_info.major, sys.version_info.minor], "
        "'implementation': sys.implementation.name, "
        "'cache_tag': sys.implementation.cache_tag, "
        "'soabi': sysconfig.get_config_var('SOABI'), "
        "'platform': sysconfig.get_platform(), "
        "'machine': platform.machine(), "
        "'pip': importlib.util.find_spec('pip') is not None}))"
    )
    qgis_runtime = _runtime_info()
    pip_wheel = _bundled_pip_wheel()

    compatible = []
    fallback = []
    checked = []
    probe_deadline = time.monotonic() + 20
    for candidate in candidates:
        remaining_time = probe_deadline - time.monotonic()
        if remaining_time <= 0:
            checked.append("(search stopped after its 20-second time limit)")
            break
        try:
            # No shell; candidate is a Python interpreter found on this machine.
            result = subprocess.check_output(  # nosec B603
                [candidate, "-c", runtime_probe],
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=remaining_time,
            )
            candidate_runtime = json.loads(result)
        except subprocess.TimeoutExpired:
            checked.append(f"{candidate}: timed out")
            continue
        except (OSError, subprocess.CalledProcessError, ValueError) as exc:
            checked.append(f"{candidate}: not runnable ({type(exc).__name__})")
            continue

        has_pip = candidate_runtime.pop("pip", False)
        if has_pip:
            launcher = candidate
        elif pip_wheel:
            # Python without pip (common in app bundles): run pip from the
            # wheel that ships with QGIS' own ensurepip module.
            launcher = [candidate, os.path.join(pip_wheel, "pip")]
        else:
            checked.append(f"{candidate}: Python {candidate_runtime.get('version')}, no pip")
            continue

        if candidate_runtime == qgis_runtime:
            compatible.append((not has_pip, launcher))
        elif (
            candidate_runtime.get("version") == qgis_runtime["version"]
            and candidate_runtime.get("machine") == qgis_runtime["machine"]
        ):
            # Prefer an ABI/platform match, but retain same-version Pythons as
            # a fallback in case QGIS has no separately runnable interpreter.
            fallback.append((not has_pip, launcher))
        else:
            checked.append(
                f"{candidate}: Python {candidate_runtime.get('version')} "
                f"({candidate_runtime.get('machine')}), QGIS uses {version} "
                f"({qgis_runtime['machine']})"
            )

    # Interpreters with their own pip first (sort is stable).
    if compatible:
        return sorted(compatible, key=lambda c: c[0])[0][1]
    if fallback:
        print(
            "Warning: no Python interpreter matching the QGIS ABI/platform "
            "was found; using a same-version Python. Native packages "
            "installed by pip may not be compatible with QGIS."
        )
        return sorted(fallback, key=lambda c: c[0])[0][1]

    # Last resort: run pip inside the QGIS Python process itself. This always
    # matches the QGIS ABI, but blocks QGIS while pip runs.
    if _in_process_pip_available(pip_wheel):
        print("No separate Python interpreter found; running pip inside QGIS.")
        return IN_PROCESS_PIP

    error = (
        f"No Python {version} interpreter with pip was found.\n"
        f"sys.executable: {sys.executable}\n"
        f"sys.prefix: {sys.prefix}\n"
        "Checked:\n  " + ("\n  ".join(checked) or "(no candidates found)")
    )
    raise RuntimeError(error)


IN_PROCESS_PIP = "<pip inside QGIS>"
_PYTHON_NAME = re.compile(r"^python3(\.\d+)?$")


def _runtime_info():
    return {
        "version": [sys.version_info.major, sys.version_info.minor],
        "implementation": sys.implementation.name,
        "cache_tag": sys.implementation.cache_tag,
        "soabi": sysconfig.get_config_var("SOABI"),
        "platform": sysconfig.get_platform(),
        "machine": platform.machine(),
    }


def _python_candidates(version):
    """Executable files that may be a Python interpreter, best guesses first."""
    names = (f"python{version}", "python3", "python")
    prefixes = [
        sys.prefix,
        sys.exec_prefix,
        getattr(sys, "base_prefix", None),
        getattr(sys, "base_exec_prefix", None),
        sysconfig.get_config_var("BINDIR"),
        os.path.dirname(sys.executable or ""),
    ]
    directories = []
    for prefix in prefixes:
        if prefix:
            directories.extend([prefix, os.path.join(prefix, "bin")])

    candidates = [os.path.join(d, n) for d in directories for n in names]
    candidates.insert(0, getattr(sys, "_base_executable", None))
    if _PYTHON_NAME.match(os.path.basename(sys.executable or "")):
        candidates.insert(0, sys.executable)

    # macOS: the interpreter is somewhere inside the QGIS.app bundle
    # (e.g. Contents/MacOS/bin or Contents/Frameworks/Python.framework/...).
    bundle = _macos_bundle_contents()
    if bundle:
        candidates.extend(_find_pythons_in(bundle, version))

    candidates.extend([shutil.which(f"python{version}"), shutil.which("python3")])
    if sys.platform == "darwin":
        # QGIS started from Finder gets a minimal PATH without these.
        candidates.extend(
            [
                f"/Library/Frameworks/Python.framework/Versions/{version}/bin/python{version}",
                f"/opt/homebrew/bin/python{version}",
                f"/usr/local/bin/python{version}",
            ]
        )

    result = []
    for candidate in dict.fromkeys(c for c in candidates if c):
        # Never execute the QGIS application binary itself: it could launch
        # another GUI instance instead of interpreting the -c argument.
        name = os.path.basename(candidate)
        if not (_PYTHON_NAME.match(name) or name == "python"):
            continue
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            result.append(candidate)
    return result


def _macos_bundle_contents():
    if sys.platform != "darwin":
        return None
    for path in (sys.executable, sys.prefix):
        path = os.path.realpath(path or "")
        marker = ".app" + os.sep + "Contents"
        index = path.find(marker)
        if index != -1:
            return path[: index + len(marker)]
    return None


def _find_pythons_in(root, version, max_depth=6):
    skip = {"site-packages", "lib-dynload", "include", "share", "qml",
            "translations", "plugins", "Headers", "_CodeSignature"}
    found = []
    root_depth = root.rstrip(os.sep).count(os.sep)
    for directory, subdirs, files in os.walk(root):
        if directory.count(os.sep) - root_depth >= max_depth:
            subdirs[:] = []
        subdirs[:] = [d for d in subdirs if d not in skip and not d.startswith("lib")]
        for name in files:
            if _PYTHON_NAME.match(name):
                found.append(os.path.join(directory, name))
    # The exact version name (python3.12) before the generic python3.
    found.sort(key=lambda p: os.path.basename(p) != f"python{version}")
    return found


def _bundled_pip_wheel():
    """The pip wheel bundled with QGIS' ensurepip module, if there is one."""
    try:
        import ensurepip
    except ImportError:
        return None
    bundled = os.path.join(os.path.dirname(ensurepip.__file__), "_bundled")
    wheels = sorted(glob.glob(os.path.join(bundled, "pip-*.whl")))
    return wheels[-1] if wheels else None


def _in_process_pip_available(pip_wheel):
    if importlib.util.find_spec("pip") is not None:
        return True
    if pip_wheel:
        sys.path.append(pip_wheel)
        importlib.invalidate_caches()
        return importlib.util.find_spec("pip") is not None
    return False


def _pip_command(python_exe):
    if isinstance(python_exe, (list, tuple)):
        return list(python_exe)
    return [python_exe, "-m", "pip"]


def _run_pip_in_process(args):
    from pip._internal.cli.main import main as pip_main

    output = io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        try:
            returncode = pip_main(args)
        except SystemExit as exc:
            returncode = exc.code if isinstance(exc.code, int) else 1
    return returncode or 0, output.getvalue()


LIBS_DIR = os.path.join(os.path.dirname(__file__), "libs")


def _prepend_to_sys_path(directory):
    if directory in sys.path:
        sys.path.remove(directory)
    sys.path.insert(0, directory)


def pipinstall_in_libs(python_exe, package):
    # Make the local directory available even if it was already on sys.path.
    _prepend_to_sys_path(LIBS_DIR)
    _run_pip_install(python_exe, package, target_dir=LIBS_DIR)
    _remove_duplicates_of_qgis_packages(LIBS_DIR)


def _remove_duplicates_of_qgis_packages(target_dir):
    """pip --target always installs every dependency, also those QGIS already
    has (numpy, pandas, ...). Remove the copies of the exact same version, so
    they do not shadow the QGIS packages; other versions are kept, because the
    QGIS one does not satisfy brdr."""
    try:
        installed = list(importlib.metadata.distributions(path=[target_dir]))
    except Exception:
        return
    for distribution in installed:
        name = distribution.metadata["Name"]
        if not name or _qgis_distribution_version(name) != distribution.version:
            continue
        files = distribution.files or []
        directories = set()
        for file in files:
            path = os.path.abspath(str(distribution.locate_file(file)))
            if not path.startswith(os.path.abspath(target_dir) + os.sep):
                continue
            with contextlib.suppress(OSError):
                os.remove(path)
            directories.add(os.path.dirname(path))
        # Remove the emptied folders, deepest first.
        for directory in sorted(directories, key=len, reverse=True):
            while directory.startswith(os.path.abspath(target_dir) + os.sep):
                try:
                    os.rmdir(directory)
                except OSError:
                    break
                directory = os.path.dirname(directory)
        print(f"Removed {name} {distribution.version} from libs: QGIS has it.")
    importlib.invalidate_caches()


# User base for the dependencies on macOS/Linux: pip installs here with
# --user, so it reuses every package QGIS already has in a suitable version
# and installs only what is missing or too old. Packages outside this folder
# are never removed or changed.
DEPS_USERBASE = os.path.join(os.path.dirname(__file__), "deps")

# Packages QGIS itself (GDAL, processing, ...) is compiled against: brdrQ
# never installs another version of these, so they cannot shadow the QGIS one.
PROTECTED_PACKAGES = ("numpy",)


def _normalized_path(path):
    return os.path.normcase(os.path.abspath(str(path)))


def _is_within(path, root):
    return path == root or path.startswith(root.rstrip("\\/") + os.sep)


def _own_dirs():
    """brdrQ's own folders: the plugin (with libs and deps)."""
    return tuple(
        _normalized_path(d)
        for d in (os.path.dirname(os.path.abspath(__file__)), LIBS_DIR, DEPS_USERBASE)
    )


def _qgis_profile_dir():
    """The QGIS profile folder. An installed brdrQ lives in
    <profile>/python/plugins/<plugin>, which is reliable in every QGIS
    context; QgsApplication is the fallback (e.g. a development checkout)."""
    plugin_dir = os.path.dirname(os.path.abspath(__file__))
    plugins_dir = os.path.dirname(plugin_dir)
    python_dir = os.path.dirname(plugins_dir)
    if (
        os.path.basename(plugins_dir).lower() == "plugins"
        and os.path.basename(python_dir).lower() == "python"
    ):
        return _normalized_path(os.path.dirname(python_dir))
    try:
        from qgis.core import QgsApplication

        profile_dir = QgsApplication.qgisSettingsDirPath()
    except Exception:
        return None
    return _normalized_path(profile_dir) if profile_dir else None


def _is_foreign_package_dir(path, profile_dir=None):
    """A package folder of another plugin: inside the QGIS profile folder, but
    not one of brdrQ's own folders. For example the dependencies folder of
    the qpip plugin, which it puts in front of sys.path and in PYTHONPATH.

    brdrQ must neither reuse nor skip packages that only exist there: they
    disappear as soon as that plugin stops loading them, and they can be
    another version than the one brdrQ needs."""
    if not path:
        return False
    profile_dir = profile_dir or _qgis_profile_dir()
    if not profile_dir:
        return False
    path = _normalized_path(path)
    if not _is_within(path, profile_dir):
        return False
    return not any(_is_within(path, own) for own in _own_dirs())


def _clean_sys_path():
    """sys.path without the package folders of other plugins."""
    profile_dir = _qgis_profile_dir()
    return [p for p in sys.path if not _is_foreign_package_dir(p, profile_dir)]


def _pip_env(env=None):
    """Environment for a pip subprocess without the package folders of other
    plugins in PYTHONPATH, so pip installs what brdr needs in brdrQ's own
    location instead of treating copies in those folders as installed."""
    env = dict(env if env is not None else os.environ)
    pythonpath = env.get("PYTHONPATH")
    if pythonpath:
        profile_dir = _qgis_profile_dir()
        kept = [
            p
            for p in pythonpath.split(os.pathsep)
            if p and not _is_foreign_package_dir(p, profile_dir)
        ]
        if kept:
            env["PYTHONPATH"] = os.pathsep.join(kept)
        else:
            env.pop("PYTHONPATH", None)
    return env


@contextlib.contextmanager
def _without_foreign_package_dirs():
    """Hide the package folders of other plugins from pip running in-process."""
    saved = list(sys.path)
    sys.path[:] = _clean_sys_path()
    importlib.invalidate_caches()
    try:
        yield
    finally:
        sys.path[:] = saved
        importlib.invalidate_caches()


def _qgis_distribution_version(name):
    """Version of a package QGIS provides (not one installed by brdrQ, nor
    one in the package folder of another plugin)."""
    own_dirs = _own_dirs()
    with contextlib.suppress(Exception):
        distributions = importlib.metadata.distributions(
            name=name, path=_clean_sys_path()
        )
        for distribution in distributions:
            location = _normalized_path(distribution.locate_file(""))
            if not location.startswith(own_dirs):
                return distribution.version
    return None


def _requirement_satisfied(requirement, path):
    """None when `requirement` (a Requires-Dist line) is met by the first
    distribution on `path`, or it does not apply here (an optional extra, or
    an environment marker that does not match); otherwise the reason."""
    if Requirement is None:
        name = re.split(r"[<>=!~\[;( ]", requirement.strip(), maxsplit=1)[0]
        if ";" in requirement and "extra" in requirement.split(";", 1)[1]:
            return None
        found = next(iter(importlib.metadata.distributions(name=name, path=path)), None)
        return None if found is not None else f"{name} is missing"
    try:
        parsed = Requirement(requirement)
    except InvalidRequirement:
        return None
    if parsed.marker is not None and not parsed.marker.evaluate({"extra": ""}):
        return None  # optional extra (e.g. brdr[viz]) or another platform
    found = next(
        iter(importlib.metadata.distributions(name=parsed.name, path=path)), None
    )
    if found is None:
        return f"{parsed.name} is missing"
    if not parsed.specifier.contains(found.version, prereleases=True):
        return f"{parsed.name} {found.version} does not meet {parsed.specifier}"
    return None


def _brdr_install_incomplete():
    """Why the brdr installation depends on the package folder of another
    plugin, or None when brdr and its direct requirements are met without
    those folders (by brdrQ's own installation and the QGIS environment)."""
    importlib.invalidate_caches()
    clean_path = _clean_sys_path()
    distribution = next(
        (
            d
            for d in importlib.metadata.distributions(name="brdr", path=clean_path)
            if d.version == brdr_version
        ),
        None,
    )
    if distribution is None:
        return f"brdr {brdr_version} is only found in another plugin's folder"
    for requirement in distribution.requires or []:
        problem = _requirement_satisfied(requirement, clean_path)
        if problem:
            return (
                f"{problem} outside another plugin's folder (brdr needs "
                f"{requirement.split(';')[0].strip()})"
            )
    return None


def _log_other_brdr_copies():
    """Mention copies of brdr in the package folders of other plugins: brdrQ
    does not use them, but they explain a different version elsewhere."""
    profile_dir = _qgis_profile_dir()
    foreign = [p for p in sys.path if _is_foreign_package_dir(p, profile_dir)]
    if not foreign:
        return
    copies = [
        f"brdr {d.version} in {d.locate_file('')}"
        for d in importlib.metadata.distributions(name="brdr", path=foreign)
    ]
    if not copies:
        return
    message = (
        "brdrQ uses its own brdr installation and ignores: "
        + "; ".join(copies)
        + ". This copy belongs to another plugin (for example qpip)."
    )
    print(message)
    with contextlib.suppress(Exception):
        from qgis.core import Qgis, QgsMessageLog

        QgsMessageLog.logMessage(message, "brdrQ", Qgis.MessageLevel.Info)


def _protected_constraints(package):
    """pip constraints pinning PROTECTED_PACKAGES to the versions QGIS uses."""
    requested = re.split(r"[<>=!~\[; ]", package, maxsplit=1)[0].lower()
    pins = {}
    for name in PROTECTED_PACKAGES:
        version = _qgis_distribution_version(name)
        if version and name != requested:
            pins[name] = version
    return pins


def _deps_env(site_dir):
    """Environment for pip: --user installs into DEPS_USERBASE, and pip sees
    the packages of the QGIS environment as installed, so they are reused."""
    env = dict(os.environ)
    env.pop("PYTHONNOUSERSITE", None)
    env["PYTHONUSERBASE"] = DEPS_USERBASE
    own = os.path.normcase(os.path.abspath(site_dir))
    qgis_package_dirs = [
        path
        for path in sys.path
        if path
        and os.path.basename(path.rstrip("/\\")) in ("site-packages", "dist-packages")
        and os.path.normcase(os.path.abspath(path)) != own
        and not _is_foreign_package_dir(path)
        and os.path.isdir(path)
    ]
    # brdrQ's own packages first: pip then updates those in place.
    paths = [site_dir, *qgis_package_dirs]
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(dict.fromkeys(paths))
    return env


def _deps_site_dir(python_exe):
    """The user site-packages folder python_exe uses with DEPS_USERBASE, or
    None if that interpreter cannot do --user installs (e.g. a venv)."""
    interpreter = python_exe[0] if isinstance(python_exe, (list, tuple)) else python_exe
    env = dict(os.environ, PYTHONUSERBASE=DEPS_USERBASE)
    env.pop("PYTHONNOUSERSITE", None)
    probe = (
        "import json, site, sys; print(json.dumps([site.ENABLE_USER_SITE, "
        "site.getusersitepackages(), sys.prefix != sys.base_prefix]))"
    )
    try:
        # No shell; interpreter and probe are set by brdrQ, not by user input.
        output = subprocess.check_output(  # nosec B603
            [interpreter, "-c", probe],
            env=env,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=30,
        )
        enabled, site_dir, in_venv = json.loads(output)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    if not enabled or in_venv:
        return None
    return site_dir


def _deps_site_dirs_on_disk():
    """site-packages folders in DEPS_USERBASE for this Python version."""
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    markers = (
        f"python{version}",
        f"Python{sys.version_info.major}{sys.version_info.minor}",
        os.path.join("lib", "python", "site-packages"),  # macOS framework
    )
    found = []
    if os.path.isdir(DEPS_USERBASE):
        for directory, subdirs, _ in os.walk(DEPS_USERBASE):
            if os.path.basename(directory) == "site-packages":
                subdirs[:] = []
                if any(marker in directory for marker in markers):
                    found.append(directory)
            elif directory.count(os.sep) - DEPS_USERBASE.count(os.sep) >= 3:
                subdirs[:] = []
    return found


def pipinstall_in_deps(python_exe, package):
    """Install only what the QGIS environment does not already provide."""
    site_dir = None
    if python_exe != IN_PROCESS_PIP:
        site_dir = _deps_site_dir(python_exe)
    if site_dir is None:
        # No --user install possible: fall back to a full install in libs.
        print("User-base install not possible; installing into the libs folder.")
        pipinstall_in_libs(python_exe, package)
        return
    _prepend_to_sys_path(site_dir)
    env = _deps_env(site_dir)
    try:
        _run_pip_install(python_exe, package, user=True, env=env)
    except _PipInstallAborted:
        raise
    except RuntimeError as exc:
        if "externally-managed-environment" not in str(exc):
            raise
        # PEP 668 (e.g. Debian/Ubuntu system Python) protects the system
        # site-packages; this install goes into brdrQ's own deps folder and
        # leaves those untouched, so it may continue.
        _run_pip_install(
            python_exe,
            package,
            user=True,
            env=env,
            extra_args=["--break-system-packages"],
        )


def _run_pip_install(
    python_exe, package, target_dir=None, user=False, env=None, extra_args=()
):
    """Install without cached wheels and include actionable pip errors."""
    args = [
        "install",
        "--disable-pip-version-check",
        "--no-cache-dir",
        "--upgrade",
        *extra_args,
    ]
    if user:
        args.append("--user")
    if target_dir:
        args.extend(["--target", target_dir])

    pins = _protected_constraints(package)
    constraints_path = None
    if pins:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".txt", prefix="brdrq_constraints_", delete=False
        ) as constraints:
            constraints.write(
                "".join(f"{name}=={version}\n" for name, version in pins.items())
            )
            constraints_path = constraints.name
        args.extend(["--constraint", constraints_path])
    args.append(package)

    _PROGRESS.show(package)
    try:
        if python_exe == IN_PROCESS_PIP:
            _PROGRESS.update(
                "pip runs inside QGIS: QGIS does not respond until it has finished."
            )
            _PROGRESS.process_events()
            with _without_foreign_package_dirs():
                returncode, output = _run_pip_in_process(args)
            command_text = "pip " + " ".join(args)
        else:
            command = _pip_command(python_exe) + args
            returncode, output = _run_pip_subprocess(
                command, package, env=_pip_env(env)
            )
            command_text = " ".join(command)
    finally:
        if constraints_path:
            with contextlib.suppress(OSError):
                os.remove(constraints_path)

    if returncode:
        hint = ""
        if pins and "ResolutionImpossible" in output:
            used = ", ".join(f"{name} {version}" for name, version in pins.items())
            hint = (
                f"{package} needs other versions of packages that QGIS itself "
                f"depends on ({used}). brdrQ does not replace these, because "
                "that can break QGIS. Use a QGIS version with newer packages.\n\n"
            )
        raise RuntimeError(
            f"{hint}pip failed to install {package} (exit code {returncode}).\n"
            f"Command: {command_text}\n"
            f"{output.strip() or 'No details returned by pip.'}"
        )
    if output.strip():
        print(output.strip())
    _INSTALLED_DISTRIBUTIONS.update(_installed_distributions(output))
    # A sys.path directory (e.g. the user site) that did not exist at an
    # earlier import attempt is cached as "no finder": forget those entries so
    # the freshly installed packages can be imported in this session.
    importlib.invalidate_caches()


# Distributions pip installed in this QGIS session (normalized names).
_INSTALLED_DISTRIBUTIONS = set()


def _normalize_distribution_name(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def _installed_distributions(pip_output):
    """Names from pip's 'Successfully installed a-1.0 b_c-2.0' line."""
    names = set()
    for line in pip_output.splitlines():
        if line.startswith("Successfully installed "):
            for item in line[len("Successfully installed "):].split():
                names.add(_normalize_distribution_name(item.rsplit("-", 1)[0]))
    return names


def _stale_loaded_modules():
    """Modules that are loaded in this session from another location than the
    version pip has just installed (e.g. QGIS' shapely 2.0 while brdr needs the
    newer shapely now in the user site). They are only replaced by a restart."""
    if not _INSTALLED_DISTRIBUTIONS:
        return []
    importlib.invalidate_caches()
    try:
        import_names = importlib.metadata.packages_distributions()
    except Exception:
        return []
    stale = []
    for import_name, distributions in import_names.items():
        module = sys.modules.get(import_name)
        loaded_file = getattr(module, "__file__", None)
        if not loaded_file or not any(
            _normalize_distribution_name(d) in _INSTALLED_DISTRIBUTIONS
            for d in distributions
        ):
            continue
        # PathFinder searches sys.path itself, ignoring the loaded module.
        spec = importlib.machinery.PathFinder.find_spec(import_name)
        if spec is None or not spec.origin:
            continue
        def same(a, b):
            return os.path.normcase(os.path.realpath(a)) == os.path.normcase(
                os.path.realpath(b)
            )
        if not same(spec.origin, loaded_file):
            stale.append(import_name)
    return sorted(stale)


def _run_pip_subprocess(command, package, env=None):
    """Run pip while keeping QGIS responsive and showing pip's progress.

    Returns (returncode, output). Raises _PipInstallCancelled or
    _PipInstallTimeout (after stopping pip) when the user cancels, when pip
    shows no progress for PIP_IDLE_TIMEOUT_SECONDS, or when it runs longer
    than PIP_INSTALL_TIMEOUT_SECONDS.
    """
    # Unbuffered, so pip's lines arrive while it works instead of at the end.
    env = dict(env or os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    extra = {}
    if sys.platform == "win32":
        # QGIS has no console: don't flash a console window for pip.
        extra["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    # No shell; command is the pip install command built by brdrQ.
    process = subprocess.Popen(  # nosec B603
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        **extra,
    )

    lines = queue.Queue()

    def read_output():
        for line in process.stdout:
            lines.put(line.rstrip())
        lines.put(None)

    threading.Thread(target=read_output, daemon=True).start()

    output = []
    started = last_output = time.monotonic()
    reading = True
    while reading or process.poll() is None:
        try:
            while True:
                line = lines.get_nowait()
                if line is None:
                    reading = False
                    break
                if line.strip():
                    output.append(line)
                    last_output = time.monotonic()
                    _PROGRESS.update(line.strip())
        except queue.Empty:
            pass

        now = time.monotonic()
        error = None
        if _PROGRESS.cancelled():
            error = _PipInstallCancelled(
                f"The installation of {package} was cancelled. brdrQ stays "
                "disabled until its packages are installed: restart QGIS to "
                "install them."
            )
        elif now - last_output > PIP_IDLE_TIMEOUT_SECONDS:
            error = _PipInstallTimeout(
                f"pip stopped installing {package}: no progress for "
                f"{PIP_IDLE_TIMEOUT_SECONDS // 60} minutes. Check the internet "
                "connection, restart QGIS and try again."
            )
        elif now - started > PIP_INSTALL_TIMEOUT_SECONDS:
            error = _PipInstallTimeout(
                f"Installing {package} took longer than "
                f"{PIP_INSTALL_TIMEOUT_SECONDS // 60} minutes and was stopped. "
                "Check the internet connection, restart QGIS and try again."
            )
        if error is not None:
            process.kill()
            process.wait()
            if output:
                tail = "\n".join(output[-30:])
                error.args = (f"{error.args[0]}\n\npip output:\n{tail}",)
            raise error

        _PROGRESS.process_events()
        time.sleep(0.05)

    return process.returncode, "\n".join(output)


def pipinstall_by_subprocess(python_exe, package):
    # The QGIS Python environment itself is never changed, on any platform.
    if INSTALL_DEPENDENCIES_IN_PLUGIN_DIR:
        pipinstall_in_libs(python_exe, package)
    elif sys.platform == "win32":
        pipinstall_in_user_site(python_exe, package)
    else:
        pipinstall_in_deps(python_exe, package)


def pipinstall_in_user_site(python_exe, package):
    """Windows: the user's own site-packages (%APPDATA%\\Python\\PythonXY),
    where earlier brdrQ versions also ended up without admin rights. It is
    outside the plugin folder, so it survives plugin updates and its loaded
    DLLs do not block them. pip reuses the QGIS packages that are good enough
    and never changes those. The plugin's libs folder is the fallback."""
    try:
        _run_pip_install(python_exe, package, user=True)
        return
    except _PipInstallAborted:
        raise
    except RuntimeError as exc:
        user_site_error = str(exc)
    print("Install in the user site failed; installing into the libs folder.")
    try:
        pipinstall_in_libs(python_exe, package)
    except _PipInstallAborted:
        raise
    except RuntimeError as exc:
        raise RuntimeError(
            f"Could not install '{package}' in the user site, nor in the "
            f"brdrQ plugin folder.\n\n{user_site_error}\n\n{exc}"
        ) from exc


def install_brdr(python_exe, restart_required, previous_version=None):
    if "brdr" in sys.modules:
        del sys.modules["brdr"]
        print("brdr removed from sys_module")
    try:
        pipinstall_by_subprocess(python_exe, "brdr==" + brdr_version)
    except _PipInstallAborted:
        raise
    except RuntimeError as pypi_error:
        print(
            f"Could not install brdr {brdr_version} from PyPI; "
            "trying the matching public GitHub tag."
        )
        try:
            pipinstall_by_subprocess(python_exe, BRDR_GITHUB_ARCHIVE_URL)
        except _PipInstallAborted:
            raise
        except RuntimeError as github_error:
            raise RuntimeError(
                f"Could not install brdr {brdr_version} from PyPI or its "
                f"GitHub release archive.\n\nPyPI error:\n{pypi_error}"
                f"\n\nGitHub error:\n{github_error}"
            ) from github_error
    sys.modules.pop("brdr", None)
    import brdr

    # brdr/__init__.py is re-found on sys.path, so this is the version QGIS
    # will also load after a restart. If it is not the new one, an older brdr
    # earlier on sys.path shadows the installation: a restart would only lead
    # to the same install and restart request again.
    print(f"reloaded version of brdr: {brdr.__version__} ({brdr.__file__})")
    if brdr.__version__ != brdr_version:
        raise RuntimeError(
            f"brdr {brdr_version} was installed, but Python still loads "
            f"brdr {brdr.__version__} from:\n{os.path.dirname(brdr.__file__)}\n"
            "Remove that older brdr folder (or run 'pip uninstall brdr' with "
            "the Python of QGIS) and restart QGIS."
        )
    reason = _brdr_install_incomplete()
    if reason:
        # Checked after every install, so a repair can never repeat itself
        # at each QGIS start.
        raise RuntimeError(
            f"brdr {brdr_version} was installed, but {reason}.\n"
            "Install brdr manually with the Python of QGIS (see the brdrQ "
            "Q&A, 'Installation problems') and restart QGIS."
        )
    stale = _stale_loaded_modules()
    if stale:
        print(
            "Older versions still loaded in this session, restart required: "
            + ", ".join(stale)
        )
        restart_required = True
    if restart_required:
        setattr(sys, BRDR_RESTART_REQUIRED_FLAG, True)
    _PROGRESS.close()
    show_new_brdr_dialog(
        restart_required=restart_required, previous_version=previous_version
    )
    return restart_required


def install_package(python_exe, package):
    print(f"Module {package} not found. Installing from PyPi.")
    pipinstall_by_subprocess(python_exe, package)


def import_modules():
    try:
        return _import_modules()
    finally:
        # Also when an installation failed: the error dialog comes next.
        _PROGRESS.close()


def _import_modules():
    # Keep the plugin disabled even if QGIS reloads brdrQ after the install.
    # This marker is cleared naturally when QGIS starts a fresh Python process.
    if getattr(sys, BRDR_RESTART_REQUIRED_FLAG, False):
        return True

    _prepend_to_sys_path(site.getusersitepackages())
    # Packages installed into the plugin's deps (or fallback libs) folder
    # must also be found after a restart; otherwise every QGIS start installs
    # them again. deps is added last, so it comes first on sys.path.
    if os.path.isdir(LIBS_DIR):
        _prepend_to_sys_path(LIBS_DIR)
    for site_dir in _deps_site_dirs_on_disk():
        _prepend_to_sys_path(site_dir)
    python_exe = None

    def get_python_executable():
        nonlocal python_exe
        if python_exe is None:
            python_exe = find_python()
        return python_exe

    try:
        from shapely import Polygon, from_wkt, to_wkt, unary_union, make_valid
        from shapely.geometry import shape
    except ImportError:
        install_package(get_python_executable(), "shapely")

    try:
        import pyogrio
    except ImportError:
        install_package(get_python_executable(), "pyogrio")

    try:
        import geopandas
    except ImportError:
        install_package(get_python_executable(), "geopandas")

    try:
        import matplotlib
    except ImportError:
        install_package(get_python_executable(), "matplotlib")

    brdr_was_loaded = any(
        module_name == "brdr" or module_name.startswith("brdr.")
        for module_name in sys.modules
    )
    try:
        import brdr

        # Re-reads brdr/__init__.py from disk. Raises ModuleNotFoundError when
        # the files of a loaded brdr are gone (e.g. libs/ removed by a plugin
        # update), which is handled as a missing brdr.
        importlib.reload(brdr)
    except ModuleNotFoundError as exc:
        if exc.name != "brdr":
            raise
        # A missing package can be loaded immediately only when this process
        # has no cached brdr modules from an earlier installation.
        restart_required = install_brdr(
            get_python_executable(), restart_required=brdr_was_loaded
        )
    else:
        if brdr.__version__ != brdr_version:
            # Upgrade: older submodules/references can still be live in this
            # Python process, so keep the tools disabled until QGIS restarts.
            restart_required = install_brdr(
                get_python_executable(),
                restart_required=True,
                previous_version=brdr.__version__,
            )
        else:
            reason = _brdr_install_incomplete()
            if reason:
                # E.g. installed while another plugin (qpip) offered its own
                # copies to pip: repair, so brdrQ no longer depends on them.
                print(f"Repairing the brdr installation: {reason}.")
                restart_required = install_brdr(
                    get_python_executable(), restart_required=True
                )
            else:
                restart_required = False

    _log_other_brdr_copies()
    return restart_required


def show_new_brdr_dialog(restart_required=True, previous_version=None):
    from qgis.PyQt.QtWidgets import QMessageBox

    msg = QMessageBox()
    msg.setIcon(qmessagebox_warning_icon())
    msg.setWindowTitle("brdrQ dependency updated")
    if restart_required:
        version_text = f"Required brdr version: <b>{brdr_version}</b> (installed)."
        if previous_version:
            version_text = (
                f"Previous brdr version: <b>{previous_version}</b><br>"
                + version_text
            )
        msg.setText(
            "<b>brdrQ has installed the brdr version it needs.</b> The brdrQ "
            "tools are disabled for this QGIS session, because older versions "
            "of brdr or of the packages it needs are still loaded."
        )
        msg.setInformativeText(
            f"{version_text}<br><br>"
            "Close and reopen QGIS to use brdrQ with the installed version.<br><br>"
            "Your QGIS project and data were not changed by this update."
        )
    else:
        msg.setWindowTitle("brdr installed")
        msg.setText(
            f"brdr {brdr_version} has been installed. brdrQ will now finish loading."
        )
        msg.setInformativeText(
            "The brdrQ tools are available in this QGIS session."
        )
    msg.setStandardButtons(qmessagebox_ok_button())
    dialog_exec(msg)
