"""Local JSON catalogs. No translation service or network access."""
import json
from pathlib import Path

LANGUAGES = {
    'en': 'English', 'zh': '中文（普通话）', 'hi': 'हिन्दी', 'es': 'Español',
    'ar': 'العربية', 'fr': 'Français', 'bn': 'বাংলা', 'pt': 'Português',
    'id': 'Bahasa Indonesia', 'ur': 'اردو', 'ru': 'Русский', 'de': 'Deutsch',
    'ja': '日本語', 'pcm': 'Naijá (Nigerian Pidgin)', 'arz': 'العربية المصرية',
    'mr': 'मराठी', 'vi': 'Tiếng Việt', 'te': 'తెలుగు', 'sw': 'Kiswahili', 'ha': 'Hausa',
}
RTL = {'ar', 'arz', 'ur'}
_language = 'en'
_catalog = {}


def set_language(code):
    global _language, _catalog
    _language = code if code in LANGUAGES else 'en'
    path = Path(__file__).parent / 'locales' / f'{_language}.json'
    _catalog = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def language():
    return _language


def tr(source, **values):
    return _catalog.get(source, source).format(**values)


def text(widget, source, **values):
    widget.setProperty('translation_source', source)
    widget.setProperty('translation_values', values)
    widget.setText(tr(source, **values))


def translate_tree(root):
    from PySide6.QtCore import QObject, Qt
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QLabel, QAbstractButton, QLineEdit, QPlainTextEdit, QTabWidget, QTableWidget
    root.setLayoutDirection(Qt.LayoutDirection.RightToLeft if _language in RTL else Qt.LayoutDirection.LeftToRight)
    for widget in [root] + root.findChildren(QObject):
        if isinstance(widget, (QLabel, QAbstractButton, QAction)):
            source = widget.property('translation_source')
            if source is None and widget.text() in _catalog:
                source = widget.text()
                widget.setProperty('translation_source', source)
            if source is not None:
                widget.setText(tr(source, **(widget.property('translation_values') or {})))
        if isinstance(widget, (QLineEdit, QPlainTextEdit)):
            source = widget.property('translation_placeholder') or widget.placeholderText()
            widget.setProperty('translation_placeholder', source)
            widget.setPlaceholderText(tr(source))
        if isinstance(widget, QTabWidget):
            sources = widget.property('translation_tabs') or [widget.tabText(i) for i in range(widget.count())]
            widget.setProperty('translation_tabs', sources)
            for i, source in enumerate(sources):
                widget.setTabText(i, tr(source))
        if isinstance(widget, QTableWidget):
            for i in range(widget.columnCount()):
                item = widget.horizontalHeaderItem(i)
                if item:
                    source = item.data(Qt.ItemDataRole.UserRole) or item.text()
                    item.setData(Qt.ItemDataRole.UserRole, source)
                    item.setText(tr(source))
