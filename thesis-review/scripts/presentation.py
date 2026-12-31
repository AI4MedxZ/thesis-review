"""Localized presentation. Preserve manuscript quotes, references and review wording."""

import re

from audit import clean
from profiles import NAMES
from word import LABELS

ROLE = {
    "german": "German summary",
    "body": "Body",
    "h1": "Heading 1",
    "h2": "Heading 2",
    "h3": "Heading 3",
    "abstract": "Chinese abstract",
    "english": "English abstract / summary",
    "keywords": "Keywords",
    "figure": "Figure caption",
    "table": "Table caption",
    "ref": "Reference entry",
    "front": "Front matter",
    "title": "Section title",
    "toc": "Contents",
    "other": "Other",
    "doc": "Document",
    "page": "Page",
}
FIELD = {
    "german": "German summary",
    "cn": "CJK font",
    "latin": "Latin font",
    "digits": "Digit font",
    "size": "Font size (pt)",
    "bold": "Bold",
    "align": "Alignment",
    "indent": "First-line indent",
    "line": "Line spacing",
    "before": "Before (pt)",
    "after": "After (pt)",
    "top": "Top (mm)",
    "left": "Left (mm)",
    "right": "Right (mm)",
    "bottom": "Bottom (mm)",
    "height": "Height (mm)",
    "width": "Width (mm)",
    "header": "Header (mm)",
    "footer": "Footer (mm)",
    "toc": "TOC field",
    "abstract_min": "Minimum Chinese abstract characters",
    "abstract_max": "Maximum Chinese abstract characters",
    "english_min": "Minimum abstract words",
    "english_max": "Maximum abstract words",
    "abstract": "Chinese abstract",
    "english": "English abstract / summary",
    "ref": "References",
    "keywords": "Keywords",
}
KIND = {
    "校规差异": "Confirmed rule mismatch",
    "模板差异": "Template difference",
    "候选差异": "Draft rule difference",
    "待复核": "Check manually",
    "审阅意见": "Review",
    "样文建议": "Example-based advice",
    "写作建议": "Writing",
    "结构提示": "Consistency",
}
ISSUE = {
    "核查效果判断的依据": (
        "Support the performance claim",
        "Give a baseline, a metric and the measured difference. Report a significance test only when applicable.",
    ),
    "核查结论的适用范围": (
        "Check the scope of the conclusion",
        "Limit the claim to the populations, datasets and conditions actually tested.",
    ),
    "标题层级可能跳级": (
        "Skipped heading level",
        "Check the parent heading and its Word style.",
    ),
    "参考文献编号重复": (
        "Repeated reference number",
        "Verify the numbering in the text and reference list.",
    ),
    "可能有占位符或断开的引用": (
        "Placeholder or broken field",
        "Check the passage and refresh the relevant field in Word.",
    ),
    "可考虑补充章首导读": (
        "Consider a chapter introduction",
        "Explain the question and its connection to the previous chapter.",
    ),
    "未见明确标注的本章小结": (
        "No explicit chapter summary found",
        "Check whether the ending already synthesizes the findings and limitations.",
    ),
    "同一术语出现多种写法": (
        "Terminology varies",
        "Check the terminology list and reconcile equivalent usages.",
    ),
    "摘要和正文的指标值需核对": (
        "Check metric values across sections",
        "Check datasets, conditions and rounding before changing a value.",
    ),
    "中英文摘要百分数不一致": (
        "Different percentages in bilingual abstracts",
        "Verify units, rounding and which result each percentage describes.",
    ),
    "题注编号可能重复": (
        "Possible duplicate caption number",
        "Check figure and table numbering.",
    ),
}
PENDING = {
    "quantity_review": "跨章节数字待核对",
    "institution_review": "院系要求待核对",
    "no_text_pages": "存在无文本页",
    "no_confirmed_rules": "未确认校规",
    "unreviewed_sources": "规范原文未全部复核",
    "rule_conflicts": "规则冲突",
    "incomplete_checks": "存在未检项",
    "format_differences": "校规差异",
    "structure_warnings": "结构疑点",
    "tracked_changes": "未决修订",
    "page_review": "页面待复核",
    "semantic_review": "未记录语义审阅范围",
    "blind_review": "模拟盲审未完成",
    "identity_metadata": "身份元数据待核",
    "blank_or_graphics_only": "疑似空页或纯图页",
    "large_bottom_gap": "页底大面积空白",
    "overflow": "疑似内容越界",
    "possible_split_figure": "图题可能跨页",
    "possible_orphan_heading": "标题可能孤悬",
    "weak_document_match": "正文匹配度低，停用页码",
    "new": "新增",
    "remaining": "仍存在",
    "resolved": "已复核消失",
    "recheck": "旧项待核",
    "accepted": "用户保留",
    "partial": "部分未知",
    "unverified": "未验证",
    "checked": "已比较",
    "conflict": "冲突暂停",
    "candidate": "候选",
    "template": "模板",
    "off": "停用",
    "reviewed": "已复核",
    "open": "待读",
    "not_applicable": "不适用",
}

PENDING.update(
    deep_primary="主审待完成",
    deep_second="反向补查待完成",
    deep_coverage="补查任务尚未全部核实",
    deep_uncertain="证据待核实",
    deep_critical="优先核实 P0",
    deep_prior="旧意见需要重新定位",
    claim_review="结论范围或证据冲突待处理",
    rewrite_review="改写含义待核",
    revision_review="改动影响待核",
    synthesis_review="多研究综合待核",
)
PENDING["argument_map"] = "研究问题与证据尚未逐项对应"


def val(v, en):
    if v is None:
        return "unknown" if en else "无法确定"
    if isinstance(v, bool):
        return ("yes" if v else "no") if en else ("是" if v else "否")
    s = str(v)
    return (
        s.replace("固定", "exactly ")
        .replace("最小", "at least ")
        .replace("磅", " pt")
        .replace("倍", "×")
        .replace("字符", " characters")
        if en
        else s
    )


def details(f, en):
    name, advice, source = f["issue"], f["advice"], f["source"]
    if f.get("deep_group"):
        label=f["deep_status"] if en else ("待核实" if f["deep_status"]=="uncertain" else "审阅者确认")
        name=" · ".join([f["deep_group"],f["priority"],label,name])
    if en and f["kind"] != "审阅意见":
        if f.get("signal"):
            from logic import MESSAGES

            name, advice = MESSAGES[f["signal"]][2:]
        elif f.get("key"):
            label = name.split(" · ")[0]
            role = next((ROLE[k] for k, v in LABELS.items() if v == label), "")
            name = role + " · " + FIELD[f["key"]]
            advice = (
                "Apply the confirmed requirement."
                if f["kind"] == "校规差异"
                else "Verify the rule and effective formatting in Word."
            )
        elif name in ISSUE:
            name, advice = ISSUE[name]
            if f["kind"] == "样文建议":
                source = (
                    "Example chapters "
                    + source.split("中 ")[-1].split(" ")[0]
                    + " · "
                    + source.split("。")[-1]
                )
            elif re.search("[一-龥]", source):
                source = "Text and structure of this draft"
        elif "文献 [" in name:
            name = "Unmatched citation " + name.split()[-1]
            advice = "Verify explicit bracketed entries and automatic numbering."
            source = "Text and references"
        elif "未匹配到题注" in name:
            name = (
                ("Figure " if name.startswith("图") else "Table ")
                + name.split()[1]
                + " has no matching caption"
            )
            advice = "Check numbering and captions in text boxes."
            source = "In-text reference"
    if "expected" in f:
        name += f" · {val(f['actual'], en)} → {val(f['expected'], en)}"
    return name, advice, source


def describe(f, en):
    name, advice, source = details(f, en)
    return (
        f"{f['id']}  {KIND[f['kind']] if en else f['kind']}\n{name}\n{advice}\n{source}"
    )


def make(report):
    en = report["output_lang"] == "en"

    def t(zh, eng):
        return eng if en else zh

    def label(key):
        return key.replace("_", " ") if en else PENDING.get(key, key)

    def table(headers, rows):
        return (
            ["", "| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
            + ["| " + " | ".join(clean(x) for x in row) + " |" for row in rows]
            + [""]
        )

    def section(zh, eng):
        return ["", "## " + t(zh, eng), ""]

    def fields(role, k):
        return (ROLE[role], FIELD[k]) if en else (LABELS[role], NAMES[k])

    doc = report["document"]
    ledger = report["ledger"]
    counts = report["counts"]
    visual = report["visual"]
    fmt = ledger["coverage"]
    head = [
        "# " + t("论文审阅", "Thesis review") + " · " + clean(doc["name"]),
        "",
        (
            t("PDF 文本块", "PDF blocks")
            if doc.get("format") == "pdf"
            else t("非空段落", "Paragraphs")
        )
        + f" {report['paragraphs']}  ·  "
        + t("已核实规则的完整比较率", "Confirmed rules fully compared")
        + " "
        + (f"{fmt}%" if fmt != None else "—")
        + "  ·  "
        + t("已核实规则", "Confirmed rules")
        + f" {ledger['confirmed']}",
        "",
        " · ".join(f"**{KIND[k] if en else k} {n}**" for k, n in counts.items())
        or t(
            "常规检查未产生逐项提示，其他核查结果见下文。",
            "No individual findings. See additional checks below.",
        ),
        "",
        t(
            "这是自查结果。完整比较率包括查出差异的规则，不代表合格率。",
            "A self-check only. Coverage includes mismatches and does not indicate compliance.",
        ),
        "",
        t("待复核", "Outstanding checks")
        + " · "
        + (" / ".join(map(label, report["pending_checks"])) or "—"),
    ]
    head.append(
        t("规范核对项待复核", "Open source items")
        + f" · {ledger['open_lines']} / {len(ledger['clauses'])}"
    )
    import manuscript
    head += manuscript.render(report,en)
    if report.get("deep"):
        from deep_render import render as deep_summary
        head += deep_summary(report,brief=True)
    if report.get("writing"):
        head += [
            "",
            t(
                "[写作与论证](logic.md) · [反向提纲](outline.md) · [导师与模拟答辩](defense.md)",
                "[Argument review](logic.md) · [Outline](outline.md) · [Mentor and defense](defense.md)",
            ),
        ]
    if report.get("analysis"):
        from evidence import md

        head += md(report, brief=True)
    if report.get("selection"):
        a = report["applicability"]
        select = report["selection"]
        head += [
            "",
            " · ".join(
                clean(a[k])
                for k in ("school", "faculty", "degree", "type", "language", "edition")
            )
            + " · "
            + select["as_of"],
        ]
        if select["simulation"]:
            head.append(
                t(
                    "**按指定日期模拟送审，不据此评判原提交年份是否合规。**",
                    "**Simulation for the selected review date. No historical compliance verdict.**",
                )
            )
    if doc.get("format") == "pdf":
        head += [
            "",
            t(
                "只读 PDF。P 表示文本块，页码直接来自原件。Word 样式、目录域、修订、批注及自动修复不可用。",
                "Read-only PDF. P identifies extracted blocks on physical pages. Word styles, fields, revisions, comments and fixes are unavailable.",
            ),
        ]
        if doc["no_text_pages"]:
            head.append(
                t(
                    "无文字页，核对空白或扫描图像",
                    "No text detected. Check for blank pages or scans",
                )
                + " · "
                + str(doc["no_text_pages"])
            )
    if report.get("ai_draft"):
        head.append(
            t(
                "[AI 使用记录草稿](ai-use-draft.md)",
                "[Draft AI use log](ai-use-draft.md)",
            )
        )
    if report.get("institution_checks"):
        head += section("院系核对项", "Institutional observations")
        head.append(
            t(
                "‘已定位’仅表示找到相关内容，仍需核对细节。推断的双语摘要需人工确认。",
                "Located content still requires review. Confirm inferred bilingual summaries.",
            )
        )
        states = {"observed": "已定位", "verify": "需核对", "clear": "未发现匹配"}
        names = {
            "english summary": "英文总结",
            "german summary": "德文总结",
            "abstract summary": "中文摘要",
            "AI disclosure": "AI 声明",
            "we": "第一人称复数 we",
        }
        head += table(
            t(
                ["检查项", "观察", "物理页", "文本位置", "依据"],
                ["Check", "State", "Pages", "Blocks", "Source"],
            ),
            [
                (
                    c["check"] if en else names.get(c["check"], c["check"]),
                    c["state"] if en else states[c["state"]],
                    ", ".join(map(str, c["pages"])) or "—",
                    ", ".join("P" + str(x) for x in c["blocks"]) or "—",
                    c["source"] or "—",
                )
                for c in report["institution_checks"]
            ],
        )
    if report["crosscheck"].get("quantities"):
        head += section("跨章节数字核对", "Cross-section quantities")
        for q in report["crosscheck"]["quantities"]:
            state = (
                t("口径待核对", "Verify scope")
                if q["mismatch"]
                else (
                    t("已匹配", "Matched")
                    if q["across"]
                    else t("跨章节证据不足", "Insufficient coverage")
                )
            )
            head.append(
                "- "
                + clean(q["concept"])
                + " · "
                + clean(q["scope"])
                + " · "
                + state
                + " · "
                + ", ".join(
                    f"{h['value']:g} {q['unit']} (P{h['p']}"
                    + (f" / p.{h['page']}" if h["page"] else "")
                    + ")"
                    for h in q["hits"][:15]
                )
            )
    if report["identity_hints"]:
        head.append(" · ".join(report["identity_hints"]))
    for n in report["notes"]:
        if en:
            if "DOCX required" in n:
                head.append("- " + clean(n))
                continue
            if " 来源不一致" in n:
                n = (
                    "Conflicting sources. Check the ledger for the active rule. "
                    + n.split("。", 1)[1].split("。按已")[0].split("。已暂停")[0]
                )
            elif "可等效" in n:
                n = "Character and point indents may agree at the base size. Check mixed font sizes."
            elif "前置" in n:
                n = "Front matter and unclassified paragraphs are excluded from body checks."
            else:
                continue
        head.append("- " + clean(n))
    if "delta" in report:
        d = report["delta"]
        head += section("版本变化", "Revision changes")
        head.append(t("上次稿件", "Previous draft") + " · " + clean(d["previous_file"]))
        if not d["same_profile"]:
            head.append(
                t(
                    "规则包有变化，无法直接判定旧项已解决。",
                    "Rules changed. Previous issues need fresh verification.",
                )
            )
        for k, items in d["groups"].items():
            edition = (
                t("上版", "previous")
                if k in ("resolved", "recheck")
                else t("本版", "current")
            )
            head.append(f"- {label(k)} ({len(items)}) · {edition} " + ", ".join(items))
        head.append(
            t("变化章节", "Changed sections")
            + " · "
            + clean(" / ".join(d["changed"] + d["removed"]) or "—")
        )
    listing = {f["id"]: f for f in report["findings"]}
    repeated = [g for g in report["groups"] if len(g["ids"]) > 1]
    if repeated:
        head += section("同类问题", "Repeated issues")
        head += table(
            t(
                ["组", "问题", "条数", "可修复编号"],
                ["Group", "Issue", "Count", "Eligible IDs"],
            ),
            [
                (
                    g["id"],
                    details(listing[g["ids"][0]], en)[0],
                    len(g["ids"]),
                    ", ".join(g["fixable"]) or "—",
                )
                for g in repeated
            ],
        )
    head += section("逐项意见", "Findings")
    if doc.get("format") != "pdf":
        head.append(
            t(
                "P 为主文档段号，含空段，不计表内段落。星号为副本修复候选。页码为配套 PDF 的物理页。",
                "P numbers include blank paragraphs but exclude table cells. Stars mark potential copy repairs. Page numbers refer to the supplied PDF.",
            )
        )
    records = []
    for f in report["findings"]:
        p = f["paragraph"]
        where = (
            f"P{p}"
            if p
            else (
                f["location"]
                if not en
                else re.sub(r"第 (\d+) 节", r"Section \1", f["location"]).replace(
                    "全文", "Document"
                )
            )
        )
        if p and visual and (num := visual["anchors"].get(str(p))):
            where += f" · p.{num}"
        if f.get("runs"):
            where += " R" + ",".join(map(str, f["runs"]))
        where += " " + (" / ".join(f.get("fragments", [])) or f["quote"])
        name, advice, source = details(f, en)
        if f.get("decision"):
            advice += t(" · 用户保留 ", " · Accepted ") + f["decision"]
        records.append(
            [
                f["id"] + (" *" if f.get("fixable") else ""),
                KIND[f["kind"]] if en else f["kind"],
                where,
                name,
                advice,
                source,
            ]
        )
    head += table(
        t(
            ["编号", "类型", "位置及原文", "问题或实际值 → 要求", "建议", "依据"],
            [
                "ID",
                "Type",
                "Location and text",
                "Issue or actual → expected",
                "Action",
                "Evidence",
            ],
        ),
        records,
    )
    if visual:
        head += section("实际页面", "PDF layout")
        if visual.get("direct"):
            head.append(
                t("已渲染页数", "Pages rendered") + " · " + str(len(visual["pages"]))
            )
        else:
            head.append(
                t("可唯一匹配段落比例", "Uniquely matched paragraphs")
                + f" {visual['matched']:.0%}"
            )
        head.append(
            t(
                "自动标记的候选页须核对原图。",
                "Verify these page signals against the export.",
            )
        )
        for flag in visual["flags"]:
            head.append(f"- {flag['page'] or '—'} · " + label(flag["code"]))
        head.append(
            " ".join(
                f"[{x['page']}]({x['image']})"
                for x in visual["pages"]
                if x.get("image")
            )
            or t("未在报告目录保留原稿页图。", "Page images omitted from this report.")
        )
    meta = report["review_meta"]
    if meta:
        head += section("审阅范围与结论", "Scope and conclusions")
        for key in ("scope", "blind", "visual_review"):
            if key == "visual_review" and key in meta:
                head.extend(
                    [
                        t("已看页面", "Inspected pages")
                        + " "
                        + clean(meta[key].get("pages", []))
                        + " · "
                        + clean(meta[key].get("notes", "")),
                        "",
                    ]
                )
            elif key in meta:
                head.extend([clean(meta[key]), ""])
        if meta.get("arguments"):
            head += table(
                t(
                    ["问题", "方法", "证据", "结论", "复核"],
                    ["Question", "Method", "Evidence", "Conclusion", "Review"],
                ),
                [
                    [
                        " ".join(f"P{i}" for i in a[k]) or "—"
                        for k in ("question", "method", "evidence", "conclusion")
                    ]
                    + [a.get("note", "")]
                    for a in meta["arguments"]
                ],
            )
    if report["mode"] != "format":
        cross = report["crosscheck"]
        head += section("写作与一致性线索", "Reading guide")
        head.append(
            t(
                "下列段号由关键词匹配，需结合上下文判断。",
                "Paragraphs below match keywords. Confirm the argument in context.",
            )
        )
        for k, nums in cross["evidence"].items():
            head.append(
                "- "
                + t(
                    {
                        "question": "问题",
                        "method": "方法",
                        "evidence": "证据",
                        "conclusion": "结论",
                    }[k],
                    k,
                )
                + " · "
                + ", ".join(f"P{i}" for i in nums[:20])
            )
        missing = [
            f"{k} P{v['first']}"
            for k, v in cross["abbreviations"].items()
            if v["definition"] != v["first"]
        ]
        if missing:
            head.append(
                t("初次出现时请核对全称", "Check definitions at first use")
                + " · "
                + clean(", ".join(missing))
            )
        head += table(
            t(
                [
                    "稿件或样文",
                    "语言",
                    "章数",
                    "中文摘要字符",
                    "英文摘要或总结词数",
                    "德文总结词数",
                    "段长中位数（字符）",
                ],
                [
                    "Draft or sample",
                    "Language",
                    "Chapters",
                    "ZH abstract characters",
                    "EN abstract words",
                    "DE summary words",
                    "Median paragraph characters",
                ],
            ),
            [
                [
                    s["name"],
                    s.get("language", "—"),
                    len(s["chapters"]),
                    s.get("abstract_chars", "—"),
                    s.get("abstract_words", "—"),
                    s.get("german_words", "—"),
                    s.get("paragraph_median") or "—",
                ]
                for s in [report["profile"], *report["samples"]]
            ],
        )
    if report["mode"] == "blind":
        head += section("模拟盲审", "Simulated peer review")
        head.append(
            t(
                "核对封面、致谢、经费、自引、图片和页眉中的身份线索。元数据检查不能确认匿名性。",
                "Check identifiers on the cover, in acknowledgments, funding, self-citations, images and headers. Metadata checks cannot certify anonymity.",
            )
        )
        if not meta.get("blind"):
            head.append(
                t(
                    "尚未附上评审意见，需审阅研究价值、方法、证据和局限。",
                    "No reviewer assessment is attached. Evaluate contribution, methods, evidence and limitations.",
                )
            )
    if report["mode"] == "final":
        head += section("提交前确认", "Before submission")
        head.append(
            t(
                "请核实适用年份与学位、目录与页码、引文和图表编号、匿名及批注要求、最终版 PDF 和提交材料清单。",
                "Verify degree and year, contents and pagination, citations and caption numbers, anonymity, comments, final PDF and submission checklist.",
            )
        )
    head += section("范围说明", "Limitations")
    head.append(
        t(
            "另见 coverage.md。请复核所在学位、学院和年份。脚本未验证表内样式、公式、文本框、页眉页脚内容或域更新。页面风险提示需对照原页。",
            "See coverage.md. Verify the degree, department and year. Table styles, equations, text boxes, headers, footers and field updates require separate review. Check layout flags against the pages.",
        )
    )
    cov = [
        "# " + t("规则覆盖", "Rule coverage"),
        "",
        t(
            "规范行仅代表提取的原文片段。一行可能包含多项要求。逐条对照原文才能判断是否完整。",
            "Source lines are extraction units, not necessarily individual requirements. Check each against the original.",
        ),
        "",
    ]
    cov += table(
        t(
            ["规则", "对象", "属性", "要求", "状态", "依据"],
            ["Rule", "Role", "Field", "Expected", "State", "Source"],
        ),
        [
            [
                r["id"],
                *fields(r["role"], r["key"]),
                val(r["value"], en),
                label(r["state"]),
                r["source"],
            ]
            for r in ledger["rules"]
        ],
    )
    cov += table(
        t(
            ["原文", "规范位置", "规则", "人工或模型核查", "依据"],
            ["Line", "Source", "Rules", "Review", "Evidence"],
        ),
        [
            [
                c["id"],
                c["source"],
                ", ".join(c["rule_ids"]),
                label(c["review"]["status"]),
                c["review"]["evidence"],
            ]
            for c in ledger["clauses"]
        ],
    )
    cov += table(
        t(
            ["对象", "属性", "比较", "差异", "未知"],
            ["Role", "Field", "Compared", "Differences", "Unknown"],
        ),
        [
            [*fields(s["role"], s["key"]), s["checked"], s["differ"], s["unknown"]]
            for s in report["coverage"]
        ],
    )
    intro = ["[{}](evidence.md) · [{}](coverage.md)".format(t("核对依据","Evidence"),t("检查范围","Coverage"))]
    if not ledger["confirmed"]:
        intro.append(t("尚无已核实的学校要求，不能判断是否合规。","No verified requirements. Compliance remains open."))
    from review_progress import describe
    intro.append(describe(report, report.get("output_lang", "en")))
    active = [f for f in report["findings"] if not f.get("decision")]
    def rank(f):
        return (f.get("deep_status") == "uncertain", f.get("priority","P1" if f["kind"] in ("校规差异","审阅意见") else "P2"))
    if active:
        intro += section("优先查看", "Start here")
        for f in sorted(active, key=rank)[:3]:
            issue, advice, _ = details(f, en)
            intro.append("- " + clean(f["id"]+" · "+issue+" — "+advice))
    head[2:2] = intro + [""]
    return "\n".join(head) + "\n", "\n".join(cov) + "\n"
