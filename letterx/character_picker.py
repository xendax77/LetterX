"""Browse the Cyrillic letters supported by the rule validator."""
import unicodedata
from .i18n import tr, translate_tree, text

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QListView, QVBoxLayout)


def supported_letters():
    return [chr(code) for code in range(0x0400, 0x0530)
            if chr(code).isalpha() and chr(code) == chr(code).lower()]


class CharacterPicker(QDialog):
    def __init__(self, alphabet, current='', parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('Choose a Cyrillic letter'))
        self.resize(540, 480)
        self.setMinimumSize(420, 380)
        self.character = None
        self.preferred = current
        supported = set(supported_letters())
        self.alphabet = list(dict.fromkeys(c.lower() for c in alphabet if c.lower() in supported))
        layout = QVBoxLayout(self)
        hint = QLabel('Select a letter to replace this rule output. Capitalization is automatic.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.scope = QComboBox()
        self.scope.addItems([tr('Profile alphabet'), tr('All supported Cyrillic letters')])
        if not self.alphabet or (current and current not in self.alphabet):
            self.scope.setCurrentIndex(1)
        layout.addWidget(self.scope)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search: letter, Unicode name or U+0436')
        layout.addWidget(self.search)
        self.letters = QListWidget()
        self.letters.setViewMode(QListView.ViewMode.IconMode)
        self.letters.setResizeMode(QListView.ResizeMode.Adjust)
        self.letters.setMovement(QListView.Movement.Static)
        self.letters.setGridSize(QSize(54, 48))
        self.letters.setStyleSheet('QListWidget { background: white; font-size: 25px; }')
        layout.addWidget(self.letters, 1)
        self.detail = QLabel('')
        self.detail.setWordWrap(True)
        layout.addWidget(self.detail)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText('Apply')
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Cancel')
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.scope.currentIndexChanged.connect(self.refresh)
        self.search.textChanged.connect(self.refresh)
        self.letters.currentItemChanged.connect(self.select_letter)
        self.letters.itemDoubleClicked.connect(lambda _: self.accept())
        self.refresh()
        translate_tree(self)
        self.letters.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.search.setLayoutDirection(Qt.LayoutDirection.LeftToRight)

    def refresh(self, *_):
        preferred = self.character or self.preferred
        self.letters.clear()
        self.select_letter(None)
        query = self.search.text().strip().casefold()
        letters = self.alphabet if self.scope.currentIndex() == 0 else supported_letters()
        for character in letters:
            description = f'{character} · {unicodedata.name(character)} · U+{ord(character):04X}'
            if query not in description.casefold():
                continue
            item = QListWidgetItem(character)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setToolTip(description)
            self.letters.addItem(item)
            if character == preferred:
                self.letters.setCurrentItem(item)
        if not self.letters.count():
            text(self.detail, 'No matching letters.')

    def select_letter(self, item, *_):
        self.character = item.text() if item else None
        if item:
            text(self.detail, '{message}', message=item.toolTip())
        else:
            text(self.detail, 'Select a letter.')
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(item is not None)

    def accept(self):
        if self.character:
            super().accept()
