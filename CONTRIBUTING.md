# Contributing

Use Python 3.11+ (the build matrix uses 3.12):

```
python -m venv .venv
# Activate the virtual environment for your shell.
python -m pip install -e ".[build]"
python -m unittest discover -s tests -v
python -m letterx
```

Translations live in `letterx/locales/<language>.json`. English strings are
the keys. Keep placeholders such as `{version}`, `{error}` and `{percent}`
unchanged. Please review translations in the app, particularly line wrapping
and non-Latin scripts. Native-speaker corrections are welcome.

The 20-language starting set follows total first- and second-language speakers
in the 2026 Ethnologue table reproduced at
https://en.wikipedia.org/wiki/List_of_languages_by_total_number_of_speakers .
This is a fixed product selection, not a live ranking; languages and dialects
may be grouped differently by other sources.

Transliteration profiles are independent of the interface language. Add JSON
files under `letterx/layouts/`. Define an alphabet and at least one reachable
rule for each letter. Validate linguistic choices with speakers of that language.

## Releasing

1. Update `letterx/__init__.py`, `pyproject.toml`, `packaging/windows.iss`, and release notes.
2. Run tests and `python tools/build.py --release`; smoke-test the packaged app with `--self-test`.
3. Push a version tag matching `v<version>` to the repository.
4. GitHub Actions tests and builds all three OS packages, then publishes a release.

Only successful builds are published. Release ZIP filenames must follow
`LetterX-<version>-<windows|macos|linux>-<x64|arm64>.zip`. The updater queries
the latest public stable GitHub release and requires the asset's SHA-256 digest.
It does not run downloaded code or replace the active installation.
