"""Lightweight checks for local links, headings and release media."""
from pathlib import Path
import unittest
import re
from xml.etree import ElementTree
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


class Documentation(unittest.TestCase):
    def test_readme_links(self):
        files = set((ROOT/'tools/RELEASE.txt').read_text(encoding='utf-8').splitlines())
        for page in (ROOT/name for name in files if name.endswith('.md')):
            text = page.read_text(encoding='utf-8')
            for link in re.findall(r'\]\(([^)]+)\)|(?:src|href)="([^"]+)"', text):
                url = ''.join(link)
                if url.startswith(('https://','http://','mailto:')):
                    continue
                path, _, anchor = url.partition('#')
                dst = (page.parent/path).resolve() if path else page
                self.assertIn(dst.relative_to(ROOT).as_posix(),files)
                self.assertTrue(dst.is_file())
                if anchor:
                    headings = re.findall('^#+ (.+)$',dst.read_text(encoding='utf-8'),re.M)
                    self.assertIn(anchor,[h.lower().replace(' ','-') for h in headings])

    def test_media(self):
        media = ROOT/'docs/media'
        for path in media.glob('*.svg'):
            ElementTree.parse(path)
        for name in ('english.gif','demo.gif'):
            with Image.open(media/name) as image:
                self.assertEqual(image.n_frames,6)
                length = 0
                for i in range(image.n_frames):
                    image.seek(i)
                    image.load()
                    length += image.info['duration']
                self.assertTrue(15000 <= length <= 20000)
        with Image.open(media/'social-preview.png') as image:
            self.assertEqual(image.size,(1280,640))
            image.verify()
