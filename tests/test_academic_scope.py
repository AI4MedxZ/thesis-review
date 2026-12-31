"""Regression tests for the public entry points and academic checks."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen.canvas import Canvas

SKILL = Path(__file__).resolve().parents[1] / "thesis-review"
sys.path.insert(0, str(SKILL / "scripts"))
from audit import audit
from comments import annotate
from consistency import quantities
from institution import ai_draft, choose, evidence
from presentation import make
from profiles import build, parse
from repair import repair
from word import classify, load, sha
from workflow import prepare


class VersionThree(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.catalog = self.d / "synthetic.json"
        self.ctx = {
            "school": "Example University",
            "faculty": "Faculty of Health",
            "degree": "PhD",
            "type": "monograph",
            "language": "en",
            "submission_date": "2026-12-01",
        }

        scope = {k:v for k,v in self.ctx.items() if k != "submission_date"}
        policy = dict(summaries={k:dict(source="Example summary policy", max_pages=2)
                                 for k in ("english","german")},
                      ai=dict(source="Example policy",markers=["AI statement"],
                              used="List assistance",unused="Confirm no use"))
        profiles = [
            dict(version=1, rules=[], policy=policy,
                 applicability={**scope,"edition":edition,"from":start,"until":end})
            for edition,start,end in (("B","2026-11-01","2027-10-31"),
                                      ("A","2025-11-01","2026-10-31"))
        ]
        self.catalog.write_text(json.dumps(dict(profiles=profiles)))

    def pick(self, **changes):
        file = self.d / "context.json"
        file.write_text(json.dumps({**self.ctx, **changes}))
        return choose(self.catalog, file)

    def paper(self, lines):
        path = self.d / "word.docx"
        d = Document()
        for line in lines:
            d.add_paragraph(line)
        d.save(path)
        return load(path)

    def pdf(self, path):
        c = Canvas(str(path), pagesize=A4)
        for i, lines in enumerate(
            [
                ["Introduction", "A body sentence.", "Table 1. Patient characteristics"],
                ["5 Summary", "5.1 English summary", "This study compares cases."],
                [
                    "5.2 Deutsche Zusammenfassung",
                    "In dieser Studie wurden Daten erhoben.",
                ],
                ["6 References", "[1] Test."],
            ]
        ):
            if i == 3:
                c.setPageSize(landscape(A4))
            for j, s in enumerate(lines):
                c.setFont(
                    "Helvetica-Bold" if j == 0 or s.startswith("5.1") else "Helvetica",
                    14 if j == 0 else 11,
                )
                c.drawString(40, 510 - j * 22, s)
            c.showPage()
        c.save()

    def test_matching(self):
        self.assertEqual(
            self.pick(submission_date="2026-10-31")["applicability"]["edition"], "A"
        )
        self.assertEqual(
            self.pick(submission_date="2026-11-01")["applicability"]["edition"], "B"
        )
        self.assertTrue(self.pick(review_date="2026-09-10")["selection"]["simulation"])
        for ctx in (
            {"faculty": "Faculty of Arts"},
            {"type": "cumulative"},
            {"submission_date": "2020-01-01"},
            {"degree": "MA"},
            {"language": "de"},
        ):
            with self.assertRaises(ValueError):
                self.pick(**ctx)
        data = json.loads(self.catalog.read_text())
        data["profiles"].append(data["profiles"][0])
        self.catalog = self.d / "duplicate.json"
        self.catalog.write_text(json.dumps(data))
        with self.assertRaises(ValueError):
            self.pick()

    def test_candidate_context(self):
        for line in (
            "doi: 10.1126/science.aaa4903.",
            "An incidental aaa4903",
            "The use of references is only justified in rare cases.",
            "No formal requirements for body text: 12 pt.",
            "正文不作要求，小四",
        ):
            self.assertFalse(list(parse(line)))
        self.assertIn(
            ("body", "align", "both"), list(parse("Body text must be fully justified."))
        )
        self.assertEqual(len(list(parse("Print on DIN A4 paper."))), 2)
        src = self.d / "a.txt"
        src.write_text("Body text must be 12 pt\nexcept for quotes.")
        p = build([src], None, [])
        self.assertFalse(p["rules"])
        self.assertIn("except", p["clauses"][0]["context"])

    def test_word_roles_and_variants(self):
        d = self.paper(
            [
                "Contents",
                "Figure 1. Title .... 3",
                "1 Introduction",
                "Table 14. List of patient groups",
                "Table 14 presents findings.",
                "Figure 1. Results",
                "Figure 1 shows a trend.",
                "5 Summary (English)",
                "Short summary here.",
                "5.1 German Summary",
                "Der Text ist kurz.",
                "6 References",
                "[1] Test.",
            ]
        )
        r = audit(d, self.pick())
        self.assertEqual(r["roles"]["german"], 1)
        self.assertEqual(r["roles"]["english"], 1)
        self.assertEqual(r["roles"]["table"], 1)
        self.assertEqual(r["roles"]["figure"], 1)
        self.assertNotIn("结构提示", r["counts"])
        self.assertEqual(
            classify("5.1 Summary (German)", "", None, "body")[1], "german"
        )
        self.assertEqual(
            classify("Table 1. List of studies", "Normal", None, "body")[0], "table"
        )
        self.assertEqual(
            classify("Appendix 3. In this example we ...", "Normal", None, "body")[0],
            "body",
        )

    def test_injected_errors(self):
        for text, signal in [
            (["Figure 1. A", "Figure 1. B"], "题注编号可能重复"),
            (["Table 14 shows data."], "表 14 未匹配到题注"),
            (["2.3.4 Topic"], "标题层级可能跳级"),
            (["See [100,250].", "References", "[1] Test."], "未匹配到文献 [250]"),
        ]:
            d = self.paper(["1 Introduction"] + text)
            self.assertIn(
                signal, [x["issue"] for x in audit(d, build([], None, []))["findings"]]
            )
        d = self.paper(
            ["1 Introduction", "Range ∈ [10,250]. See [1].", "References", "[1] Test."]
        )
        self.assertFalse(audit(d, build([], None, []))["findings"])

    def test_bound_roles(self):
        d = self.paper(["1 Introduction", "A paragraph.", "A section", "A result."])
        p = {
            "version": 1,
            "rules": [],
            "overrides": {"sha256": d["sha256"], "roles": {"3": "h1", "4": "english"}},
        }
        r = audit(d, p)
        prepare(d, "", r, p, None, "full", "en", None, {}, None)
        self.assertEqual(r["roles"], r["profile"]["roles"])
        self.assertIn("A section", r["sections"])
        self.assertEqual(r["profile"]["abstract_words"], 2)
        self.assertEqual(len(r["profile"]["chapters"]), 2)
        self.assertEqual(d["rows"][2]["role"], "body")

    def test_quantities(self):
        d = self.paper(
            [
                "1 Introduction",
                "分析五项指标",
                "5 Summary",
                "We found 6 indicators.",
                "5.2 Zusammenfassung",
                "Wir fanden 6 Indikatoren.",
            ]
        )
        found = quantities(
            d["rows"],
            {
                "quantities": [
                    {
                        "name": "Indicators",
                        "aliases": ["指标", "indicators", "Indikatoren"],
                    }
                ]
            },
        )
        self.assertEqual([x["value"] for x in found[0]["hits"]], [5, 6, 6])
        self.assertTrue(found[0]["mismatch"])
        q = quantities(
            self.paper(
                [
                    "1 Methods",
                    "Included 18 types.",
                    "5 Summary",
                    "Of 18 types, signals appeared in 4 types.",
                ]
            )["rows"],
            {
                "quantities": [
                    {
                        "name": "types",
                        "aliases": ["types"],
                        "qualifiers": {"subset": ["appeared in"]},
                    }
                ]
            },
        )
        self.assertEqual(len(q), 2)
        self.assertFalse(any(g["mismatch"] for g in q))

    def test_pdf_roundtrip(self):
        path = self.d / "paper.pdf"
        self.pdf(path)
        before = sha(path)
        d = load(path)
        self.assertEqual(d["format"], "pdf")
        self.assertTrue(all("page" in r and len(r["bbox"]) == 4 for r in d["rows"]))
        p = self.pick()
        r = audit(d, p)
        self.assertFalse(r["counts"].get("校规差异"))
        self.assertEqual(
            next(x for x in evidence(d, p) if x["check"] == "german summary")["pages"],
            [3],
        )
        p["rules"].append(
            {
                "role": "body",
                "key": "size",
                "value": 11,
                "source": "test",
                "status": "required",
            }
        )
        self.assertEqual(audit(d, p)["coverage"][-1]["unknown"], 1)
        dest = self.d / "out.docx"
        with self.assertRaises(ValueError):
            annotate(path, r, dest)
        with self.assertRaises(ValueError):
            repair(path, p, r, [], dest)
        self.assertFalse(dest.exists())
        self.assertEqual(sha(path), before)

    def test_pdf_template_and_sample(self):
        path = self.d / "template.pdf"
        self.pdf(path)
        pack = build([], path, [path, path])
        self.assertEqual(len(pack["sources"][0]["pages"]), 4)
        self.assertFalse(pack["rules"])
        self.assertEqual(len(pack["samples"]), 1)
        self.assertEqual(pack["samples"][0]["summary_pages"]["german"], [3])

    def test_generated_draft(self):
        pack = self.pick()
        s = ai_draft(
            pack,
            {},
            {
                "ai_log": [
                    {
                        "tool": "Tool A",
                        "version": "V",
                        "purpose": "Spelling",
                        "sections": "Ch.1",
                        "validation": "diff",
                    }
                ]
            },
            "en",
        )
        self.assertIn("Tool A | V | Spelling | Ch.1 | diff", s)
        self.assertIn("Example policy", s)
        self.assertIsNone(ai_draft({}, {}, None, "zh"))

    def test_stale_review(self):
        d = self.paper(["1 Introduction", "Test."])
        p = self.pick()
        r = audit(d, p)
        prepare(d, "", r, p, None, "full", "en", None, {}, None)
        old = self.pick(submission_date="2026-10-31")
        review = {"sha256": d["sha256"], "rules_digest": r["rules_digest"], "items": []}
        with self.assertRaises(ValueError):
            prepare(
                d, "", audit(d, old, review), old, review, "full", "en", None, {}, None
            )

    def test_project_pdf(self):
        (self.d / "drafts").mkdir()
        self.pdf(self.d / "drafts/thesis.pdf")
        self.pick()
        subprocess.run(
            [
                sys.executable,
                str(SKILL / "scripts/project.py"),
                "--root",
                str(self.d),
                "--profile",
                str(self.catalog),
                "--context",
                str(self.d / "context.json"),
                "--mode",
                "final",
            ],
            check=True,
            capture_output=True,
        )
        pointer = json.loads((self.d / "review-results/latest.json").read_text())
        report = Path(pointer["report"])
        r = json.loads(report.read_text())
        self.assertTrue(r["visual"]["direct"])
        self.assertEqual(len(list((report.parent / "pages").glob("*.png"))), 4)
        self.assertTrue((report.parent / "ai-use-draft.md").exists())
        self.assertEqual(r["profile"]["summary_pages"]["english"], [2])
        self.assertIn("Read-only PDF", make(r)[0])
