import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "thesis-review/scripts"), str(ROOT / "examples")]
from audit import audit, markdown
from demo import create
from profiles import active, build, read, validate
from repair import repair
from word import W, load, sha


def rule(role, key, value, status="required"):
    return {
        "role": role,
        "key": key,
        "value": value,
        "status": status,
        "source": "测试条款",
    }


class Checks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        create(self.d)
        self.src = self.d / "论文.docx"
        self.copy = self.d / "副本.docx"
        self.pack = read(self.d / "模拟规则.json")
        self.doc = load(self.src)

    def test_inheritance_and_mixed_runs(self):
        rep = audit(self.doc, self.pack)
        self.assertEqual(rep["counts"]["校规差异"], 3)
        f = rep["findings"][0]
        self.assertEqual(
            (f["paragraph"], f["runs"], f["actual"], f["expected"]), (6, [2], 10.5, 12)
        )
        self.assertEqual(rep["counts"]["待复核"], 1)
        self.assertIn("模拟规范.txt 第1行", markdown(rep))
        self.assertEqual(rep["counts"]["写作建议"], 2)
        self.assertTrue(any("文献 [3]" in f["issue"] for f in rep["findings"]))

    def test_template_sample_and_candidate(self):
        pack = build(
            [self.d / "模拟规范.txt"], self.d / "模板.docx", [self.d / "样文.docx"] * 2
        )
        self.assertEqual(len(pack["samples"]), 1)
        self.assertEqual(len(pack["pending"]), 1)
        result = audit(self.doc, pack)
        self.assertNotIn("校规差异", result["counts"])
        self.assertEqual(result["counts"]["样文建议"], 2)
        self.assertTrue(any(r["status"] == "template" for r in pack["rules"]))
        self.assertFalse(any(f.get("fixable") for f in result["findings"]))

    def test_conflict(self):
        self.pack["rules"].append(rule("body", "size", 14))
        rules, notes = active(self.pack)
        self.assertTrue(notes)
        self.assertFalse(any(r["key"] == "size" for r in rules))
        self.pack["rules"][-1]["status"] = "template"
        self.assertEqual(
            next(r for r in active(self.pack)[0] if r["key"] == "size")["value"], 12
        )

    def test_unknown_rule(self):
        for r in [
            rule("body", "size", "小四"),
            rule("h4", "size", 12),
            rule("body", "line", "随意"),
            rule("page", "top", -1),
        ]:
            with self.assertRaises(ValueError):
                validate({"version": 1, "rules": [r]})

    def test_review_and_overrides(self):
        item = {
            "paragraph": 7,
            "quote": "显著降低",
            "issue": "缺少指标",
            "advice": "补充基线",
            "source": "P6",
        }
        review = {"sha256": sha(self.src), "items": [item]}
        self.assertEqual(audit(self.doc, self.pack, review)["counts"]["审阅意见"], 1)
        item["quote"] = "不存在的原句"
        with self.assertRaises(ValueError):
            audit(self.doc, self.pack, review)
        review["sha256"] = "old"
        with self.assertRaises(ValueError):
            audit(self.doc, self.pack, review)
        self.pack["overrides"] = {"sha256": self.doc["sha256"], "roles": {"7": "other"}}
        self.assertEqual(audit(self.doc, self.pack)["counts"]["校规差异"], 2)
        self.pack["overrides"]["sha256"] = "stale"
        with self.assertRaises(ValueError):
            audit(self.doc, self.pack)

    def test_repair(self):
        rep = audit(self.doc, self.pack)
        repair(self.src, self.pack, rep, ["F0001"], self.copy)
        self.assertEqual(sha(self.src), self.doc["sha256"])
        result = audit(load(self.copy), self.pack)
        self.assertEqual(result["counts"]["校规差异"], 2)
        self.assertNotIn("待复核", result["counts"])
        self.assertEqual(Document(self.copy).tables[0].cell(0, 1).text, "2.14（1.28–3.58）")
        with ZipFile(self.src) as z, ZipFile(self.copy) as c:
            for n in z.namelist():
                if n != "word/document.xml":
                    self.assertEqual(z.read(n), c.read(n))
                else:
                    self.assertEqual(
                        [x.text for x in ET.fromstring(z.read(n)).iter(W + "t")],
                        [x.text for x in ET.fromstring(c.read(n)).iter(W + "t")],
                    )
        with self.assertRaises(FileExistsError):
            repair(self.src, self.pack, rep, ["F0001"], self.src)
        with self.assertRaises(ValueError):
            repair(self.src, self.pack, rep, ["F0002"], self.copy)
        with self.assertRaises(ValueError):
            repair(self.copy, self.pack, rep, ["F0001"], self.src)

    def test_font_change_and_revision(self):
        d = Document(self.src)
        r = d.paragraphs[5].runs[1]
        r.font.name = "Arial"
        r._r.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
        d.save(self.src)
        a = audit(load(self.src), self.pack)
        self.assertEqual(a["findings"][0]["key"], "cn")
        repair(self.src, self.pack, a, ["F0001"], self.copy)
        self.assertEqual(Document(self.copy).paragraphs[5].runs[1].font.name, "Arial")
        d.paragraphs[5]._p.append(OxmlElement("w:ins"))
        d.save(self.src)
        self.assertFalse(
            any(f.get("fixable") for f in audit(load(self.src), self.pack)["findings"])
        )

    def test_outline_toc_fields_and_sections(self):
        d = Document()
        d.add_heading("目 录", 1)
        p = d.add_paragraph("第一章 绪论 1")
        s = d.styles.add_style("TOC 1", 1)
        p.style = s
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), ' TOC \\o "1-3" ')
        p._p.append(fld)
        d.add_heading("第一章 绪论", 1)
        d.add_heading("1.1.1 标题", 3)
        d.add_paragraph("图 1-1 结构图")
        d.add_paragraph("图 1-1 表明该方法可以用于本例。")
        d.sections[0].left_margin = Mm(30)
        d.add_section().left_margin = Mm(20)
        d.save(self.src)
        doc = load(self.src)
        self.assertTrue(doc["toc"])
        self.assertEqual(
            [r["role"] for r in doc["rows"]],
            ["title", "toc", "h1", "h3", "figure", "body"],
        )
        rep = audit(
            doc,
            {
                "version": 1,
                "rules": [rule("page", "left", 30), rule("doc", "toc", True)],
            },
        )
        self.assertEqual(rep["counts"], {"校规差异": 1, "结构提示": 1})
        self.assertEqual(rep["findings"][0]["location"], "第 2 节")

    def test_fixed_spacing_and_unknown_font(self):
        d = Document()
        d.add_heading("第 1 章 引言", 1)
        d.add_paragraph("段落。").paragraph_format.line_spacing = Pt(20)
        d.save(self.src)
        rep = audit(
            load(self.src),
            {
                "version": 1,
                "rules": [rule("body", "line", "固定20磅"), rule("body", "cn", "宋体")],
            },
        )
        self.assertEqual(rep["counts"], {"待复核": 1})

    def test_input_rejection(self):
        with self.assertRaises(ValueError):
            load(self.d / "模拟规范.txt")
        d = Document()
        d.save(self.src)
        with self.assertRaises(ValueError):
            load(self.src)

    def test_fragment_and_merge(self):
        review = {
            "sha256": sha(self.src),
            "items": [
                {
                    "paragraph": 7,
                    "quote": "显著降低",
                    "issue": "证据不足",
                    "advice": "补充基线",
                    "source": "P6",
                    "addresses": ["核查效果判断的依据"],
                }
            ],
        }
        rep = audit(self.doc, self.pack, review)
        self.assertIn("「312 例Ⅱ期结肠癌患者」", markdown(rep))
        self.assertEqual(len(rep["merged"]), 1)
        self.assertEqual(rep["counts"]["写作建议"], 1)
        review["items"][0]["addresses"] = ["正文 · 行距"]
        with self.assertRaises(ValueError):
            audit(self.doc, self.pack, review)

    def test_docx_spec(self):
        d = Document()
        d.add_paragraph("一级标题：黑体，小二号，居中。")
        d.add_paragraph("正文：宋体，五号，固定行距20磅。")
        d.add_paragraph("正文建议采用楷体或黑体。")
        d.save(self.copy)
        pack = build([self.copy], None, [])
        self.assertEqual(len(pack["pending"]), 1)
        self.assertIn(
            ("body", "line", "固定20磅"),
            [(r["role"], r["key"], r["value"]) for r in pack["rules"]],
        )
        self.assertIn(
            ("h1", "size", 18),
            [(r["role"], r["key"], r["value"]) for r in pack["rules"]],
        )


if __name__ == "__main__":
    unittest.main()
