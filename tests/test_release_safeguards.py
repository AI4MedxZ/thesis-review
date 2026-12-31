"""Release safeguards exercised in throwaway projects and synthetic documents."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "thesis-review/scripts"
sys.path.insert(0,str(S))
import environment
import intake
from private_output import protect
from release_info import VERSION


class Safeguards(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.project = self.base / "writing project"
        self.project.mkdir()
        self.data = self.base / "inputs"
        self.call(ROOT/"examples/demo.py", self.data)
        self.draft = self.data/"draft.docx"
        self.index = self.project/"review-results/latest.json"

    def call(self, *args, fail=False):
        result = subprocess.run([sys.executable,*args], cwd=self.project, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode != 0, fail, result.stderr)
        self.assertNotIn("Traceback",result.stderr)
        return result.stdout+result.stderr

    def scan(self,*args,**kwargs):
        return self.call(S/"project.py","--root", self.project, *args, **kwargs)

    def report(self):
        return Path(json.loads(self.index.read_text(encoding="utf-8"))["report"])

    @unittest.skipUnless(shutil.which("git"), "Git not installed")
    def test_user_git_project(self):
        def git(*args):
            return subprocess.check_output(["git",*args],cwd=self.project, text=True)
        git("init","-q")
        ignore = self.project/".gitignore"
        ignore.write_bytes(b"keep-user-settings\n")
        (self.project/"public.txt").write_text("visible")
        self.scan("--init","en")
        shutil.copy(self.draft,self.project/"drafts")
        shutil.copy(self.data/"模拟规范.txt",self.project/"guidelines")
        self.scan()
        self.assertTrue(self.report().exists())
        self.assertTrue(any((self.project/"review-library").rglob("*.json")))
        cli = [ROOT/"install.py","portable","--root",self.project]
        self.call(*cli)
        self.call(*cli,"--action","uninstall")
        self.assertTrue(any((self.project/".thesisreview-backups").rglob("SKILL.md")))
        listing=git("add","--dry-run",".")
        self.assertIn("public.txt",listing)
        for folder in ("review-library","review-results",".thesisreview-backups","drafts","guidelines"):
            self.assertNotIn(folder+"/",listing)
        self.assertEqual(ignore.read_bytes(),b"keep-user-settings\n")

    def test_keep_existing_ignore(self):
        path=self.project/".gitignore"
        path.write_bytes(b"*.local\n")
        with patch("sys.stderr") as err:
            protect(self.project)
        self.assertTrue(err.write.called)
        self.assertEqual(path.read_bytes(),b"*.local\n")

    def test_history_bypass(self):
        self.scan(self.draft)
        first = self.report()
        for option in (["--fresh"], ["--previous",first]):
            self.index.write_bytes(b"{broken")
            output = self.scan(*option,self.draft)
            self.assertNotIn("Unreadable revision",output)
            data=json.loads(self.report().read_text(encoding="utf-8"))
            self.assertEqual("delta" in data,option[0]=="--previous")
        self.assertTrue(first.exists())

    def test_malformed_history(self):
        self.index.parent.mkdir()
        for bad in (b"{", b'null', b'{"identity":[],"report":42}', b'\xff'):
            self.index.write_bytes(bad)
            output=self.scan(self.draft)
            self.assertIn("Unreadable revision history",output)
            self.assertTrue(self.report().is_file())

    def test_damaged_and_encrypted_pdf(self):
        from pypdf import PdfWriter
        f=self.base/"damaged.pdf"
        for raw in (b"bad",b"%PDF-1.6\ninvalid\n%%EOF"):
            f.write_bytes(raw)
            msg=self.scan("--estimate",f,fail=True)
            self.assertIn(f.name,msg)
            self.assertIn("PDF",msg)
            self.assertIn(f.name,self.scan("--spec",f,"--paper",self.draft,fail=True))
            self.assertIn(f.name,self.scan("--pdf",f,"--paper",self.draft,fail=True))
        writer=PdfWriter()
        writer.add_blank_page(width=400,height=500)
        writer.encrypt("synthetic")
        with f.open("wb") as stream:
            writer.write(stream)
        for args in (["--paper",f],["--spec",f,"--paper",self.draft],["--pdf",f,"--paper",self.draft]):
            self.assertIn("encrypted PDF",self.scan(*args,fail=True))

    def test_image_only_pdf(self):
        from reportlab.pdfgen.canvas import Canvas
        f=self.base/"scan.pdf"
        pdf=Canvas(str(f))
        pdf.rect(50,60,220,210,fill=1)
        pdf.save()
        self.assertIn("OCR",self.scan("--paper",f,fail=True))
        self.assertIn("OCR",self.scan("--spec",f,"--paper",self.draft,fail=True))

    def test_dependency_versions(self):
        for version,want in [("1.2",True),("1.2.0",True),("1.11",True),("1.1.99",False),
                             ("1.2rc1",False),("1.2.dev0",False),("1.2.post1",True),("unknown",False)]:
            self.assertEqual(environment.at_least(version,"1.2"),want)
        with patch.object(environment.metadata,"version",return_value="0.1"):
            with self.assertRaisesRegex(ValueError,"pdfplumber 0.1"):
                environment.doctor("pdf")
        with patch.object(environment.metadata,"version",side_effect=environment.metadata.PackageNotFoundError):
            with self.assertRaisesRegex(ValueError,"missing"):
                environment.doctor("comments/repair")
        with patch.object(environment,"import_module",side_effect=ImportError):
            with self.assertRaisesRegex(ValueError,"failed to import"):
                environment.doctor("pdf")

    def test_standard_library(self):
        self.assertIn("missing",self.call("-S",S/"project.py","--doctor"))
        self.call("-S",S/"project.py","--paper",self.draft)
        self.assertEqual(json.loads(self.report().read_text(encoding="utf-8"))["engine"],VERSION)

    def test_version_sync(self):
        copy=self.base/"source"
        for rel in (ROOT/"tools/RELEASE.txt").read_text().splitlines():
            p=copy/rel
            p.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/rel,p)
        entry=copy/"tools/package_release.py"
        (copy/"thesis-review/scripts/release_info.py").write_text('VERSION = "99.2.3"\n')
        p=subprocess.run([sys.executable,"-B",entry],capture_output=True, text=True)
        self.assertNotEqual(p.returncode,0)
        self.assertIn("Version mismatch",p.stderr)
        self.call("-B",entry,"--sync-version")
        self.assertIn("99.2.3", (copy/"README.zh-CN.md").read_text(encoding="utf-8"))
        self.call("-B",entry)
        self.assertTrue((copy/"dist/Thesis-Review-99.2.3.zip").is_file())
