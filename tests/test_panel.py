import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "thesis-review/scripts"))
import panel

class PanelTest(unittest.TestCase):
    def test_protocol(self):
        mock = """import json,sys
j=json.load(sys.stdin)
assert (j['prior'] is None)==(j['phase']=='first')
if j['phase']=='chair': assert len(j['prior']['challenges'])==5
print(json.dumps([dict(study=1,verdict='partial' if j['role']=='logic' or j['phase']=='reverse' else 'supported',text=j['role'],refs=['evidence'],rationale='test')]))"""
        study = dict(study=1,claim="x",quotes={"evidence":{"quote":"test","p":1}})
        report = dict(writing=dict(claims=dict(chains=[study])),findings=[])
        for mode in panel.MODES:
            result = panel.run(report, mode, [sys.executable, "-c", mock])
            row = result["decisions"][0]
            self.assertEqual(len(row["sources"]), {"deep":2,"parallel":5,"committee":10}[mode])
            if mode == "deep":
                self.assertEqual(list(result["first"]), ["solo"])
            self.assertTrue(row["disagreement"] and row["needs_review"])
            self.assertEqual(row["verdict"], "supported" if mode=="committee" else "uncertain")

    def test_bad_refs(self):
        with self.assertRaises(ValueError):
            panel.validate([dict(study=1,verdict="partial",text="x",refs=["evidence","fake"])],
                           {"1":{"quotes":{"evidence":{}}}}, "first")
