import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"thesis-review"/"scripts"))
from deep_scan import scan


class ScopePrompts(unittest.TestCase):
    def tasks(self,text,en=False):
        rows=[dict(id=1,role="front",text="Title"),dict(id=2,role="body",text=text),
              dict(id=3,role="ref",text="clinical utility across regions")]
        return scan(dict(rows=rows),dict(chains=[]),"",{},en)[1]

    def test_chinese(self):
        t=self.tasks("本文比较不同地区的可行性。")
        self.assertEqual(t["scope_trace"]["cover_candidates"],[1])
        for key in ("joint_scope","application"):
            self.assertEqual(t[key]["places"],[2])

    def test_english(self):
        t=self.tasks("This study compares implementation across regions.",True)
        self.assertIn("observed",t["application"]["prompt"])
        self.assertEqual(t["joint_scope"]["places"],[2])

    def test_optional(self):
        t=self.tasks("古籍校注。")
        self.assertIn("scope_trace",t)
        self.assertNotIn("joint_scope",t)
        self.assertNotIn("application",t)
