"""Fresh-install, release media and progress contracts."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'thesis-review/scripts'))
from review_progress import describe


class FirstRun(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()/'new project'

    def test_clean_offline(self):
        env = self.work.parent/'empty'
        subprocess.run([sys.executable, '-m', 'venv', '--without-pip', env], check=True)
        py = env/('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
        args = [py, ROOT/'install.py', 'portable', '--setup', 'offline', '--root', self.work]
        out = subprocess.check_output(args, encoding='utf-8')
        self.assertIn('synthetic scan passed', out)
        self.assertIn('PDF Missing dependencies', out)
        self.assertFalse((self.work/'review-results').exists())
        self.assertFalse((self.work/'.thesisreview/skills/thesis-review/.venv').exists())

    def test_rollback(self):
        args = [sys.executable, ROOT/'install.py', 'cursor', '--root', self.work]
        out = subprocess.check_output(args+['--lang','zh'], encoding='utf-8')
        self.assertIn('虚构样例检查通过', out)
        target = self.work/'.cursor/skills/thesis-review'
        (target/'keep.txt').write_text('original')
        env = dict(os.environ, PIP_NO_INDEX='1', PIP_FIND_LINKS='', PIP_CONFIG_FILE=os.devnull)
        fail = subprocess.run(args+['--action','update','--setup','full'],env=env,capture_output=True)
        self.assertNotEqual(fail.returncode,0)
        self.assertIn(b'--setup offline',fail.stderr)
        self.assertEqual((target/'keep.txt').read_text(),'original')
        self.assertTrue((target/'SKILL.md').is_file())

    def test_progress(self):
        for phase, phrase in [('discovery','Initial scan'),('primary','Primary review'),
                              ('partial','incomplete'),('reviewed','review complete')]:
            report = dict(deep=dict(phase=phase), pending_checks=[])
            self.assertIn(phrase, describe(report,'en'))
            self.assertRegex(describe(report,'zh'), '[一-龥]')
        report['pending_checks']=['deep_critical']
        self.assertIn('Open checks',describe(report,'en'))
        self.assertIn('notes loaded', describe({'review_attached':True},'en'))
        for mode in ('parallel','committee'):
            report.update(mode=mode,panel_status='pending independent review')
            self.assertIn('Awaiting independent',describe(report,'en'))
