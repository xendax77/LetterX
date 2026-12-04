"""Application information and an optional external PayPal donation link."""
from urllib.parse import urlencode

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QPushButton, QVBoxLayout

from . import __version__
from .i18n import tr, translate_tree

AUTHOR = 'Alexander Töpfer'
PAYPAL_EMAIL = 'xendax@web.de'
PROJECT_URL = 'https://github.com/xendax77/LetterX'
DONATION_URL = 'https://www.paypal.com/cgi-bin/webscr?' + urlencode({
    'cmd': '_donations', 'business': PAYPAL_EMAIL,
    'item_name': 'LetterX development', 'currency_code': 'EUR',
})


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('About LetterX'))
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        title = QLabel(f'LetterX {__version__}')
        title.setObjectName('heading')
        layout.addWidget(title)
        layout.addWidget(QLabel('Author'))
        self.author = QLabel(AUTHOR)
        self.author.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.author)
        layout.addWidget(QLabel('MIT License · © 2026 ' + AUTHOR))
        self.project_button = QPushButton('Open GitHub')
        self.project_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(PROJECT_URL)))
        layout.addWidget(self.project_button)
        self.donate_button = QPushButton('Donate via PayPal')
        self.donate_button.setObjectName('primary')
        self.donate_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(DONATION_URL)))
        layout.addWidget(self.donate_button)
        address = QLabel(PAYPAL_EMAIL)
        address.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        address.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        layout.addWidget(address)
        hint = QLabel('Opens PayPal in your browser. You choose the amount.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.copy_button = QPushButton('Copy PayPal address')
        self.copy_button.clicked.connect(lambda: QApplication.clipboard().setText(PAYPAL_EMAIL))
        layout.addWidget(self.copy_button)
        close = QPushButton('Close')
        close.clicked.connect(self.accept)
        layout.addWidget(close)
        translate_tree(self)
