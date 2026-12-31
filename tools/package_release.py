"""Build the single distribution locally. Never publish or walk the work tree."""
from pathlib import Path
import re
import hashlib
import zipfile
from runpy import run_path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from install import files, ROOT

RELEASE_VERSION = run_path(str(ROOT / "thesis-review/scripts/release_info.py"))["VERSION"]
VERSIONED = ("README.md", "README.zh-CN.md", "thesis-review/SKILL.md",
             "thesis-review/agents/openai.yaml")
LABEL = re.compile(r"(Thesis Review )\d+\.\d+\.\d+")


def versioned_text(name, text):
    updated, count = LABEL.subn(lambda m: m[1]+RELEASE_VERSION, text)
    if name in VERSIONED and not count:
        raise ValueError("Missing version label in " + name)
    return updated


def sync_version():
    for path in files():
        if path.suffix not in (".md", ".yaml"):
            continue
        p = ROOT/path
        text = p.read_text(encoding="utf-8")
        new = versioned_text(path.as_posix(), text)
        if new != text:
            p.write_text(new, encoding="utf-8")

APPROVED_MEDIA = {'docs/media/review.png': 'e5dba97204a78a6ab3821d3bfc67db9de34aef42273fb9c77a012cd588477211', 'docs/media/social-preview.png': 'f7a7a82c7886844a828c6c259312e08ce0488794ec9a03afc6d439421ccb0297', 'docs/media/english.gif': 'f832a97650989bdb01ca331ecc891089d80f36748e3c79672e79bd64a15b810d', 'docs/media/demo.gif': '59fabe842175cfd8afa81448eb720692d53f418dda0621664f3a0658480a122e', 'docs/media/english.png': '1dcae9c24578cd603f4f8330f4927017f103cf0d6276d255f9d6b29958cb1ca0'}


def build(dest):
    version = RELEASE_VERSION
    if not re.fullmatch(r'(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}', version):
        raise ValueError('Invalid VERSION')
    name = 'Thesis-Review-' + version
    data = {}
    for rel in files():
        raw = (ROOT / rel).read_bytes()
        if rel.as_posix() in APPROVED_MEDIA:
            if hashlib.sha256(raw).hexdigest() != APPROVED_MEDIA[rel.as_posix()]:
                raise ValueError("Review demo media before changing its approved hash")
            data[rel]=raw
            continue
        content = raw.decode('utf-8')
        if re.search(r'/(?:Users|home)/[^/\s]+/|[A-Za-z]:\\Users\\|-----BEGIN [A-Z ]*PRIVATE KEY-----', content):
            raise ValueError('Local path or possible key in ' + str(rel))
        if rel.suffix in ('.md','.yaml') and versioned_text(rel.as_posix(),content) != content:
            raise ValueError('Version mismatch in ' + str(rel))
        data[rel] = raw
    dest.mkdir(parents=True,exist_ok=True)
    path = dest / (name + '.zip')
    with zipfile.ZipFile(path, 'x') as out:
        for rel,raw in data.items():
            entry = zipfile.ZipInfo(name + '/' + rel.as_posix())
            entry.external_attr = 0o100644 << 16
            out.writestr(entry,raw,compress_type=zipfile.ZIP_DEFLATED)
    return path


if __name__ == '__main__':
    from argparse import ArgumentParser
    parser = ArgumentParser()
    parser.add_argument("--sync-version", action="store_true")
    if parser.parse_args().sync_version:
        sync_version()
    else:
        print(build(ROOT / "dist"))
