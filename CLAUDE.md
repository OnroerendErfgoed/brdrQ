# CLAUDE.md

Guidance for coding agents (and humans) working on brdrQ, the QGIS plugin around the
[brdr](https://github.com/OnroerendErfgoed/brdr) library.

## Layout

- `plugin/brdrq/`: the plugin (this is what gets packaged).
  - `brdrq_plugin.py`: menu, toolbar, plugin lifecycle.
  - `brdrq_provider.py`: Processing provider; registers the bulk algorithms.
  - `brdrq_algorithm_autocorrectborders.py`, `brdrq_algorithm_autoupdateborders.py` (GRB Updater),
    `brdrq_algorithm_common.py`: Processing algorithms and shared code.
  - `brdrq_dockwidget_featurealigner.py` (+ `.ui`), `brdrq_dockwidget_aligner.py`: the FeatureAligner dock.
  - `brdrq_reference_registry.py`: stable keys and frozen indexes of the reference sources. `LEGACY_KEYS` is the stored-index
    contract of models/settings: never insert, remove or reorder; new sources are appended via `register_source`.
  - `brdrq_reference_sources_tab.py` (+ `brdrq_reference_widget.py`): the Reference sources tab of the Settings window and the
    dialog widget of the `ENUM_REFERENCE` parameter (filters the dialog list only, the Processing enum stays full and positional).
  - `brdrq_utils.py`: shared helpers (reference options, layer creation, CORRECTION layer, settings).
  - `brdrq_module_importer.py`: installs brdr and its dependencies (pinned brdr version lives here).
  - `qt_compat.py`: helpers for code that differs between QGIS 3 (Qt5) and QGIS 4 (Qt6).
  - `metadata.txt`: plugin metadata (version, QGIS min/max version).
  - `pb_tool.cfg`: `python_files` is the list of files that go into the plugin zip. **A new module must be
    added there**, otherwise it is missing from the released plugin (CI also lints only these files).
  - `i18n/`: translations (`brdrQ_nl`, `brdrQ_en`).
  - `test/`: pytest tests (they need PyQGIS, see below).
- `.claude/skills/brdrq-usage/SKILL.md`: agent skill for QGIS users who work with brdrQ (brdrQ vs brdr, tool choice,
  CRS, output fields). Keep it in line with the docs when tools or output fields change; the brdr skills
  (`brdr-usage`, `brdr-mcp-ops`) live in the brdr repository.
- `docs/`: documentation site built with [great-docs](https://posit-dev.github.io/great-docs/) (docs-only, no API reference), English with a Dutch copy in `docs/nl/`.
  Configuration, navbar and theme in `docs/great-docs.yml`, styling in `docs/static/`. Build locally as described in `docs/README.md`
  (needs Quarto >= 1.9.18 and a venv outside the QGIS Python). `docs/_site/` and `docs/_quarto/` are generated: do not commit them.
  A new page goes into `site_root.pages` and the navbar of `great-docs.yml`; every English page needs a Dutch page with the same file name (language switcher).
- `CHANGES.md`: changelog.
- `experimental/`, `workshop/`, `poc_mfe/`, `dev/`: not part of the plugin; leave them alone unless asked.

## Branches and pull requests

- Work on a feature branch from `development`; open the PR against `development`.
  Agent branches are named `agent/<issue-nr>-<short-slug>`.
- Maintainers merge `release/x.y.z` into `main`; releases are published from `main`.
- `Closes #<nr>` in a PR body only closes the issue when the PR lands on `main`; issues fixed on
  `development` are closed by hand by the maintainer.
- One issue per PR; keep PRs small. Put the test commands and their output in the PR description, and say
  explicitly when a change still needs a manual check in QGIS (e.g. dock widget or dialog behaviour).
- Write commits, PRs, issues, code comments and docs in English (docs also have a Dutch copy in `docs/nl/`).

## Running tests

The tests import `qgis` and `processing`, so they must run with a QGIS Python interpreter; plain Python
venvs do not work. Run them from the repository root.

- **Windows, QGIS 3**: use the `python-qgis.bat` launcher of a QGIS install, which sets up the environment:

  ```powershell
  & "C:\Program Files\QGIS 3.xx\bin\python-qgis.bat" -m pytest -q -p no:cacheprovider plugin/brdrq/test/test_utils.py
  ```

  or `.\run-tests.ps1 [-Tests <files>] [-QgisRoot "C:\Program Files\QGIS 3.xx"]` (all tests by default).
  Calling `bin\python.exe` directly fails outside an OSGeo4W shell.
- **Windows, QGIS 4 (Qt6)**: `.\run-tests-qgis4.ps1 -QgisPython "C:\Program Files\QGIS 4.x\bin\python.exe" -Mode batch`
  (smoke set by default, `-Suite all` for everything).
- **Smoke set** (what CI runs): `test_init.py`, `test_toolbar.py`, `test_utils.py`,
  `test_brdrqdockwidgetfeaturealigner.py`, `test_module_importer.py`, `test_correction_layer.py`, `test_copygeometries.py`, `test_config.py`,
  `test_help.py`, `test_reference_registry.py`, `test_reference_sources.py`, `test_reference_widget.py`.
  Takes about 1-2 minutes.
- **Full suite** (`plugin/brdrq/test`): several minutes. `test_autocorrectborders.py`,
  `test_autoupdateborders.py` and `test_brdrq_e2e.py` download reference data (GRB, OSM) and need network.
- brdr must be importable by the QGIS interpreter. Do not `pip install` into a QGIS Python or the user site
  of a developer machine without asking: it changes their real QGIS environment.
- Prefer tests that run headless: pure functions in `brdrq_utils.py`/`brdrq_algorithm_common.py`, or
  `processing.run("brdrqprovider:...")` with memory/GeoJSON layers (see `test_autocorrectborders.py`).
  Put fast tests that need no network in the smoke files (e.g. `test_utils.py`) so CI runs them.

## CI (`.github/workflows/`)

All workflows run on every pull request (any target branch) and on pushes to `main`:

- `qgis-ci.yml`: the smoke set inside the `qgis/qgis:3.44` and `pyqgis4-checker` (QGIS 4) Docker images,
  with the brdr version pinned in the workflow (keep it equal to `brdrq_module_importer.py`).
- `qgis-network-tests.yml`: `test_autocorrectborders.py`, `test_autoupdateborders.py` and `test_brdrq_e2e.py` (they download
  GRB/OSM data) in the same two images, as a separate job so flaky external services do not block merges (do not make it a
  required check). Runs on pull requests touching `plugin/brdrq/**`, weekly (Monday) and on `workflow_dispatch` (only available
  once the workflow is on the default branch). Failed tests are rerun up to 3 times (`pytest-rerunfailures`, installed in the
  container only); tests already skip on network errors (`run_processing_or_skip` in `test/utilities.py`). Keep the brdr
  version equal to `qgis-ci.yml`.
- `pyqgis4-checker.yml`: Qt5 -> Qt6 / QGIS 4 compatibility check of `plugin/brdrq`.
- `publish.yml`: builds the docs with great-docs on pull requests that touch `docs/` (no deploy), deploys to the `gh-pages` branch
  (GitHub Pages) on push to `main`, and attaches the built site as a zip to a published GitHub release.
- `security-quality.yml`: Bandit and Flake8 (`--select=E7,E9,F63,F7,F82`) on the packaged files, the same
  kind of checks as the QGIS plugin repository. Locally: `bandit <files>` and
  `flake8 --select=E7,E9,F63,F7,F82 <files>` from `plugin/brdrq`.

## Code conventions

- Support QGIS 3 (>= 3.36) and QGIS 4 with one code base. Use scoped enums
  (`Qgis.MessageLevel.Warning`, `QMessageBox.Icon.Warning`, ...) and `qgis.PyQt` imports; put real
  Qt5/Qt6 differences in `qt_compat.py`. The pyqgis4 checker must stay clean.
- brdr is Qt-agnostic: convert Qt values (QDate, QVariant, ...) to plain Python before passing them to brdr.
- Processing algorithms: raise `QgsProcessingException` with a clear message for user errors, report
  progress and check `feedback.isCanceled()` in long loops, and keep parameter names stable (they are
  stored in models and settings). New parameters get a default that keeps the current behaviour.
- Do not change enum option order of existing parameters (indexes are stored in models/settings).
- Keep user-facing text short and in English; update the docs (EN and `docs/nl/`) when behaviour or
  parameters change.

## CHANGES.md

Add one bullet per user-visible change to the section of the upcoming version at the top
(`# vX.Y.Z`; create it if the top section is an already released version). Describe the change for the user,
start with `Fixed:` for bug fixes, mention the tool (`FeatureAligner:`, `Autocorrectborders:`, ...), and
end with the issue number(s): `[#123]`.
