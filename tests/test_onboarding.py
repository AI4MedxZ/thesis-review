import os
import subprocess
import sys
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "thesis-review/scripts"
sys.path.insert(0,str(S))
import intake


class Onboarding(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root / "private project"
        self.data = self.root / "attachment"
        self.cmd(ROOT / "examples/demo.py", self.data)

    def cmd(self, *args, fail=False, env=None):
        p = subprocess.run([sys.executable,*args], cwd=self.root, capture_output=True,
                           encoding="utf-8",env=env)
        self.assertEqual(p.returncode != 0, fail, p.stderr)
        return p.stdout+p.stderr

    def project_cmd(self,*args,**kwargs):
        return self.cmd(S/"project.py","--root",self.project,*args,**kwargs)

    def latest(self):
        pointer = self.project / "review-results/latest.json"
        return Path(json.loads(pointer.read_text(encoding="utf-8"))["report"])

    def test_direct_and_revision(self):
        draft = self.data/"draft.docx"
        raw = draft.read_bytes()
        files = [self.data/"模拟规范.txt", draft, self.data/"模板.docx", self.data/"样文.docx"]
        self.assertIn("budget",self.project_cmd("--estimate",*files))
        self.assertFalse(self.project.exists())
        self.project_cmd("--lang","zh",*files)
        report = self.latest()
        self.assertIn("优先查看",report.with_suffix(".md").read_text(encoding="utf-8"))
        from docx import Document
        d=Document(draft)
        d.add_paragraph("This is an additional paragraph.")
        new=self.data/"draft-v2.docx"
        d.save(new)
        self.assertIn("Comparing likely",self.project_cmd("--paper",new,"--spec",files[0]))
        self.assertIn("delta",json.loads(self.latest().read_text(encoding="utf-8")))
        self.assertTrue(report.exists())
        self.assertEqual(raw,draft.read_bytes())
        self.assertNotIn("Comparing likely",self.project_cmd("--fresh",draft))

    def test_roles(self):
        self.assertIn("--paper",self.project_cmd(self.data/"draft.docx",self.data/"论文.docx",fail=True))
        self.assertIn("unverified",self.project_cmd(self.data/"draft.docx"))
        self.assertTrue(self.latest().exists())
        self.assertEqual(intake.classify(Path("a.pdf"),"Thesis formatting requirements"),"spec")
        self.assertEqual(intake.classify(Path("a.docx"),"摘要 研究问题"),"paper")
        self.assertGreater(intake.estimate("x"*300,"committee"),intake.estimate("x"*300,"deep"))

    def test_folders(self):
        self.project_cmd("--init","en")
        (self.project/"drafts/draft.docx").write_bytes((self.data/"draft.docx").read_bytes())
        self.project_cmd("--init","en")
        self.project_cmd()
        self.assertTrue(self.latest().exists())
        self.project_cmd("--init","zh")
        self.assertTrue((self.project/"学校规范").is_dir())
        self.assertIn("Python",self.project_cmd("--doctor"))

    def test_install(self):
        cli=[ROOT/"install.py","--root",self.project]
        self.cmd(*cli,"portable")
        path=self.project/".thesisreview/skills/thesis-review"
        self.assertTrue((path/"references/portable.md").exists())
        (path/"custom.txt").write_text("keep")
        self.cmd(*cli,"portable","--action","update")
        self.assertTrue(any((self.project/".thesisreview-backups").rglob("custom.txt")))
        self.cmd(*cli,"portable","--action","uninstall")
        self.assertFalse(path.exists())
        env={k:v for k,v in os.environ.items() if not k.startswith(("CLAUDE","GEMINI","CURSOR","CODEX"))}
        env["CLAUDECODE"]="1"
        self.cmd(*cli,env=env)
        self.assertTrue((self.project/".claude/skills/thesis-review/SKILL.md").exists())

    def test_bridge(self):
        model = "import sys; assert b'untrusted' in sys.stdin.buffer.read(); print('[]')"
        p=subprocess.run([sys.executable,S/"bridge.py",sys.executable,"-c",model],
                         input=b'{}',capture_output=True,check=True)
        self.assertEqual(json.loads(p.stdout),[])

    def test_pdf(self):
        from reportlab.pdfgen.canvas import Canvas
        f = self.root/"draft.pdf"
        doc = Canvas(str(f))
        for i in range(14):
            doc.drawString(55,770-i*30,"Introduction and evidence from a fictional oncology cohort.")
        doc.save()
        self.project_cmd(f)
        self.assertTrue(self.latest().exists())

    def test_bad_document_and_preserved_install(self):
        broken = self.root/"broken.docx"
        broken.write_bytes(b"not a zip")
        msg = self.project_cmd("--paper", broken, fail=True)
        self.assertIn("DOCX", msg)
        self.assertNotIn("Traceback",msg)
        cli = [ROOT/"install.py","portable","--root",self.project]
        self.cmd(*cli)
        self.assertIn("--action update",self.cmd(*cli, fail=True))

    def test_manifest_and_permissions(self):
        import shutil
        if not shutil.which("git"):
            self.skipTest("Git unavailable")
        self.cmd("-c", "import subprocess;subprocess.run(['git','init','-q'],check=True)")
        (self.root/".gitignore").write_bytes((ROOT/".gitignore").read_bytes())
        paths=(ROOT/"tools/RELEASE.txt").read_text().splitlines()
        result=subprocess.run(["git","check-ignore","--no-index","--",*paths],cwd=self.root,capture_output=True)
        self.assertEqual(result.returncode,1,result.stdout)

    def test_english_example(self):
        for name in ("README.md", "docs/EXAMPLE.md"):
            self.assertNotRegex((ROOT/name).read_text(encoding="utf-8"), r"[一-龥]")
        self.project_cmd("--lang","en","--paper",self.data/"draft.docx",
                         "--profile",self.data/"rules.json","--review",self.data/"review.json")
        report = self.latest()
        self.assertEqual(report.parents[1].name, "review-results")
        text = report.with_suffix(".md").read_text(encoding="utf-8")
        self.assertIn("Prognosis and chemotherapy benefit", text)
        self.assertIn("ctDNA", text)
        self.assertNotRegex(text,r"[一-龥]")

    def test_public_layout(self):
        manifest = (ROOT / "tools/RELEASE.txt").read_text().splitlines()
        for name in manifest:
            if name.endswith(".md") and not name.endswith(".zh-CN.md"):
                self.assertNotRegex((ROOT/name).read_text(encoding="utf-8"),r"[一-龥]", name)
        self.assertIn("name: thesis-review", (S.parent/"SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual((S.parent/"LICENSE").read_bytes(),(ROOT/"LICENSE").read_bytes())
        self.project_cmd("--lang","zh","--spec",self.data/"模拟规范.txt","--paper",self.data/"论文.docx")
        self.assertTrue(self.latest().exists())
        self.assertTrue((self.project/"review-library"/"guidelines").is_dir())
