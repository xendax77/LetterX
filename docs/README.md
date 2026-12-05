# LetterX website

Public URL: https://xendax77.github.io/LetterX/

This buildless website is maintained alongside the application in this repository.
GitHub Pages publishes only `docs/` through `.github/workflows/pages.yml`.
Pushes to `main` that change website files trigger deployment; the workflow can
also be started manually. Website-only changes do not rebuild desktop packages.

## Local preview

From the repository root:

```sh
python -m http.server 8080 --bind 127.0.0.1 --directory docs
```

Open http://127.0.0.1:8080 . Assets use relative paths so the site also works under
the `/LetterX/` GitHub Pages prefix. Fonts, scripts, artwork and screenshots are local.
The interactive demo runs in the browser without an external API.

## Downloads and maintenance

Download links point directly to public, versioned GitHub Release assets and their
SHA-256 checksums. Do not copy application ZIPs into this folder. When publishing
a new version, update the download URLs, version labels and size in `index.html`.
`rules.js` contains the Russian rules for the browser demo.

The previous `LetterX-Website` repository is retained as a private backup. Make
future website changes here. Its former GitHub Pages URL is no longer active.

The website is covered by the repository's MIT license.
