"""Public GitHub releases only; download on request, never execute a download."""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

REPOSITORY = 'xendax77/LetterX'
RELEASES_URL = f'https://github.com/{REPOSITORY}/releases'
LATEST_URL = f'https://api.github.com/repos/{REPOSITORY}/releases/latest'
MAX_SIZE = 512 * 1024 * 1024


def version_tuple(value):
    match = re.fullmatch(r'v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)', value)
    if not match:
        raise ValueError('Invalid stable release version.')
    return tuple(map(int, match.groups()))


def target_platform():
    os_name = {'win32': 'windows', 'darwin': 'macos'}.get(sys.platform, 'linux')
    machine = platform.machine().lower()
    arch = {'amd64': 'x64', 'x86_64': 'x64', 'aarch64': 'arm64', 'arm64': 'arm64'}.get(machine)
    return f'{os_name}-{arch}' if arch else None


@dataclass(frozen=True)
class Release:
    version: str
    name: str | None = None
    url: str | None = None
    digest: str | None = None
    size: int = 0


def parse_release(data, current, target):
    if not isinstance(data, dict):
        raise ValueError('Invalid release response.')
    if data.get('draft') or data.get('prerelease'):
        return None
    tag = data.get('tag_name', '')
    if version_tuple(tag) <= version_tuple(current):
        return None
    version = tag.removeprefix('v')
    expected = f'LetterX-{version}-{target}.zip'
    for asset in data.get('assets', []):
        if asset.get('name') != expected:
            continue
        digest = asset.get('digest') or ''
        url = asset.get('browser_download_url', '')
        size = asset.get('size', 0)
        if (url != f'https://github.com/{REPOSITORY}/releases/download/{tag}/{expected}'
                or not re.fullmatch(r'sha256:[a-fA-F0-9]{64}', digest)
                or type(size) is not int or not 0 < size <= MAX_SIZE):
            raise ValueError('Release asset has no valid SHA-256 digest, URL or size.')
        return Release(version, expected, url, digest[7:].lower(), size)
    return Release(version)


def request(url):
    return Request(url, headers={'User-Agent': 'LetterX-Updater', 'Accept': 'application/vnd.github+json'})


def check_latest(current):
    try:
        with urlopen(request(LATEST_URL), timeout=15) as response:
            raw = response.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024:
                raise ValueError('Release response is too large.')
            data = json.loads(raw)
    except HTTPError as error:
        if error.code == 404:
            return 'no_release', None
        if error.code in (403, 429):
            raise RuntimeError('GitHub rate limit or access restriction. Please try again later.') from error
        raise
    release = parse_release(data, current, target_platform())
    return ('available', release) if release else ('current', None)


def download_release(release, destination, progress=lambda value: None):
    if not release.url or not release.digest or not release.name:
        raise ValueError('No verified download is available for this platform.')
    # Validate again at the boundary, even when called outside the UI.
    tag_path = urlparse(release.url).path.split('/')
    if (urlparse(release.url).scheme != 'https' or urlparse(release.url).hostname != 'github.com'
            or not release.url.startswith(f'https://github.com/{REPOSITORY}/releases/download/')
            or len(tag_path) != 7 or tag_path[-1] != release.name
            or not re.fullmatch('[a-f0-9]{64}', release.digest)):
        raise ValueError('Invalid download URL or checksum.')
    destination = Path(destination)
    temporary = None
    started = time.monotonic()
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix='.letterx-', suffix='.part', delete=False) as output:
            temporary = Path(output.name)
            digest = hashlib.sha256()
            received = 0
            with urlopen(request(release.url), timeout=15) as response:
                final = urlparse(response.url)
                if final.scheme != 'https' or final.hostname not in {'github.com', 'release-assets.githubusercontent.com', 'objects.githubusercontent.com'}:
                    raise ValueError('Unexpected download redirect.')
                while chunk := response.read(256 * 1024):
                    received += len(chunk)
                    if received > release.size or received > MAX_SIZE or time.monotonic() - started > 300:
                        raise ValueError('Download size or time limit exceeded.')
                    output.write(chunk)
                    digest.update(chunk)
                    progress(int(received * 100 / release.size))
            if received != release.size or digest.hexdigest() != release.digest:
                raise ValueError('Download verification failed. The file was discarded.')
        os.replace(temporary, destination)
        temporary = None
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)
    return str(destination)
