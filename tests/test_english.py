import sys
import unittest
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"thesis-review"/"scripts"))
from word import classify
from logic import threshold_conflict


class EnglishReview(unittest.TestCase):
    def test_bibliography(self):
        self.assertEqual(classify("8. References list","heading 1",0,"german"),("h1","ref"))
        self.assertEqual(classify("Author (2001). Title.","EndNote Bibliography",None,"body")[0],"ref")
        self.assertEqual(classify("References to earlier chapters","Normal",None,"body")[0],"body")

    def test_captions(self):
        for v in ("provides","evaluates","displays","compares"):
            self.assertEqual(classify("Figure 8 "+v+" the totals.","Normal",None,"body")[0],"body")
        self.assertEqual(classify("Table3. Monthly totals","Normal",None,"body")[0],"table")
        self.assertEqual(classify("Figure 8. Monthly totals","caption",None,"body")[0],"figure")
        self.assertEqual(classify("Appendix 7. Monthly totals","caption",1,"other")[0],"title")

    def test_contrasts(self):
        limit=Decimal("0.05")
        self.assertFalse(threshold_conflict("Significant for A (p=0.01) but not B (p=0.32)",limit))
        self.assertTrue(threshold_conflict("Not significant for A (p=0.3) but significant for B (p=0.4)",limit))
        self.assertTrue(threshold_conflict("显著提高 (P=0.22)，但样本有限",limit))
