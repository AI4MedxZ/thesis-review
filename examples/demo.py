"""Build synthetic Word files for a reproducible trial. Never read a user's draft."""

import json
import sys
from pathlib import Path

try:
    from docx import Document
except ImportError:
    raise SystemExit("Demo needs python-docx. Use the full installation Python or run python -m pip install -r tools/requirements-dev.txt in a virtual environment.")
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.shared import Mm, Pt


def create(folder):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    spec = "正文：宋体，小四号，1.5倍行距，首行缩进2字符。\n页边距：左30毫米。\n摘要中应概述研究问题和主要发现。"
    (folder / "模拟规范.txt").write_text(spec, encoding="utf-8")
    english=Document()
    english.styles["Normal"].paragraph_format.line_spacing=1.5
    english.add_heading("Introduction",1)
    english.add_paragraph("Is postoperative circulating tumor DNA (ctDNA) associated with recurrence after resection of stage II colon cancer?")
    english.add_heading("Methods",1)
    english.add_paragraph("We retrospectively studied 312 patients with resected stage II colon cancer. A Cox model compared recurrence by postoperative ctDNA status, adjusting for age, T stage and adjuvant chemotherapy.")
    english.add_heading("Results",1)
    english.add_paragraph("During follow-up, 64 patients experienced recurrence. The adjusted hazard ratio for detectable versus undetectable ctDNA was 2.14 (95% CI 1.28–3.58).")
    english.add_heading("Discussion",1)
    english.add_paragraph("Patients with detectable postoperative ctDNA derive greater benefit from adjuvant chemotherapy [3].")
    english.add_heading("References",1)
    english.add_paragraph("[1] Fictional reference for this demonstration.")
    english.paragraphs[5].paragraph_format.line_spacing=1.0
    english.save(folder / "draft.docx")
    from hashlib import sha256
    sample=dict(sha256=sha256((folder/"draft.docx").read_bytes()).hexdigest(),
                scope="Synthetic teaching example",items=[
                    dict(paragraph=8,quote="Patients with detectable postoperative ctDNA derive greater benefit from adjuvant chemotherapy",
                         issue="Prognosis and chemotherapy benefit",
                         advice="The hazard ratio compares ctDNA groups. Report the association with recurrence (adjusted HR 2.14, 95% CI 1.28–3.58). The analysis does not establish whether chemotherapy benefit differs by ctDNA status.",
                         source="P4 and P6")])
    (folder/"review.json").write_text(json.dumps(sample),encoding="utf-8")
    (folder/"rules.json").write_text(json.dumps(dict(version=1,rules=[
        dict(role="body",key="line",value="1.5倍",status="required",source="Demo section 1"),
        dict(role="page",key="left",value=25,status="required",source="Demo section 2")
    ])),encoding="utf-8")
    for mode in ("论文", "模板", "样文"):
        draft = mode == "论文"
        d = Document()
        norm = d.styles["Normal"]
        norm.font.name = "Times New Roman"
        norm.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
        norm.font.size = Pt(12)
        norm.paragraph_format.line_spacing = 1.5
        norm.paragraph_format.first_line_indent = Pt(24)
        style = d.styles.add_style("论文正文", WD_STYLE_TYPE.PARAGRAPH)
        style.base_style = norm
        d.sections[0].left_margin = Mm(25 if draft else 30)
        d.add_heading("摘要", 1)
        d.add_paragraph("本研究评估Ⅱ期结肠癌患者术后循环肿瘤 DNA（ctDNA）状态与复发风险的关联。")
        d.add_paragraph("关键词：结肠癌；循环肿瘤 DNA；复发")
        d.add_heading("第一章 术后 ctDNA 与复发风险", 1)
        if not draft:
            d.add_paragraph("本章介绍回顾性队列、复发终点与协变量。", style)
        d.add_heading("1.1 研究队列与主要结果", 2)
        p = d.add_paragraph(style=style)
        p.add_run("本研究回顾性纳入")
        span = p.add_run("312 例Ⅱ期结肠癌患者")
        if draft:
            span.font.size = Pt(10.5)
        p.add_run("，随访期间 64 例复发。Cox 模型调整年龄、T 分期和辅助化疗后，术后 ctDNA 阳性组相对阴性组的复发 HR 为 2.14（95% CI 1.28–3.58）。")
        if draft:
            p = d.add_paragraph(
                "术后 ctDNA 阳性患者从辅助化疗中获益更多，化疗可显著降低其复发风险，这一结论适用于任何分期的结肠癌患者[3]。", style
            )
            p.paragraph_format.line_spacing = 1.0
        else:
            d.add_paragraph("估计值反映术后 ctDNA 阳性组与阴性组之间的复发风险差异。", style)
            d.add_heading("1.2 本章小结", 2)
            d.add_paragraph(
                "本章仅评估Ⅱ期患者的预后关联，未比较各亚组的治疗效应。", style
            )
        d.add_paragraph("表 1-1 术后 ctDNA 阳性组与阴性组的复发风险比较")
        table = d.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "调整后 HR（95% CI）"
        table.cell(0, 1).text = "2.14（1.28–3.58）"
        d.add_heading("参考文献", 1)
        d.add_paragraph("[1] 演示条目，仅供测试。")
        d.save(folder / f"{mode}.docx")
    zh_review = dict(sha256=sha256((folder/"论文.docx").read_bytes()).hexdigest(),
                     scope="虚构生物医学论文节选", items=[dict(
                         paragraph=7, quote="术后 ctDNA 阳性患者从辅助化疗中获益更多",
                         issue="预后关联能否支持化疗获益的判断？",
                         advice="HR 比较的是 ctDNA 阳性组与阴性组。建议改为“在Ⅱ期结肠癌患者中，术后 ctDNA 阳性与较高的复发风险相关（调整后 HR 2.14，95% CI 1.28–3.58）。不同亚组的化疗获益差异尚不明确。”",
                         source="P6 和表 1-1")])
    (folder/"模拟审阅.json").write_text(json.dumps(zh_review,ensure_ascii=False),encoding="utf-8")
    rules = [
        {
            "role": role,
            "key": k,
            "value": v,
            "source": "模拟规范.txt " + loc,
            "status": "required",
        }
        for role, k, v, loc in [
            ("body", "cn", "宋体", "第1行"),
            ("body", "size", 12, "第1行"),
            ("body", "line", "1.5倍", "第1行"),
            ("body", "indent", "2字符", "第1行"),
            ("page", "left", 30, "第2行"),
        ]
    ]
    (folder / "模拟规则.json").write_text(
        json.dumps({"version": 1, "rules": rules}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    target = Path(sys.argv[1])
    if target.exists():
        raise SystemExit("请指定新的演示目录")
    create(target)
