"""Check the published asset against a clean build without executing downloads."""
from io import BytesIO
import os
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
from package_release import RELEASE_VERSION


def compare(local, remote):
    with ZipFile(local) as expected, ZipFile(remote) as actual:
        if sorted(expected.namelist()) != sorted(actual.namelist()):
            raise ValueError('Different file lists')
        for item in expected.infolist():
            if (actual.getinfo(item.filename).file_size != item.file_size or
                    actual.read(item.filename) != expected.read(item.filename)):
                raise ValueError('Release mismatch in ' + item.filename)
        print('Verified files:', len(expected.namelist()))


if __name__ == '__main__':
    tag = os.environ['RELEASE_TAG']
    if tag != 'v' + RELEASE_VERSION:
        raise SystemExit('Tag does not match the source version')
    archive = Path('dist') / ('Thesis-Review-' + RELEASE_VERSION + '.zip')
    url = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/releases/download/{tag}/{archive.name}"
    with urlopen(url, timeout=60) as response:
        compare(archive, BytesIO(response.read(archive.stat().st_size * 2 + 1048576)))
