#

`brdrQ`: a QGIS-processing plugin for aligning thematic borders to reference borders. (for QGIS
v3.36 or higher)

<!-- badges: start -->

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.11395472.svg)](https://doi.org/10.5281/zenodo.11395472)

<!-- badges: end -->

Quick links:

- [Documentation](https://onroerenderfgoed.github.io/brdrQ/)
- [Installation](#installation)
- [Issues, questions, comments and contributions](#comments-and-contributions)

## Description

`brdrQ` is a QGIS-processing plugin that aligns features (polygons) to reference borders: It searches for overlap
relevance between thematic borders and reference borders,
and creates a resulting border based on the overlapping areas that are relevant.
The algorithm can make (one or more) 'predictions' so the user can compare and choose the right aligned geometry.

The purpose of this plugin is to automatically adjust thematic boundaries (polygons) on a reference layer (polygons)
based on a 'relevant distance'. This parameter is used in the algorithm to determine where the boundaries are
effectively adjusted to the reference layer, or where the original boundary is preserved. Thus, the adjustment of the
boundaries of resulting geometries and original geometries is at most as large as the 'relevant distance'

Full documentation is available at <https://onroerenderfgoed.github.io/brdrQ/>.

## Installation

### Requirements

- QGIS 3.36 or newer. QGIS 4 is supported as well.
- Internet access at the first start, to install the Python library `brdr`, and for the reference sources that brdrQ
  downloads on the fly (GRB, ADPF, OSM, cadastral parcels).
- Windows, macOS or Linux. brdrQ is mainly tested on Windows; macOS and Linux are supported but less extensively
  tested.

### Install the plugin

1. In QGIS, open `Plugins` → `Manage and Install Plugins...`, search for **brdrQ** and click `Install Plugin`.

   <img src="docs/figures/plugin_list.png" width="50%" />

2. At its first start, brdrQ installs the Python library [`brdr`](https://github.com/OnroerendErfgoed/brdr) (the
   calculation engine, brdrQ 1.2.0 uses brdr 0.20.0) and the packages it needs. It tries PyPI first; if that exact
   `brdr` version is not available there, it tries the matching public GitHub tag. A progress window shows what is
   being installed; you can cancel it at any time.
3. When the installation is done, brdrQ asks you to **restart QGIS**. The brdrQ tools stay disabled until you do.

The same happens after a plugin update that needs a newer `brdr`.

brdrQ never changes the Python environment of QGIS itself, and needs no administrator rights:

- **Windows**: packages are installed in your user folder for Python packages (`%APPDATA%\Python\PythonXY`), or in the
  `libs` folder of the plugin when that is not possible.
- **macOS and Linux**: packages are installed in the `deps` folder of the plugin.

pip reuses the packages QGIS already provides and only installs what is missing or too old. A virtual environment is
no longer needed.

### Installation problems

No internet, a company proxy or a managed PC can block the installation. See
[Installation problems](https://onroerenderfgoed.github.io/brdrQ/qa.html#installation-problems) for the solutions,
including a manual installation of `brdr`. Step-by-step instructions for new users are in
[Getting started](https://onroerenderfgoed.github.io/brdrQ/getting-started.html).

## The brdrQ - PLUGIN

The brdrQ-plugin adds a toolbar, a toolmenu (vector) & a brdrQ processing provider (processing toolbox) with several
tools. You can find a link to the docs of each tool/script below.

### brdrQ Tool Menu (vector)

<img src="docs/figures/toolmenu.png" width="50%" />

### brdrQ Toolbar

<img src="docs/figures/toolbar.png" width="50%" />

### brdrQ Processing provider

<img src="docs/figures/installation-step-3b.png" width="50%" />

### Tools/Scripts

- A custom tool (feature-by-feature):
    - **FeatureAligner (predictor)**: Custom tool to align feature-by-feature based on
      predictions [link to documentation](docs/featurealigner.md)
- a processing algorithm script (bulk):
    - **AutoCorrectBorders**:Processing algorithm to align polygons based on a specific relevant
      distance [link to documentation](docs/autocorrectborders.md)
    - **AutoUpdateBorders (GRB Updater)**: Processing algorithm to update/align features based on the actual situation of the GRB (Flanders - Belgium) [link to documentation](docs/autoupdateborders.md)
- Plugin version information: overview of the version of brdr and brdrQ

(Also note that these processing algorithms can also be used inside the QGIS Model Designer to 'chain' processes)

## Use with an AI agent

You can let an AI agent such as Claude Code help you align borders. The `brdr` project ships a Claude Code plugin
(skills and MCP server, see [brdr issue #409](https://github.com/OnroerendErfgoed/brdr/issues/409) and the
[brdr Claude Code page](https://onroerenderfgoed.github.io/brdr/claude-code.html), which may not be online yet), and
brdrQ has its own skill in [`.claude/skills/brdrq-usage`](.claude/skills/brdrq-usage/SKILL.md). The agent works with
`brdr` in its own `uvx` environment and never installs packages into the QGIS Python. See
[Use with an AI agent](docs/ai-agent.qmd).

## Motivation & citation

The plugin uses `brdr`, a python-package to align thematic borders to reference borders.

- For more information about the conceptual method/algorithm consult:
  <https://github.com/OnroerendErfgoed/brdr>.

## Development

### QGIS 3 and QGIS 4

brdrQ runs on QGIS 3 (Qt5) and QGIS 4 (Qt6). Always import Qt through `qgis.PyQt`, and use the wrappers in
`plugin/brdrq/qt_compat.py` for API differences (for example Qt enums and map-layer filter enums).

### brdr

brdrQ requires one exact `brdr` version, set in `brdr_version` in `plugin/brdrq/brdrq_module_importer.py`. At startup
the plugin checks the loaded `brdr`: when it is missing or has another version, it installs that exact version from
PyPI, then tries the matching public GitHub tag if the PyPI install fails (see [Installation](#installation)).

To test brdrQ with a non-released (development) version of `brdr`, install it in the user site of the QGIS Python,
for example from the **OSGeo4W Shell** on Windows:

```
python -m pip install --user C:\path\to\brdr
```

This installs `brdr` in your user folder (for example `C:\Users\x\AppData\Roaming\Python\Python312\site-packages`).
The `__version__` of that development version must be equal to `brdr_version`; otherwise brdrQ replaces it with the
released version at the next start. To develop against a new `brdr` version, change `brdr_version` as well.

## Comments and contributions

We would love to hear from you and your experiences with
`brdrQ` or its sister project [`brdr`](https://github.com/OnroerendErfgoed/brdr/).
The [discussions forum](https://github.com/OnroerendErfgoed/brdr/discussions/) is the place to be when:

- You have any questions on using `brdrQ` or `brdr` or their
  applicability to your use cases
- Want to share your experiences with the library
- Have any suggestions for improvements or feature requests

If you have discovered a bug in the `brdrQ` library you can report it here:

<https://github.com/OnroerendErfgoed/brdrQ/issues>

We try to keep the list of issues as clean as possible. If
you're unsure whether something is a bug, or whether the bug is in `brdrQ`
or `brdr`, we encourage you to go through the [discussions forum](https://github.com/OnroerendErfgoed/brdr/discussions)
first.

## Acknowledgement

This software was created by [Athumi](https://athumi.be/en/), the Flemish data utility company,
and [Flanders Heritage Agency](https://www.onroerenderfgoed.be/flanders-heritage-agency).

![https://athumi.be/en/](docs/figures/athumi_logo-250x84.png)
![https://www.onroerenderfgoed.be/flanders-heritage-agency](docs/figures/Vlaanderen_is_erfgoed-250x97.png)
