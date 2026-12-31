import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.package_release import build


class Distribution(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        archive = build(self.base)
        with ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            z.extractall(self.base)
        self.src = self.base / archive.stem

    def cli(self, *args):
        return subprocess.run([sys.executable,*args],cwd=self.src,check=True,capture_output=True)

    def test_isolated_install(self):
        target = self.base / "new project"
        (self.src / "thesis-review" / "draft.docx").write_bytes(b"synthetic")
        args = ["install.py","codex","claude","gemini","cursor","--root",target]
        self.cli(*args)
        for folder in (".agents",".claude",".gemini",".cursor"):
            skill = target/folder/"skills"/"thesis-review"
            self.assertTrue((skill/"SKILL.md").is_file())
            self.assertFalse((skill/"draft.docx").exists())
            self.cli(skill/"scripts"/"thesis.py","--help")
        with self.assertRaises(subprocess.CalledProcessError):
            self.cli(*args)

    def test_deep_scan(self):
        self.cli("examples/demo.py","work/demo")
        self.cli("thesis-review/scripts/thesis.py","check","work/demo/论文.docx",
                 "--mode","deep","--lang","zh","-o","work/scan")
        out = self.src/"work/scan"
        report = json.loads((out/"report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["deep"]["phase"],"discovery")
        self.assertIn("scope_trace",report["deep"]["tasks"])
        self.assertTrue((out/"deep-review.json").is_file())

    def test_two_pass_protocol(self):
        from docx import Document
        doc = Document()
        passages = ["Does the model generalize across hospitals?", "We reviewed one cohort.",
                    "Hospital A reported an AUC of 0.81.", "The model performs well in all hospitals."]
        doc.add_heading("Introduction",1)
        for t in passages:
            doc.add_paragraph(t)
        doc.save(self.src/"example.docx")
        cmd=["thesis-review/scripts/thesis.py","check","example.docx","--mode","deep"]
        self.cli(*cmd,"-o","initial")
        def read(name):
            return json.loads((self.src/name).read_text(encoding="utf-8"))
        def write(name,obj):
            (self.src/name).write_text(json.dumps(obj),encoding="utf-8")
        frame=dict(subject="recurrence",approach="validation",basis="one cohort",
                   assumptions="same endpoint",scope="hospital A")
        args=dict(study=1,claim=passages[-1],frame=frame,quotes={},verdict="partial",
                  note="Only A",counter="Other hospitals were not included.")
        for p,key in enumerate(("question","method","evidence","conclusion"),2):
            args[key]=[p]
            args["quotes"][key]=dict(p=p,quote=passages[p-2])
        primary=dict(scope="synthetic",sha256=read("initial/report.json")["document"]["sha256"],
                     expected_studies=[1],arguments=[args],items=[])
        write("primary.json",primary)
        cmd+=["--review","primary.json"]
        self.cli(*cmd,"-o","first")
        supplement=read("first/deep-review.json")
        refs=[dict(p=5,quote=passages[-1],role="claim"),dict(p=4,quote=passages[2],role="evidence")]
        supplement["answers"]["claim-1"]=dict(state="checked",refs=refs,frame=frame,
            note="Partial",counter=args["counter"],verdict="partial")
        supplement["items"]=[dict(task="claim-1",paragraph=5,quote=passages[-1],issue="Scope",
             priority="P0",status="confirmed",source="P4",counter=args["counter"],refs=refs,
             advice="Limit to hospital A.")]
        write("second.json",supplement)
        cmd+=["--supplement","second.json"]
        self.cli(*cmd,"-o","merged")
        report=read("merged/report.json")
        self.assertEqual(report["deep"]["counts"]["P0"],1)
        self.assertEqual(report["deep"]["phase"],"partial")
        primary["scope"]="changed"
        write("primary.json",primary)
        with self.assertRaises(subprocess.CalledProcessError):
            self.cli(*cmd,"-o","stale")
