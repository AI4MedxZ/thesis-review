from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from ci_scope import classify


class Scope(unittest.TestCase):
    def test_docs(self):
        for event in ('pull_request', 'push'):
            self.assertEqual(classify(event, ['README.zh-CN.md','docs/media/demo.gif']), 'docs')

    def test_code_and_unknown(self):
        for item in ('install.py', 'thesis-review/SKILL.md', '.github/workflows/check.yml',
                     'tools/RELEASE.txt', 'thesis-review/references/deep.md'):
            self.assertEqual(classify('push', ['README.md',item]), 'code')
        self.assertEqual(classify('push', []), 'code')
        self.assertEqual(classify('workflow_dispatch', ['README.md']), 'code')

    def test_release(self):
        self.assertEqual(classify('release', ['README.md']), 'release')
