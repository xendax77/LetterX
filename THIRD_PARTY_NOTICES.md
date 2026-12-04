# Third-party components

LetterX source is licensed under MIT. Dependency licenses remain independent.

- Python: Python Software Foundation license. https://www.python.org/psf/license/
- Qt / PySide6 / Shiboken: upstream open-source licenses, including LGPLv3;
  see the license texts shipped in `licenses/`, package metadata and
  https://doc.qt.io/qtforpython-6/licenses.html .
  Source: https://code.qt.io/cgit/pyside/pyside-setup.git/ and https://code.qt.io/ .
- PyInstaller bootloader: GPL with the upstream distribution exception;
  https://pyinstaller.org/en/stable/license.html .

Builds use a directory distribution with separate Qt shared libraries.
`tools/build.py` copies installed dependency license files into the distribution.
The GitHub workflow builds unsigned development artifacts, not signed releases.
