import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

try:
    from PySide6.QtWidgets import QApplication
    from letterx.app import Window
    from letterx.config import Store
    from letterx.platforms import UnavailableBackend
    from letterx.character_picker import CharacterPicker, supported_letters
    from letterx.core import validate_rules
    HAS_QT = True
except ImportError:
    HAS_QT = False


@unittest.skipUnless(HAS_QT, 'PySide6 is not installed')
class UiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QApplication.instance() or QApplication([])

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.directory.name))
        self.patch = patch('letterx.app.create_backend', return_value=UnavailableBackend())
        self.patch.start()
        self.window = Window(self.store, start_backend=False)

    def tearDown(self):
        self.window.quitting = True
        self.window.tray.hide()
        self.window.close()
        self.window.deleteLater()
        self.patch.stop()
        self.directory.cleanup()

    def test_preview_and_profile_switch(self):
        self.window.input.setPlainText('Privet! Ya')
        self.assertEqual(self.window.output.toPlainText(), 'Привет! Я')
        self.window.profile.setCurrentIndex(self.window.profile.findData('uk'))
        self.window.input.setPlainText('yi ye g h')
        self.assertEqual(self.window.output.toPlainText(), 'ї є ґ г')

    def test_saved_rule_is_used_after_restart(self):
        self.window.table.item(0, 1).setText('а')
        self.window.hotkey.setText('Ctrl+Shift+F9')
        self.assertTrue(self.window.save())
        self.assertEqual(self.store.settings()['hotkey'], 'Ctrl+Shift+F9')
        self.assertEqual(self.store.profiles()[0]['ru']['rules']['a'], 'а')

    def test_invalid_rule_does_not_save(self):
        self.window.table.item(0, 0).setText('BAD')
        with patch.object(self.window, 'show_error') as report:
            self.assertFalse(self.window.save())
            report.assert_called_once()
        self.assertFalse((self.store.directory / 'settings.json').exists())

    def test_drafts_survive_profile_switch(self):
        self.window.table.item(0, 0).setText('aaa')
        self.window.profile.setCurrentIndex(self.window.profile.findData('uk'))
        self.window.profile.setCurrentIndex(self.window.profile.findData('ru'))
        self.assertEqual(self.window.table.item(0, 0).text(), 'aaa')

    def test_umlaut_rule_survives_save_and_reload(self):
        self.window.table.item(0, 0).setText('ä')
        self.window.input.setPlainText('ä Ä')
        self.assertEqual(self.window.output.toPlainText(), 'а А')
        self.assertTrue(self.window.save())
        self.assertEqual(self.store.profiles()[0]['ru']['rules']['ä'], 'а')

    def test_language_switch_preserves_rules_and_persists_separately(self):
        self.window.table.item(0, 0).setText('ä')
        self.assertEqual(self.window.toggle.text(), 'Activate')
        self.window.language_combo.setCurrentIndex(self.window.language_combo.findData('ru'))
        self.assertEqual(self.window.toggle.text(), 'Включить')
        self.assertEqual(self.window.table.item(0, 0).text(), 'ä')
        self.assertEqual(self.store.settings()['language'], 'ru')
        self.window.language_combo.setCurrentIndex(self.window.language_combo.findData('de'))
        self.assertEqual(self.window.toggle.text(), 'Aktivieren')
        self.window.language_combo.setCurrentIndex(self.window.language_combo.findData('en'))
        self.assertEqual(self.window.toggle.text(), 'Activate')

    def test_arabic_layout_and_update_results(self):
        from PySide6.QtCore import Qt
        self.window.language_combo.setCurrentIndex(self.window.language_combo.findData('ar'))
        self.assertEqual(self.window.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        self.assertEqual(self.window.input.layoutDirection(), Qt.LayoutDirection.LeftToRight)
        self.window.language_combo.setCurrentIndex(self.window.language_combo.findData('en'))
        self.window.update_finished(('no_release', None))
        self.assertEqual(self.window.update_status.text(), 'No published release yet.')
        self.assertFalse(self.window.download_button.isEnabled())

    def test_about_donation_uses_requested_recipient_and_no_fixed_amount(self):
        from urllib.parse import urlparse, parse_qs
        from letterx.about import AboutDialog, AUTHOR, PAYPAL_EMAIL
        self.window.language_combo.setCurrentIndex(self.window.language_combo.findData('de'))
        self.assertEqual(self.window.about_action.text(), 'Über LetterX')
        self.assertEqual(self.window.menuBar().actions()[0].text(), 'Hilfe')
        with patch('letterx.about.QDesktopServices.openUrl', return_value=True) as open_url:
            dialog = AboutDialog(self.window)
            self.assertEqual(dialog.author.text(), AUTHOR)
            open_url.assert_not_called()
            dialog.donate_button.click()
            parsed = urlparse(open_url.call_args.args[0].toString())
            self.assertEqual((parsed.scheme, parsed.hostname), ('https', 'www.paypal.com'))
            query = parse_qs(parsed.query)
            self.assertEqual(query['business'], [PAYPAL_EMAIL])
            self.assertEqual(query['cmd'], ['_donations'])
            self.assertNotIn('amount', query)
            dialog.close()

    def test_picker_profile_search_and_extended_letters(self):
        picker = CharacterPicker('абя', 'я', self.window)
        self.assertEqual(picker.letters.count(), 3)
        self.assertEqual(picker.character, 'я')
        picker.scope.setCurrentIndex(1)
        picker.search.setText('U+04D9')
        self.assertEqual(picker.letters.count(), 1)
        picker.letters.setCurrentRow(0)
        self.assertEqual(picker.character, 'ә')
        picker.accept()
        self.assertEqual(picker.result(), CharacterPicker.DialogCode.Accepted)
        picker.search.setText('does-not-exist')
        self.assertIsNone(picker.character)
        for character in supported_letters():
            validate_rules({'a': character})

    def test_picker_button_tracks_row_after_removal(self):
        target = self.window.table.item(1, 1)
        self.window.table.removeRow(0)
        with patch('letterx.app.CharacterPicker') as dialog:
            dialog.DialogCode.Accepted = 1
            dialog.return_value.exec.return_value = 1
            dialog.return_value.character = 'ә'
            self.window.table.cellWidget(0, 2).click()
        self.assertEqual(target.text(), 'ә')

    def test_picker_cancel_preserves_output(self):
        target = self.window.table.item(0, 1)
        original = target.text()
        with patch('letterx.app.CharacterPicker') as dialog:
            dialog.DialogCode.Accepted = 1
            dialog.return_value.exec.return_value = 0
            self.window.table.cellWidget(0, 2).click()
        self.assertEqual(target.text(), original)
