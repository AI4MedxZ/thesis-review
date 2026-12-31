import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from docx import Document
from docx.shared import Pt
from reportlab.pdfgen.canvas import Canvas

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "thesis-review" / "scripts")
)
from audit import audit
from comments import annotate
from pages import inspect_pdf
from presentation import make
from profiles import build, parse
from repair import repair
from word import language, load, sha
from workflow import prepare


class V2(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.path = self.d / "test.docx"
        d = Document()
        d.styles["Normal"].font.size = Pt(11)
        for t in [
            "Abstract",
            "We predict recurrence. Accuracy was 90%.",
            "Keywords: oncology",
            "Chapter I Introduction",
            "We aim to predict cancer recurrence.",
            "Chapter 2 Results",
            "Accuracy was 80%. Figure 9 shows the results.",
            "Figure 1. Training distribution",
            "The model is universally applicable.",
            "Bibliography",
            "[1] Test.",
        ]:
            d.add_paragraph(t)
        d.save(self.path)
        self.doc = load(self.path)
        self.spec = self.d / "style.txt"
        self.spec.write_text(
            "Body text: Times New Roman, 12 pt, double-spaced.\nAbstract must not exceed 4 words.\nInclude a discussion of bias.",
            encoding="utf-8",
        )
        self.pack = build([self.spec], None, [])
        for r in self.pack["rules"]:
            r["status"] = "required"

    def result(
        self,
        path=None,
        prev=None,
        review=None,
        mode="full",
        decisions=None,
        visual=None,
    ):
        path = path or self.path
        doc = load(path)
        rep = audit(doc, self.pack, review)
        return prepare(
            doc,
            path,
            rep,
            self.pack,
            review,
            mode,
            "auto",
            prev,
            decisions or {},
            visual,
        )

    def test_english(self):
        self.assertEqual(language(self.doc), "en")
        self.assertEqual(
            [r["role"] for r in self.doc["rows"]],
            [
                "title",
                "english",
                "keywords",
                "h1",
                "body",
                "h1",
                "body",
                "figure",
                "body",
                "title",
                "ref",
            ],
        )
        rep = self.result()
        text, cov = make(rep)
        self.assertIn("Figure 9 has no matching caption", text)
        self.assertIn("Check metric values", text)
        self.assertIn("Maximum abstract words", text)
        self.assertNotRegex(text + cov, r"[\u4e00-\u9fff]")
        self.assertEqual(rep["ledger"]["open_lines"], 3)
        self.assertIn("Include a discussion", cov)

    def test_mixed_abstracts(self):
        d = Document(self.path)
        d.paragraphs[0].insert_paragraph_before("摘要")
        d.paragraphs[1].insert_paragraph_before("准确率为98%。")
        d.save(self.path)
        self.assertIn(
            "中英文摘要百分数不一致", [f["issue"] for f in self.result()["findings"]]
        )

    def test_english_rules(self):
        self.assertIn(("page", "left", 25.4), list(parse("All margins: 1 inch")))
        self.assertIn(
            ("h1", "size", 14), list(parse("Chapter titles: 14-point Arial, bold"))
        )
        self.assertIn(("body", "digits", "Arial"), list(parse("正文数字使用Arial")))
        self.assertIn(
            ("doc", "english_min", 150), list(parse("Abstract: 150–250 words"))
        )

    def test_cache(self):
        pack = build([], self.path, [self.path], self.d / "cache")
        with patch("profiles.load", side_effect=AssertionError):
            reused = build([], self.path, [self.path], self.d / "cache")
        self.assertEqual(pack, reused)
        self.assertTrue(pack["samples"][0]["cues"]["objective"])

    def test_comments(self):
        d = Document(self.path)
        d.add_comment(d.paragraphs[0].runs[0], "Original note", author="Teacher")
        d.save(self.path)
        rep = self.result()
        copy = self.d / "notes.docx"
        stats = annotate(self.path, rep, copy)
        self.assertTrue(stats["comments"])
        self.assertEqual(sha(self.path), rep["document"]["sha256"])
        new = Document(copy)
        self.assertEqual(next(iter(new.comments)).text, "Original note")
        self.assertEqual(
            [p.text for p in d.paragraphs], [p.text for p in new.paragraphs]
        )
        with self.assertRaises(ValueError):
            annotate(copy, rep, self.d / "bad.docx")

    def test_groups_and_versions(self):
        rep = self.result()
        group = next(g for g in rep["groups"] if len(g["fixable"]) > 1)
        out = self.d / "changed.docx"
        repair(self.path, self.pack, rep, group["fixable"], out)
        second = self.result(path=out, prev=rep, mode="recheck")
        self.assertEqual(
            set(second["delta"]["groups"]["resolved"]), set(group["fixable"])
        )
        self.assertFalse(second["delta"]["changed"])
        d = Document(out)
        d.paragraphs[4].text = "New study question."
        d.save(out)
        changed = self.result(path=out, prev=rep)
        self.assertIn("Chapter I Introduction", changed["delta"]["changed"])
        self.assertIn("recheck", changed["delta"]["groups"])

    def test_accept_and_stale_review(self):
        rep = self.result()
        follow = self.result(prev=rep, decisions={"F0001": "Verified"})
        self.assertEqual(follow["delta"]["groups"]["accepted"], ["F0001"])
        with self.assertRaises(ValueError):
            self.result(
                review={
                    "sha256": sha(self.path),
                    "items": [],
                    "clause_review": {
                        "C0001": {"status": "reviewed", "evidence": "P2"}
                    },
                    "rules_digest": "old",
                }
            )

    def test_visual(self):
        pdf = self.d / "layout.pdf"
        c = Canvas(str(pdf))
        for i, r in enumerate(self.doc["rows"]):
            if i == 4:
                c.showPage()
            c.drawString(40, 765 - 24 * i, r["text"])
        c.showPage()
        c.showPage()
        c.save()
        check = inspect_pdf(pdf, self.doc, self.d / "vis")
        self.assertEqual(check["anchors"]["5"], 2)
        self.assertTrue((self.d / "vis/pages/0003.png").exists())
        self.assertTrue(
            {"possible_orphan_heading", "blank_or_graphics_only"}.issubset(
                {f["code"] for f in check["flags"]}
            )
        )
        rev = {
            "sha256": sha(self.path),
            "items": [],
            "visual_review": {"sha256": sha(pdf), "pages": [1], "notes": "p1"},
        }
        self.assertIn(
            "page_review", self.result(review=rev, visual=check)["pending_checks"]
        )

    def test_blind_and_final(self):
        self.assertIn("blind_review", self.result(mode="blind")["pending_checks"])
        self.assertIn("page_review", self.result(mode="final")["pending_checks"])
        self.assertNotIn("写作建议", self.result(mode="format")["counts"])
        with self.assertRaises(ValueError):
            self.result(
                review={
                    "sha256": sha(self.path),
                    "items": [],
                    "arguments": [{"question": [90]}],
                }
            )
