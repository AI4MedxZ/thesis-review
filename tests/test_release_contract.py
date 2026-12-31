from pathlib import Path
import tempfile
import sys
import unittest
import json

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"thesis-review"/"scripts"))
BASE=ROOT/'thesis-review'/'assets'


class Release(unittest.TestCase):
    def test_release_scope(self):
        manifest=(ROOT/"tools/RELEASE.txt").read_text()
        self.assertNotIn("scripts/schools.py",manifest)
        self.assertIn("scripts/panel.py",manifest)
        self.assertIn("README.zh-CN.md",manifest)

    def test_installed_license(self):
        self.assertEqual((ROOT/"LICENSE").read_bytes(),(ROOT/"thesis-review/LICENSE").read_bytes())

    def test_modes(self):
        import panel
        self.assertEqual(tuple(panel.MODES), ("deep","parallel","committee"))
        for path in ["README.md","README.zh-CN.md","thesis-review/SKILL.md"]:
            text=(ROOT/path).read_text(encoding="utf-8").lower()
            for mode in panel.MODES:
                self.assertIn(mode,text)

    def test_escape_report(self):
        sys.path.insert(0,str(ROOT/"examples"))
        from preview import render
        html=render(dict(document=dict(name="<script>"),findings=[]))
        self.assertIn("&lt;script&gt;",html)
        self.assertNotIn("<script>",html)

    def test_template_folders(self):
        import project
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for folder, suffix in (("模板", ".pdf"), ("Word模板", ".docx")):
                template = root / folder / ("example" + suffix)
                template.parent.mkdir()
                template.touch()
                with patch.object(sys, "argv", ["project.py", "--root", str(root), "--mode", "learn"]), patch.object(project.subprocess, "run") as run:
                    project.main()
                    cmd = run.call_args_list[0].args[0]
                    self.assertEqual(cmd[cmd.index("--template")+1], str(template))
                template.unlink()
            (root / "模板" / "example.pdf").touch()
            template.touch()
            with patch.object(sys, "argv", ["project.py", "--root", str(root), "--mode", "learn"]), patch("sys.stderr"), self.assertRaises(SystemExit) as exc:
                project.main()
            self.assertEqual(exc.exception.code, 2)
