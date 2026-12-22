# brdrQ documentation

The documentation site is built with [great-docs](https://posit-dev.github.io/great-docs/)
(Posit), as a docs-only site (no Python API reference). English pages are in this
folder, the Dutch copy is in `nl/`. Configuration, navigation and theme settings are in
`great-docs.yml`; the Onroerend Erfgoed styling is in `static/custom.scss`.

## Build locally

You need Python 3.12 and [Quarto](https://quarto.org/docs/download/) >= 1.9.18. Use a
separate virtual environment (not a QGIS Python):

```powershell
py -3.12 -m venv C:\path\outside\repo\brdrq-docs
C:\path\outside\repo\brdrq-docs\Scripts\pip install -r docs/requirements.txt
cd <repository root>
C:\path\outside\repo\brdrq-docs\Scripts\great-docs build --no-execute
```

The site is written to `docs/_site/` (open `docs/_site/index.html`); `great-docs build --watch`
serves it and rebuilds on changes. `docs/_quarto/` and `docs/_site/` are generated: do not
commit them.

## Notes

- A new page must be added to `site_root.pages` and to the navbar in `great-docs.yml`.
- Files that are only referenced from a shortcode (the `video` mp4 files, fonts) must be listed
  under `site_root.files`.
- The language switcher (`static/lang-switcher.html`) links `/x.html` with `/nl/x.html`, so a
  page needs a Dutch counterpart with the same file name.
- CI: `.github/workflows/publish.yml` builds the site on pull requests, deploys it to
  GitHub Pages on push to `main` and attaches it as a zip to a published release.
