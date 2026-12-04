import json
from pathlib import Path
import sys
import threading

from PySide6.QtCore import QLockFile, QObject, QStandardPaths, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QColor, QDesktopServices, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QPlainTextEdit,
    QPushButton, QSystemTrayIcon, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
    QHeaderView)

from .config import Store, atomic_json, validate_profile
from .character_picker import CharacterPicker
from .about import AboutDialog
from . import __version__
from .i18n import LANGUAGES, set_language, translate_tree, text, tr
from . import updater
from .core import Transliterator
from .hotkey import parse_hotkey
from .platforms import create_backend
from .platforms.autostart import set_enabled


class Events(QObject):
    state = Signal(bool)
    error = Signal(str)
    update_result = Signal(object)
    download_result = Signal(object)
    download_progress = Signal(int)


def status_icon(active=False):
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor('#24ad87' if active else '#52657f'))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(2, 2, 60, 60, 18, 18)
    painter.setPen(QColor('white'))
    painter.setFont(QFont('Segoe UI', 33, QFont.Weight.Bold))
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, 'я')
    painter.end()
    return QIcon(pixmap)


class Window(QMainWindow):
    def __init__(self, store=None, start_backend=True):
        super().__init__()
        self.store = store or Store()
        self.profiles, warnings = self.store.profiles()
        if not self.profiles:
            raise RuntimeError('No valid language profiles found.')
        try:
            self.settings = self.store.settings()
            parse_hotkey(self.settings.get('hotkey', 'Ctrl+Shift+Alt'))
        except (ValueError, OSError, TypeError, AttributeError) as error:
            warnings.append(f'Could not load settings: {error}')
            self.settings = {}
        set_language(self.settings.get('language', 'en'))
        self.update_busy = False
        self.update_release = None
        self.current_id = None
        self.drafts = {}
        self.active = False
        self.quitting = False
        self.events = Events()
        self.events.state.connect(self.show_state)
        self.events.error.connect(self.show_error)
        self.events.update_result.connect(self.update_finished)
        self.events.download_result.connect(self.download_finished)
        self.events.download_progress.connect(lambda value: text(self.update_status, 'Downloading: {percent}%', percent=value))
        self.setWindowTitle(f'LetterX {__version__}')
        self.setWindowIcon(status_icon())
        self.resize(880, 730)
        self.setMinimumSize(720, 580)
        self._build_ui()
        selected = self.settings.get('profile', 'ru')
        for code, profile in self.profiles.items():
            self.profile.addItem(profile['name'].split(' · ')[-1], code)
        self.profile.setCurrentIndex(max(0, self.profile.findData(selected)))
        self.backend = create_backend(self.profiles[self.profile.currentData()]['rules'],
                                      self.hotkey.text(), self.events.state.emit, self.events.error.emit)
        self.profile.currentIndexChanged.connect(self.load_profile)
        self.load_profile()
        self._build_tray()
        if start_backend:
            try:
                self.backend.start()
            except Exception as error:
                self.backend.available = False
                warnings.append(str(error))
        if not self.backend.available:
            self.toggle.setEnabled(False)
            self.tray_toggle.setEnabled(False)
            self.notice.setText(self.backend.reason or 'System-wide input could not be started.')
        self.show_state(False)
        translate_tree(self)
        for field in (self.input, self.output, self.table, self.hotkey):
            field.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        if start_backend and self.settings.get('check_updates', False):
            QTimer.singleShot(2000, self.check_updates)
        if warnings:
            QTimer.singleShot(0, lambda: self.show_error('\n'.join(warnings)))

    def _build_ui(self):
        help_menu = self.menuBar().addMenu('Help')
        self.about_action = QAction('About LetterX', self)
        self.about_action.triggered.connect(self.show_about)
        help_menu.addAction(self.about_action)
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)
        heading = QLabel('LetterX')
        heading.setObjectName('heading')
        subtitle = QLabel('Your keyboard. More alphabets.')
        subtitle.setObjectName('muted')
        layout.addWidget(heading)
        layout.addWidget(subtitle)
        bar = QHBoxLayout()
        self.status = QLabel()
        self.toggle = QPushButton('Activate')
        self.toggle.setObjectName('primary')
        self.toggle.clicked.connect(self.toggle_active)
        bar.addWidget(self.status, 1)
        bar.addWidget(self.toggle)
        layout.addLayout(bar)
        self.notice = QLabel('Starts paused. Use the shortcut or button to activate. Use the test area inside this window.')
        self.notice.setWordWrap(True)
        self.notice.setObjectName('muted')
        layout.addWidget(self.notice)
        profile_row = QHBoxLayout()
        profile_row.addWidget(QLabel('Transliteration profile'))
        self.profile = QComboBox()
        profile_row.addWidget(self.profile, 1)
        layout.addLayout(profile_row)
        tabs = QTabWidget()
        layout.addWidget(tabs, 1)

        preview = QWidget()
        preview_layout = QVBoxLayout(preview)
        preview_layout.addWidget(QLabel('Latin input'))
        self.input = QPlainTextEdit()
        self.input.setPlaceholderText('Privet! Ya izuchayu russkij yazyk.')
        self.input.textChanged.connect(self.update_preview)
        preview_layout.addWidget(self.input)
        preview_layout.addWidget(QLabel('Cyrillic output'))
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        preview_layout.addWidget(self.output)
        copy = QPushButton('Copy output')
        copy.clicked.connect(lambda: QApplication.clipboard().setText(self.output.toPlainText()))
        preview_layout.addWidget(copy, alignment=Qt.AlignmentFlag.AlignRight)
        tabs.addTab(preview, 'Try it')

        rules = QWidget()
        rules_layout = QVBoxLayout(rules)
        hint = QLabel('Longer rules take priority. Input supports ä, ö, ü. Use … to pick a letter. Capitalization is automatic.')
        hint.setWordWrap(True)
        rules_layout.addWidget(hint)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(['Latin input', 'Cyrillic output', ''])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(2, 48)
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.itemChanged.connect(self.update_preview)
        rules_layout.addWidget(self.table)
        buttons = QHBoxLayout()
        for label, callback in [('Add rule', self.add_rule), ('Remove rule', self.remove_rule),
                                ('Import', self.import_profile), ('Export', self.export_profile)]:
            button = QPushButton(label)
            button.clicked.connect(callback)
            buttons.addWidget(button)
        rules_layout.addLayout(buttons)
        tabs.addTab(rules, 'Letters && rules')

        preferences = QWidget()
        form = QFormLayout(preferences)
        self.language_combo = QComboBox()
        for code, name in LANGUAGES.items():
            self.language_combo.addItem(name, code)
        self.language_combo.setCurrentIndex(max(0, self.language_combo.findData(self.settings.get('language', 'en'))))
        self.language_combo.currentIndexChanged.connect(self.change_language)
        form.addRow('Interface language', self.language_combo)
        self.hotkey = QLineEdit(self.settings.get('hotkey', 'Ctrl+Shift+Alt'))
        form.addRow('Global shortcut', self.hotkey)
        hint = QLabel('Examples: Ctrl+Shift+Alt or Ctrl+Shift+F9. System shortcuts may conflict.')
        hint.setWordWrap(True)
        form.addRow(hint)
        self.autostart = QCheckBox('Start at login (paused in tray)')
        self.autostart.setChecked(bool(self.settings.get('autostart', False)))
        form.addRow(self.autostart)
        folder = QPushButton('Open configuration folder')
        folder.clicked.connect(self.open_folder)
        form.addRow(folder)
        info = QLabel('Windows: system-wide input. macOS/Linux: test area only. Pause before entering passwords. Keystrokes are never logged.')
        info.setWordWrap(True)
        form.addRow(info)
        tabs.addTab(preferences, 'Settings')
        updates = QWidget()
        update_layout = QVBoxLayout(updates)
        update_layout.addWidget(QLabel(f'LetterX {__version__} · github.com/{updater.REPOSITORY}'))
        self.check_on_start = QCheckBox('Check for updates at startup')
        self.check_on_start.setChecked(self.settings.get('check_updates', False))
        update_layout.addWidget(self.check_on_start)
        update_hint = QLabel('Checks GitHub releases. Downloads are verified with SHA-256. Nothing is installed automatically.')
        update_hint.setWordWrap(True)
        update_layout.addWidget(update_hint)
        self.check_button = QPushButton('Check for updates')
        self.check_button.clicked.connect(self.check_updates)
        update_layout.addWidget(self.check_button)
        self.update_status = QLabel('')
        self.update_status.setWordWrap(True)
        update_layout.addWidget(self.update_status)
        self.download_button = QPushButton('Download update')
        self.download_button.setEnabled(False)
        self.download_button.clicked.connect(self.download_update)
        update_layout.addWidget(self.download_button)
        releases = QPushButton('Open GitHub releases')
        releases.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(updater.RELEASES_URL)))
        update_layout.addWidget(releases)
        update_layout.addStretch()
        tabs.addTab(updates, 'Updates')
        footer = QHBoxLayout()
        self.feedback = QLabel('Ready')
        self.feedback.setWordWrap(True)
        footer.addWidget(self.feedback, 1)
        save = QPushButton('Save profile && settings')
        save.setObjectName('primary')
        save.clicked.connect(self.save)
        footer.addWidget(save)
        layout.addLayout(footer)
        self.setCentralWidget(root)

    def _build_tray(self):
        self.tray = QSystemTrayIcon(status_icon(), self)
        menu = QMenu(self)
        self.tray_toggle = QAction('Activate', self)
        self.tray_toggle.triggered.connect(self.toggle_active)
        menu.addAction(self.tray_toggle)
        show = menu.addAction('Open LetterX')
        show.triggered.connect(self.reveal)
        menu.addAction(self.about_action)
        menu.addSeparator()
        quit_action = menu.addAction('Quit')
        quit_action.triggered.connect(self.quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda reason: self.reveal()
                                   if reason == QSystemTrayIcon.ActivationReason.DoubleClick else None)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()

    def rows(self):
        return [[self.table.item(row, col).text() if self.table.item(row, col) else ''
                 for col in range(2)] for row in range(self.table.rowCount())]

    def gather_profile(self):
        rules = {}
        for source, target in self.rows():
            source, target = source.strip(), target.strip()
            if source in rules:
                raise ValueError(f'Duplicate rule: {source}')
            rules[source] = target
        return validate_profile(self.profiles[self.current_id] | {'rules': rules})

    def load_profile(self):
        if self.current_id:
            self.drafts[self.current_id] = self.rows()
        self.current_id = self.profile.currentData()
        self.backend.set_active(False)
        self.table.blockSignals(True)
        rows = self.drafts.get(self.current_id, list(self.profiles[self.current_id]['rules'].items()))
        self.table.setRowCount(len(rows))
        for row, values in enumerate(rows):
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(value))
            self.install_picker(row)
        self.table.blockSignals(False)
        # A profile choice is immediately effective, pending rule edits only on Save.
        self.backend.configure(self.profiles[self.current_id]['rules'], self.settings.get('hotkey', 'Ctrl+Shift+Alt'))
        text(self.feedback, 'Save to apply your changes.')
        self.update_preview()

    def add_rule(self):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(''))
        self.table.setItem(row, 1, QTableWidgetItem(''))
        self.install_picker(row)
        self.table.setCurrentCell(row, 0)
        self.table.editItem(self.table.item(row, 0))

    def install_picker(self, row):
        item = self.table.item(row, 1)
        button = QPushButton('…')
        button.setToolTip(tr('Choose a Cyrillic letter'))
        button.setAccessibleName(tr('Choose a Cyrillic letter'))
        button.clicked.connect(lambda: self.pick_character(item))
        self.table.setCellWidget(row, 2, button)

    def pick_character(self, item):
        profile = self.profiles[self.current_id]
        alphabet = profile.get('alphabet') or ''.join(profile['rules'].values())
        picker = CharacterPicker(alphabet, item.text(), self)
        if picker.exec() == CharacterPicker.DialogCode.Accepted:
            item.setText(picker.character)

    def remove_rule(self):
        for row in sorted({item.row() for item in self.table.selectedIndexes()}, reverse=True):
            self.table.removeRow(row)
        self.update_preview()

    def update_preview(self, *_):
        if not self.current_id:
            return
        try:
            profile = self.gather_profile()
            self.output.setPlainText(Transliterator(profile['rules']).convert(self.input.toPlainText()))
            text(self.feedback, 'Save to apply your changes.')
        except ValueError as error:
            self.output.clear()
            text(self.feedback, '{message}', message=str(error))

    def save(self):
        try:
            profile = self.gather_profile()
            shortcut = self.hotkey.text().strip()
            parse_hotkey(shortcut)
            settings = {'profile': self.current_id, 'hotkey': shortcut,
                        'autostart': self.autostart.isChecked(), 'language': self.language_combo.currentData(),
                        'check_updates': self.check_on_start.isChecked()}
            self.store.save_profile(profile)
            if settings['autostart'] != bool(self.settings.get('autostart', False)):
                set_enabled(settings['autostart'])
            self.store.save_settings(settings)
            self.profiles[self.current_id] = profile
            self.settings = settings
            self.backend.configure(profile['rules'], shortcut)
            text(self.feedback, 'Profile and settings saved.')
            return True
        except (ValueError, OSError) as error:
            self.show_error(str(error))
            return False

    def toggle_active(self):
        if self.active:
            self.backend.set_active(False)
        elif self.save():
            self.backend.set_active(True)

    def show_state(self, active):
        self.active = active
        text(self.status, '{state} · {profile}', state=tr('Active' if active else 'Paused'), profile=self.profile.currentText())
        text(self.toggle, 'Pause' if active else 'Activate')
        if hasattr(self, 'tray'):
            self.tray.setIcon(status_icon(active))
            self.tray.setToolTip(f'LetterX · {tr("Active" if active else "Paused")} · {self.profile.currentText()}')
            text(self.tray_toggle, 'Pause' if active else 'Activate')

    def import_profile(self):
        path, _ = QFileDialog.getOpenFileName(self, tr('Import'), '', 'JSON (*.json)')
        if not path:
            return
        try:
            profile = validate_profile(json.loads(Path(path).read_text(encoding='utf-8')))
            code = profile['id']
            if code in self.profiles and QMessageBox.question(self, 'LetterX',
                    tr('Replace existing profile?') + '\n' + self.profiles[code]['name']) != QMessageBox.StandardButton.Yes:
                return
            self.store.save_profile(profile)
            self.profiles[code] = profile
            self.drafts.pop(code, None)
            index = self.profile.findData(code)
            if index < 0:
                self.profile.addItem(profile['name'], code)
                index = self.profile.findData(code)
            else:
                self.profile.setItemText(index, profile['name'])
            if code == self.current_id:
                self.current_id = None
            self.profile.setCurrentIndex(index)
            self.load_profile()
        except (ValueError, OSError) as error:
            self.show_error(str(error))

    def export_profile(self):
        try:
            profile = self.gather_profile()
            path, _ = QFileDialog.getSaveFileName(self, tr('Export'),
                                                 self.current_id + '.json', 'JSON (*.json)')
            if path:
                atomic_json(Path(path), profile)
        except (ValueError, OSError) as error:
            self.show_error(str(error))

    def open_folder(self):
        self.store.layouts.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.store.directory)))

    def show_error(self, message):
        text(self.feedback, '{message}', message=message)
        QMessageBox.warning(self, 'LetterX', message)

    def change_language(self):
        code = self.language_combo.currentData()
        # Language is an independent preference: preserve unsaved profile edits.
        try:
            settings = self.settings | {'language': code}
            self.store.save_settings(settings)
            self.settings = settings
        except OSError as error:
            self.show_error(str(error))
            return
        set_language(code)
        translate_tree(self)
        for field in (self.input, self.output, self.table, self.hotkey):
            field.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.show_state(self.active)
        for row in range(self.table.rowCount()):
            self.table.cellWidget(row, 2).setToolTip(tr('Choose a Cyrillic letter'))

    def check_updates(self):
        if self.update_busy:
            return
        self.update_busy = True
        self.check_button.setEnabled(False)
        self.download_button.setEnabled(False)
        text(self.update_status, 'Checking for updates…')
        def work():
            try:
                result = updater.check_latest(__version__)
            except Exception as error:
                result = ('error', str(error))
            self.events.update_result.emit(result)
        threading.Thread(target=work, daemon=True).start()

    def update_finished(self, result):
        self.update_busy = False
        self.check_button.setEnabled(True)
        status, value = result
        self.update_release = value if status == 'available' else None
        if status == 'available':
            text(self.update_status, 'Update available: {version}', version=value.version)
            self.download_button.setEnabled(bool(value.url))
            if not value.url:
                text(self.update_status, 'No download for this platform. See GitHub releases.')
        elif status == 'error':
            text(self.update_status, 'Update check failed: {error}', error=value)
        else:
            text(self.update_status, 'No published release yet.' if status == 'no_release' else 'You are up to date.')

    def download_update(self):
        if self.update_busy or not self.update_release or not self.update_release.url:
            return
        path, _ = QFileDialog.getSaveFileName(self, tr('Download update'),
            str(Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)) / self.update_release.name),
            'ZIP (*.zip)')
        if not path:
            return
        self.update_busy = True
        self.check_button.setEnabled(False)
        self.download_button.setEnabled(False)
        release = self.update_release
        def work():
            try:
                result = (True, updater.download_release(release, path, self.events.download_progress.emit))
            except Exception as error:
                result = (False, str(error))
            self.events.download_result.emit(result)
        threading.Thread(target=work, daemon=True).start()

    def download_finished(self, result):
        self.update_busy = False
        self.check_button.setEnabled(True)
        self.download_button.setEnabled(bool(self.update_release and self.update_release.url))
        if result[0]:
            text(self.update_status, 'Download verified. Extract the ZIP, quit LetterX, then start the new version.')
            QMessageBox.information(self, 'LetterX', tr('Download verified. Extract the ZIP, quit LetterX, then start the new version.') + '\n' + result[1])
        else:
            text(self.update_status, 'Update check failed: {error}', error=result[1])

    def reveal(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def show_about(self):
        AboutDialog(self).exec()

    def closeEvent(self, event):
        if not self.quitting and self.tray.isVisible() and QSystemTrayIcon.isSystemTrayAvailable():
            self.hide()
            event.ignore()
        else:
            self.backend.stop()
            event.accept()

    def quit(self):
        self.quitting = True
        self.backend.stop()
        self.tray.hide()
        QApplication.quit()


STYLE = '''
QWidget { font-family: "Segoe UI", "Noto Sans", sans-serif; font-size: 13px;
          color: #23344b; background: #f5f7fb; }
QLabel#heading { font-size: 32px; font-weight: 700; }
QLabel#muted { color: #63748b; }
QPushButton { background: white; border: 1px solid #ccd6e4; border-radius: 6px; padding: 9px 13px; }
QPushButton:hover { background: #e8eef8; }
QPushButton#primary { background: #315ed6; color: white; border-color: #315ed6; }
QPushButton#primary:hover { background: #244cb8; }
QPushButton:disabled { background: #e3e7ed; color: #8a96a5; }
QPlainTextEdit, QTableWidget, QLineEdit, QComboBox { background: white; border: 1px solid #ccd6e4;
    border-radius: 5px; padding: 7px; selection-background-color: #315ed6; selection-color: white; }
QPlainTextEdit { font-size: 18px; }
QTabWidget::pane { border: 1px solid #d5deeb; border-radius: 6px; }
QTabBar::tab { padding: 10px 18px; }
QTabBar::tab:selected { color: #315ed6; font-weight: 600; }
QHeaderView::section { padding: 8px; background: #eaf0f8; border: none; }
'''


def main():
    application = QApplication(sys.argv)
    application.setApplicationName('LetterX')
    application.setOrganizationName('LetterX')
    application.setStyle('Fusion')
    application.setStyleSheet(STYLE)
    if '--self-test' in sys.argv:
        # Validate a packaged app without changing user data or leaving hooks active.
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            window = Window(Store(Path(directory)), start_backend=False)
            try:
                window.input.setPlainText('Privet! Ya')
                assert window.output.toPlainText() == 'Привет! Я'
                assert len(window.profiles) >= 10
                window.backend.start()
            finally:
                window.backend.stop()
                window.quitting = True
                window.tray.hide()
                window.close()
        return
    # One instance per user, irrespective of config/portable location.
    lock = QLockFile(str(Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.TempLocation))
                         / 'letterx-instance.lock'))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.information(None, 'LetterX', tr('LetterX is already running. Open it from the tray.'))
        return
    window = Window()
    application.aboutToQuit.connect(window.backend.stop)
    if '--minimized' not in sys.argv or not QSystemTrayIcon.isSystemTrayAvailable():
        window.show()
    sys.exit(application.exec())
