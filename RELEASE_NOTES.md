LetterX 0.2.1 adds an About dialog in the Help menu and tray menu.

- Author: Alexander Töpfer.
- Optional PayPal donation link for xendax@web.de; opens the browser with no fixed amount.
- Copyable PayPal address and GitHub project link.
- About UI translated into all 20 interface languages.

Included from 0.2.0:

- English by default; 20 selectable interface languages with instant switching.
- Right-to-left interface layout for Arabic, Egyptian Arabic and Urdu.
- Editable Cyrillic profiles, umlaut input and a visual letter picker.
- Manual update checking and optional checks at startup.
- Platform-specific ZIP downloads verified against the GitHub asset SHA-256 digest.
- Portable updates: extract the ZIP, quit the old instance, then launch the new version.

Windows system-wide input is implemented. macOS and Linux packages currently
provide the test editor and profile management only. Language catalogs are
initial translations and need native-speaker review. Technical diagnostics
may remain in English; native file dialogs follow the operating system.

Packages are unsigned. No automatic installation or replacement of a running app.
User settings are stored outside the app directory unless portable.flag is enabled.
