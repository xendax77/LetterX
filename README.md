# LetterX

Type Latin letters and get Cyrillic text. LetterX is an independent, open-source desktop transliteration utility built with Python and PySide6.

[Website](https://xendax77.github.io/LetterX/) · [Downloads](https://github.com/xendax77/LetterX/releases) · [Contributing](CONTRIBUTING.md) · [Release notes](RELEASE_NOTES.md)

The website lives in [`docs/`](docs/README.md) and is published with GitHub Pages from this repository. Application downloads remain attached to GitHub Releases.

## Features

- System-wide live transliteration on Windows, with a tray indicator and configurable global shortcut.
- Ten editable Cyrillic profiles, JSON import/export, and a visual letter picker.
- Multiple spellings per letter, longest-match rules, automatic capitalization, and umlaut input (`ä`, `ö`, `ü`).
- English interface by default; 20 selectable interface languages with instant switching.
- Optional startup at login, always initially paused.
- GitHub release checking and verified portable update downloads.
- Shared source code and native builds for Windows, macOS and Linux.

## Platform support

| Feature | Windows 10/11 | macOS | Linux |
| --- | --- | --- | --- |
| Test editor, profiles, settings, translations, updates | Implemented | Implemented | Implemented |
| System-wide input and global shortcut | Implemented | Not yet implemented | Not yet implemented |
| Tray/menu icon | Implemented | Qt integration | Depends on desktop |
| Startup at login | HKCU Run | LaunchAgent | XDG Autostart |

Windows is the primary tested platform. macOS and Linux need separate native input adapters; Wayland cannot be supported by a generic global keyboard hook alone. Passing the build tests does not establish system-wide input support on those platforms.

## Download and use

Download the ZIP for your operating system and architecture from **Releases**. Extract the entire archive and run `LetterX.exe` on Windows, `LetterX.app` on macOS, or `LetterX` on Linux. Keep the accompanying libraries and files together. Python and .NET do not need to be installed on the target machine. Packages are currently unsigned.

1. Choose a transliteration profile. Russian is initially selected.
2. Test rules in **Try it**. This editor works independently of global activation.
3. On Windows, click **Activate** or press **Ctrl+Shift+Alt**. The tray icon turns green.
4. In a normal text editor, type `Privet, ya tut` to get `Привет, я тут`.
5. Use **Letters & rules** to edit mappings. The **…** button opens the Cyrillic letter picker.
6. Use **Save profile & settings** to apply rule and shortcut changes.

Choose the interface language under **Settings → Interface language**. The language changes immediately and is saved independently; unsaved rule edits are preserved. The 20 initial languages are English, Mandarin Chinese, Hindi, Spanish, Standard Arabic, French, Bengali, Portuguese, Indonesian, Urdu, Russian, German, Japanese, Nigerian Pidgin, Egyptian Arabic, Marathi, Vietnamese, Telugu, Swahili and Hausa. The selection follows total first- and second-language speakers in the [2026 Ethnologue table reproduced here](https://en.wikipedia.org/wiki/List_of_languages_by_total_number_of_speakers). These are initial translations awaiting native-speaker review. Technical diagnostics may remain in English; native file dialogs follow the operating system.

Closing the window hides it in the tray when available. Choose **Quit** in the tray menu to exit completely. Without a tray, closing the window exits. Switching profiles pauses global input. Unsaved profile drafts survive profile switching but not app exit. A shortcut such as **Ctrl+Shift+F9** can avoid conflicts with operating-system modifier shortcuts.

## About and support

Open **Help → About LetterX** (also available from the tray menu) for the version,
author **Alexander Töpfer**, license and project link. **Donate via PayPal** opens
PayPal in your browser for `xendax@web.de`, with an amount chosen by the donor.
You can also copy the PayPal address. Opening the About dialog does not contact
PayPal or initiate a payment. The recipient address must be confirmed on the
owner's PayPal account; payment processing is handled entirely by PayPal.

## Updates

The **Updates** tab checks the latest public stable release of `xendax77/LetterX`. Checking at startup is optional and disabled by default. Checks send a normal HTTPS request to GitHub; profiles and typed text are never sent.

When a newer version is available, choose **Download update** and a destination. LetterX selects the matching OS/architecture ZIP and verifies its size and SHA-256 digest from GitHub release metadata before replacing the destination file. Failed downloads are discarded. The digest checks download integrity; it is not an independent code-signing certificate.

Extract the downloaded ZIP into a new folder, quit the old instance via its tray menu, and start the new version. **No automatic installation, code execution or replacement of a running application occurs.** Normal user settings carry over. If using `portable.flag`, copy your `.letterx-data` directory into the new portable folder. When moving the application, switch autostart off and on to update its executable path.

A repository without a published release displays a clear message. Unsupported platform assets are not downloaded. Future stable updates require publishing a GitHub Release, not just pushing commits.

## Profiles and configuration

Bundled profiles: Russian, Ukrainian, Belarusian, Bulgarian, Macedonian, Serbian, Kazakh, Kyrgyz, Tajik and Mongolian. These are customizable starter conventions, not certified romanization standards. Alphabet coverage is tested; linguistic review by native speakers is still needed. Other Cyrillic languages can be added as profile files.

Longer matches take priority: `shch` → `щ` before `sh` → `ш`. Multiple inputs may share one output: `ya` and `ja` → `я`. Capitalization is automatic: `Ya` and `YA` → `Я`. Umlaut mappings can be added freely, for example `ä` → `я`, `ü` → `ю`; they are not added to your existing mappings automatically.

While composing globally, output is updated immediately (`s` → `с`, then `h` → `ш`). Backspace undoes one Latin keystroke (`ш` → `с` → empty). After a composition boundary, Backspace behaves normally in the target application.

Bundled source profiles are in `letterx/layouts/`. Portable builds also load their adjacent `layouts/` directory. User overrides take priority and live in the configuration folder, opened from Settings:

- Windows: `%APPDATA%/LetterX`
- macOS: `~/Library/Application Support/LetterX`
- Linux: `$XDG_CONFIG_HOME/letterx` or `~/.config/letterx`

A blank `portable.flag` beside the executable opts into writable `.letterx-data/` storage there. For macOS, user data outside the application bundle is recommended. External text-editor changes are loaded on the next launch. Invalid profiles are reported and skipped.

```json
{
  "id": "my-profile",
  "name": "My profile",
  "alphabet": "яж",
  "rules": {"ja": "я", "ya": "я", "zh": "ж"}
}
```

Rule keys accept lowercase `a–z`, `ä`, `ö`, `ü`, apostrophe, backtick and tilde. Outputs are Cyrillic letters in U+0400–U+052F. The optional `alphabet` declares required coverage. The letter picker shows the profile alphabet or all supported lowercase letters; uppercase input is handled automatically. Multiple-letter outputs can still be entered manually.

## Windows input limitations

- Uses native low-level hooks and Unicode `SendInput`, without the clipboard. Games, terminals, custom editors, and elevated applications may behave differently.
- No keystroke logging. Only the current composition (up to 128 Latin characters) is held briefly in memory.
- Mouse actions, navigation keys, shortcuts, focus changes, and pauses longer than eight seconds end composition. Target applications' automatic cursor changes and autocorrection are not reliably detected.
- Native password Edit controls are skipped. Browser/custom password fields are not reliably detectable: **pause LetterX before entering passwords**.
- No administrator rights are requested. Windows may block injection into elevated applications. A reported injection failure pauses LetterX. Hooks silently removed by Windows are not yet automatically restored.

## Development and builds

Python 3.11+ is required; the CI uses Python 3.12.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[build]"
.venv\Scripts\python -m letterx
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\python tools/build.py --release
```

On macOS/Linux use `.venv/bin/python`. Build on each target operating system and architecture. Versioned Windows output is `dist/0.2.1/LetterX/LetterX.exe`; ZIP and checksum files are beside the directory. Test a packaged app with `--self-test`.

GitHub Actions tests and builds all three OS packages. A matching version tag triggers publication after all builds pass. Linux binaries depend on the build system ABI; they are not universal across all distributions. The optional Inno Setup template is `packaging/windows.iss`; compile it after a non-versioned build. Installer compilation, signing and macOS notarization are not yet part of CI.

The core is in `letterx/core.py`, UI in `letterx/app.py`, translations in `letterx/locales/`, updates in `letterx/updater.py`, and OS integrations in `letterx/platforms/`. See [CONTRIBUTING.md](CONTRIBUTING.md) for translation and release instructions.

## License

MIT for LetterX. Dependencies retain their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). LetterX does not reuse Letter Zu source code or assets.
