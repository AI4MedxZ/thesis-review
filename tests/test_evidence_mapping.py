"""Portable regression tests. All fixtures are synthetic."""

from pathlib import Path
import tempfile, unittest, sys, json, subprocess
from decimal import Decimal
from xml.etree import ElementTree as E
from docx import Document

S = Path(__file__).resolve().parents[1] / "thesis-review" / "scripts"
sys.path.insert(0, str(S))
from word import W, load, sha
from numbering import Numbering
from pagination import compare
from research import mapping, measurements, patterns, crosscheck, compare_patterns
from profiles import fingerprint


def row(p, role, text):
    return {"id": p, "role": role, "text": text}


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)

    def test_word_label(self):
        node = lambda root, tag, value: E.SubElement(root, W + tag, {W + "val": value})
        root = E.Element(W + "numbering")
        a = E.SubElement(root, W + "abstractNum", {W + "abstractNumId": "9"})
        for i, pat in enumerate(["%1", "%1.%2"]):
            l = E.SubElement(a, W + "lvl", {W + "ilvl": str(i)})
            node(l, "start", "1")
            node(l, "numFmt", "decimal")
            node(l, "lvlText", pat)
            node(l, "pStyle", "s" + str(i))
        n = E.SubElement(root, W + "num", {W + "numId": "3"})
        node(n, "abstractNumId", "9")
        node(
            E.SubElement(n, W + "lvlOverride", {W + "ilvl": "0"}), "startOverride", "4"
        )
        styles = {"s0": E.Element("style"), "s1": E.Element("style")}
        c = Numbering(root, styles)
        self.assertEqual(
            [c.resolve("s" + str(i), None, "title")["label"] for i in [0, 1, 1, 0, 1]],
            ["4", "4.1", "4.2", "5", "5.1"],
        )
        pp = E.Element("pPr")
        node(E.SubElement(pp, W + "numPr"), "numId", "0")
        self.assertIsNone(c.resolve("s0", pp, "title"))

    def test_index_states(self):
        d = dict(
            rows=[
                row(1, "toc", "1 Methods 8"),
                row(2, "toc", "Table 2. Numbers 2"),
                row(3, "toc", "3 Unseen 9"),
            ]
        )
        v = compare(
            d,
            [
                "1 Methods ... 1 Table 2. Numbers ... 1 3 Unseen ... 9",
                "1 1 Methods",
                "2 Table 2. Numbers",
            ],
            [0] * 3,
        )
        self.assertEqual(
            v["counts"], dict(cache_changed=1, export_mismatch=1, unknown=1)
        )
        self.assertEqual(v["index"][1]["physical"], 3)

    def test_figures_and_legends(self):
        d = dict(
            rows=[
                row(2, "figure", "图1 主图"),
                row(3, "body", "（A）分面说明"),
                row(6, "figure", "Figure 2. Example"),
            ],
            picture_paragraphs=[1, 5],
        )
        x = compare(
            d,
            ["1 图1 主图", "2 （A）分面说明", "3 Diagram", "4 Figure 2. Example"],
            [1, 0, 1, 0],
        )
        self.assertEqual(
            [z["issues"] for z in x["figures"]], [["caption_legend"], ["image_caption"]]
        )
        self.assertFalse(
            compare(d, ["图1 主图 （A）分面说明", "Figure 2. Example"], [0, 0])[
                "figures"
            ][1]["issues"]
        )

    def paper(self):
        f = self.folder / "demo.docx"
        d = Document()
        d.add_heading("摘要：研究一正确率为84.5%，研究二正确率为76.5%。", 1)
        d.add_heading("Abstract: Study 1 achieved 84.5% and Study 2 achieved 76.9%.", 1)
        for i, (tag, value) in enumerate([("一", "84.5%"), ("二", "76.5%")], 1):
            d.add_heading(f"第{tag}章 研究{tag}", 1)
            d.add_heading("研究方法", 2)
            d.add_paragraph("采用常规方法。")
            d.add_heading("研究结果", 2)
            d.add_paragraph("正确率为" + value + "，见表" + str(i) + "。")
            d.add_paragraph("表" + str(i) + " 数据")
            table = d.add_table(rows=2, cols=2)
            table.cell(1, 1).text = value
        d.add_heading("综合讨论", 1)
        d.save(f)
        return f

    def test_bilingual_same_paragraph_and_nested_study(self):
        d = load(self.paper())
        m, s = mapping(d["rows"])
        self.assertEqual(len(m), 2)
        self.assertEqual(m[1]["positions"]["result"], [12])
        self.assertEqual(m[0]["missing"], ["discussion"])
        links = crosscheck(d, s)["links"]
        self.assertEqual(len(links), 3)
        self.assertEqual(links[0]["cells"][0]["row"], 2)
        self.assertEqual(links[1]["cells"][0]["table"], "2")
        self.assertEqual(links[1]["missing"], ["english"])
        self.assertEqual(links[2]["missing"], ["abstract"])
        self.assertEqual(links[2]["cells"], [])

    def test_table_numbers_and_ci(self):
        self.assertEqual(
            list(measurements("研究一正确率为84.5%（见表2.1），95% CI 80.4%–88.6%。")),
            [(Decimal("84.5"), True)],
        )
        self.assertFalse(patterns([row(1, "body", "结果见表2.1。")], [])["table_links"])
        self.assertEqual(patterns([row(3, "h1", "综合讨论")], [])["integration"], [3])

    def test_denominators_and_mixed_tests(self):
        rows = [
            row(1, "h1", "Methods"),
            row(2, "body", "Significance at P < 0.05."),
            row(3, "h1", "Results"),
            row(4, "body", "All except group B (Table 1)."),
            row(5, "table", "Table 1. Scores"),
            row(6, "english", "Scores of 0.71 and 0.81."),
            row(7, "german", "Werte 0,71 und 0,81."),
        ]
        data = [
            ["n=2,333", ""],
            ["A", "0.71", "P=0.01", "P=0.4"],
            ["n=300", ""],
            ["B", "0.81"],
        ]
        q = crosscheck(
            dict(rows=rows, table_data=[dict(caption=5, cells=data)]), mapping(rows)[1]
        )
        self.assertEqual(q["mixed"][0]["exception"], [4])
        self.assertEqual(q["denominators"][0]["unmentioned"], ["2333", "300"])
        self.assertTrue(all(not x["missing"] for x in q["links"]))

    def test_pattern_reuse_and_exclusion(self):
        a = fingerprint(load(self.paper()))
        b = dict(a, sha256="other")
        c = dict(a, sha256="foreign", language="fr")
        self.assertTrue(all(x["total"] == 1 for x in compare_patterns(a, [a, b, b, c])))
        self.assertTrue(all(not x["sources"] for x in compare_patterns(a, [a])))

    def test_cli_no_word_pdf(self):
        f = self.paper()
        before = sha(f)
        path = self.folder / "run"
        subprocess.run(
            [
                sys.executable,
                str(S / "thesis.py"),
                "check",
                str(f),
                "--lang",
                "en",
                "-o",
                str(path),
            ],
            check=True,
            capture_output=True,
        )
        r = json.loads((path / "report.json").read_text())
        from release_info import VERSION
        self.assertEqual(r["engine"], VERSION)
        self.assertIn("page_review", r["pending_checks"])
        self.assertIn("quantity_review", r["pending_checks"])
        self.assertTrue((path / r["evidence_file"]).is_file())
        self.assertEqual(sha(f), before)
