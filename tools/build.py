"""Run on each target OS: python tools/build.py. No cross-compiler needed."""
from importlib.metadata import distribution
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import hashlib
import platform

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--release', action='store_true', help='Build in a versioned dist subfolder')
    args = parser.parse_args()
    from letterx import __version__
    output = ROOT / 'dist' / __version__ if args.release else ROOT / 'dist'
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
                    '--distpath', str(output),
                    '--windowed', '--onedir', '--name', 'LetterX', '--collect-data', 'letterx',
                    str(ROOT / 'launcher.py')], cwd=ROOT, check=True)
    target = output / 'LetterX'
    if sys.platform == 'darwin':
        target = output / 'LetterX.app/Contents/Resources'
    target.mkdir(parents=True, exist_ok=True)
    for name in ('README.md', 'LICENSE', 'THIRD_PARTY_NOTICES.md'):
        shutil.copy2(ROOT / name, target / name)
    shutil.copytree(ROOT / 'licenses', target / 'licenses', dirs_exist_ok=True)
    for name in ('PySide6', 'PySide6_Essentials', 'shiboken6', 'pyinstaller'):
        package = distribution(name)
        for file in package.files or []:
            if 'license' in str(file).lower() or 'copying' in str(file).lower():
                source = Path(package.locate_file(file))
                if source.is_file():
                    relative = Path(*file.parts[1:])
                    destination = target / 'licenses' / name / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, destination)
    # Editable examples are beside the binary; imports/overrides go in user data.
    shutil.copytree(ROOT / 'letterx/layouts', target / 'layouts', dirs_exist_ok=True)
    os_name = {'win32': 'windows', 'darwin': 'macos'}.get(sys.platform, 'linux')
    machine = platform.machine().lower()
    architecture = {'amd64': 'x64', 'x86_64': 'x64', 'aarch64': 'arm64', 'arm64': 'arm64'}.get(machine, machine)
    archive = output / f'LetterX-{__version__}-{os_name}-{architecture}.zip'
    if sys.platform == 'darwin':
        # Resources added after PyInstaller invalidate its initial bundle signature.
        # Re-sign the completed test bundle ad hoc, then verify before archiving.
        bundle = output / 'LetterX.app'
        subprocess.run(['codesign', '--force', '--deep', '--sign', '-', str(bundle)], check=True)
        subprocess.run(['codesign', '--verify', '--deep', '--strict', str(bundle)], check=True)
        subprocess.run(['ditto', '-c', '-k', '--keepParent', str(output / 'LetterX.app'), str(archive)], check=True)
    else:
        shutil.make_archive(str(archive.with_suffix('')), 'zip', output, 'LetterX')
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix('.zip.sha256').write_text(f'{digest}  {archive.name}\n', encoding='utf-8')
    print(f'Build ready: {target}')


if __name__ == '__main__':
    main()
