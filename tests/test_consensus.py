import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

S = Path(__file__).resolve().parents[1] / "thesis-review/scripts"
sys.path.insert(0, str(S))
from consensus import assemble
from deep_scan import scan


class Consensus(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.first = [base / str(i) for i in range(5)]
        self.x = [base / ("x"+str(i)) for i in range(5)]
        self.r = base / "r"
        self.r.write_text("")
        for i, p in enumerate(self.first):
            p.write_text(f"P9\tScope {i % 4}\tNarrow claim\n")
            self.x[i].write_text("1\tkeep\tP9\n")

    def test_lossless(self):
        ledger, out = assemble(self.first, self.x, self.r)
        self.assertEqual(len(out), 4)
        self.assertEqual(len(ledger), 5)
        self.assertEqual(ledger["K5:1"]["output_row"], 1)
        self.assertEqual(ledger["K1:1"]["challenge"]["reviewer"], 5)
        self.assertEqual(assemble(self.first)[1], out)

    def test_challenge(self):
        self.x[0].write_text("1\tdrop\tP8\n")
        with self.assertRaises(ValueError):
            assemble(self.first, self.x, self.r)
        self.r.write_text("K2:1\tdrop\tP8 clarifies\nK1:1\tuncertain\tP7 incomplete\n")
        ledger, out = assemble(self.first, self.x, self.r)
        self.assertEqual(len(out), 3)
        self.assertNotIn("output_row", ledger["K2:1"])
        self.assertIn("output_row", ledger["K1:1"])
        self.x[1].write_text("")
        with self.assertRaises(ValueError):
            assemble(self.first, self.x, self.r)

    def test_routing(self):
        for en, text in [(False, "入组 分层 20% 插补 分组 确认"), (True, "eligible subgroup 20% imputation groups consent")]:
            tasks = scan(dict(rows=[dict(id=1,role="body",text=text)]), {"chains":[]}, "", {}, en)[1]
            for key in "flow_balance estimand accounting analysis_path unit_map proxy_scope".split():
                self.assertEqual(tasks[key]["places"], [1])

    def test_default_and_pending(self):
        import docx
        src = self.r.with_suffix(".docx")
        d = docx.Document()
        d.add_paragraph("Evidence")
        d.save(src)
        for mode in ("deep", "parallel", "committee"):
            out = src.parent / mode
            cmd = [sys.executable, S/"thesis.py", "check", src, "-o", out]
            subprocess.run(cmd + ([] if mode=="deep" else ["--mode",mode]), check=True, capture_output=True)
            data = json.loads((out/"report.json").read_text())
            self.assertEqual(data["mode"], mode)
            self.assertEqual("panel_status" in data, mode != "deep")
