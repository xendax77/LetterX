import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from letterx import updater


def release_data(content=b'zip data'):
    return {'tag_name': 'v0.3.0', 'draft': False, 'prerelease': False, 'assets': [{
        'name': 'LetterX-0.3.0-windows-x64.zip',
        'browser_download_url': 'https://github.com/xendax77/LetterX/releases/download/v0.3.0/LetterX-0.3.0-windows-x64.zip',
        'digest': 'sha256:' + hashlib.sha256(content).hexdigest(), 'size': len(content)}]}


class UpdateTests(unittest.TestCase):
    def test_version_comparison_and_unsupported_platform(self):
        self.assertGreater(updater.version_tuple('v0.10.0'), updater.version_tuple('0.9.9'))
        for value in ('0.2', '1.0.0-beta', '../1.2.3', 'v01.2.3'):
            with self.assertRaises(ValueError):
                updater.version_tuple(value)
        self.assertIsNone(updater.parse_release(release_data(), '0.3.0', 'windows-x64'))
        self.assertIsNone(updater.parse_release(release_data() | {'prerelease': True}, '0.2.0', 'windows-x64'))
        self.assertIsNone(updater.parse_release(release_data(), '0.2.0', 'linux-arm64').url)

    def test_rejects_untrusted_assets(self):
        for field, value in [('browser_download_url', 'https://evil.example/a.zip'),
                             ('digest', None), ('size', updater.MAX_SIZE + 1), ('size', 0)]:
            data = release_data()
            data['assets'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                updater.parse_release(data, '0.2.0', 'windows-x64')

    def test_empty_repository_and_network_error(self):
        error = HTTPError(updater.LATEST_URL, 404, 'Not found', {}, None)
        with patch.object(updater, 'urlopen', side_effect=error):
            self.assertEqual(updater.check_latest('0.2.0'), ('no_release', None))
        with patch.object(updater, 'urlopen', side_effect=OSError('offline')):
            with self.assertRaises(OSError):
                updater.check_latest('0.2.0')

    def test_verified_download_and_failed_checksum_preserve_existing_file(self):
        release = updater.parse_release(release_data(), '0.2.0', 'windows-x64')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'update.zip'
            for content, valid in [(b'zip data', True), (b'bad data', False)]:
                response = io.BytesIO(content)
                response.url = release.url
                with patch.object(updater, 'urlopen', return_value=response):
                    if valid:
                        updater.download_release(release, path)
                    else:
                        with self.assertRaises(ValueError):
                            updater.download_release(release, path)
                self.assertEqual(path.read_bytes(), b'zip data')
                self.assertEqual(list(Path(directory).glob('*.part')), [])
