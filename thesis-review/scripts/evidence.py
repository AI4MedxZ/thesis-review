"""Bilingual evidence appendix, kept separate from enforceable findings."""

from release_info import VERSION
from research import mapping, compare_patterns, crosscheck


def collect(doc, report):
    matrix, scope = mapping(doc["rows"])
    reading = report["mode"] != "format"
    data = dict(
        numbered=[
            dict(p=r["id"], **r["numbering"]) for r in doc["rows"] if r.get("numbering")
        ],
        studies=matrix if reading else [],
        patterns=compare_patterns(report["profile"], report["samples"])
        if reading
        else [],
        quantitative=crosscheck(doc, scope) if reading else {},
    )
    report["analysis"] = data
    report["engine"] = VERSION
    report["evidence_file"] = "evidence.md"


def positions(ids):
    return ", ".join("P" + str(x) for x in ids) or "—"


def md(report, brief=False):
    data = report["analysis"]
    layout = (report.get("visual") or {}).get("pagination", {})
    q = data["quantitative"]
    en = report["output_lang"] == "en"

    def t(a, b):
        return b if en else a

    lines = []

    def section(zh, eng):
        lines.extend(["", "## " + t(zh, eng), ""])

    def table(labels, records):
        lines.extend(["| " + " | ".join(labels) + " |", "|" + "---|" * len(labels)])
        for row in records:
            lines.append(
                "| "
                + " | ".join(
                    str(x if x is not None else "—")
                    .replace("|", "\\|")
                    .replace("\n", " ")
                    for x in row
                )
                + " |"
            )
        lines.append("")

    count = layout.get("counts", {})
    figures = [x for x in layout.get("figures", []) if x["issues"]]
    if brief:
        lines.extend(
            [
                "",
                "[**"
                + t("查看自动核对明细", "Open automated evidence")
                + "**](evidence.md)",
                "",
            ]
        )
        lines.append(
            t("自动编号标题", "Numbered headings")
            + f" {len(data['numbered'])} · "
            + t("研究", "Studies")
            + f" {len(data['studies'])} · "
            + t("已提取题注表格", "Captioned tables")
            + f" {q.get('tables', '—')}"
        )
        if layout:
            lines.extend(
                [
                    "",
                    t("导出目录页码偏差", "Exported index discrepancies")
                    + f" {count.get('export_mismatch', 0)} · "
                    + t("缓存变化", "Changed cached fields")
                    + f" {count.get('cache_changed', 0)} · "
                    + t("图文跨页候选", "Possible figure splits")
                    + " "
                    + (", ".join(x["label"] for x in figures) or "—"),
                ]
            )
        if q:
            lines.extend(
                [
                    "",
                    t("不同样本量的表", "Tables with distinct sample sizes")
                    + " "
                    + (
                        ", ".join(
                            sorted(
                                set(
                                    x["table"]
                                    for x in q["denominators"]
                                    if x["unmentioned"]
                                )
                            )
                        )
                        or "—"
                    )
                    + " · "
                    + t("例外表述需复核", "Check exceptions in")
                    + " "
                    + (
                        positions(
                            sorted({p for x in q["mixed"] for p in x["exception"]})
                        )
                    ),
                ]
            )
        return lines
    lines.append("# " + t("自动核对明细", "Automated evidence"))
    lines.append(
        t(
            "P 为原稿段落，实页从封面起算。以下均为定位线索，须对照原稿。",
            "P denotes a paragraph. Physical pages start at the cover. Verify these signals against the paper.",
        )
    )
    section("目录与题注", "Contents and captions")
    if not layout:
        lines.append(
            t(
                "缺少可信的 Word 与 PDF 配对，未作三方页码核对。",
                "No reliable DOCX/PDF pair. Three-way checks unavailable.",
            )
        )
    else:
        status = {
            "match": t("一致", "Match"),
            "unknown": t("待定位", "Unresolved"),
            "cache_changed": t("缓存有变，导出正确", "Cache changed, export matches"),
            "export_mismatch": t("导出目录与正文不符", "Export differs from body"),
        }
        lines.append(" · ".join(f"{status[k]} {count.get(k, 0)}" for k in status))
        lines.append("")
        if not layout["index"]:
            lines.append(
                t("未找到可比较的编号条目。", "No comparable numbered entries.")
            )
        table(
            [
                t("项目", "Item"),
                "P",
                t("Word 缓存", "Cached"),
                t("PDF 目录", "Export"),
                t("实际印刷页", "Printed"),
                t("实页", "Physical"),
                t("判读", "Status"),
            ],
            [
                (
                    x["kind"] + " " + x["label"],
                    x["p"],
                    x["cache"],
                    x.get("export"),
                    x["actual"],
                    x["physical"],
                    status[x["state"]],
                )
                for x in layout["index"]
            ],
        )
        section("图与说明的物理页", "Physical pages of figures and legends")
        lines.extend(
            [
                t(
                    "用图片顺序、邻接段落与题注定位。无页码表示证据不足。请在最终成品上确认。",
                    "Based on order and proximity. A dash means insufficient evidence. Inspect the final export.",
                ),
                "",
            ]
        )
        table(
            [
                t("图", "Figure"),
                "P",
                t("图片", "Picture"),
                t("标题", "Title"),
                t("说明", "Legend"),
                t("跨页候选", "Potential split"),
            ],
            [
                (
                    x["label"],
                    x["p"],
                    x["picture"],
                    x["caption"],
                    x["legend"],
                    ", ".join(
                        t("图片与标题", "Picture/title")
                        if k == "image_caption"
                        else t("标题与说明", "Title/legend")
                        for k in x["issues"]
                    )
                    or "—",
                )
                for x in layout["figures"]
            ],
        )
    if data["studies"]:
        section("各项研究对应位置", "Study alignment")
        names = dict(
            question=t("问题", "Question"),
            method=t("方法", "Methods"),
            result=t("结果", "Results"),
            discussion=t("讨论", "Discussion"),
            abstract=t("中文", "ZH"),
            english=t("英文", "EN"),
            german=t("德文", "DE"),
            contribution=t("贡献", "Contribution"),
        )
        table(
            [
                t("研究", "Study"),
                *names.values(),
                t("缺项或重复候选", "Gaps or repeats"),
            ],
            [
                (
                    g["number"],
                    *[positions(g["positions"].get(k, [])) for k in names],
                    ", ".join(names[k] for k in g["missing"] + g["duplicate"]) or "—",
                )
                for g in data["studies"]
            ],
        )
    if q:
        section("样本量与检验阈值", "Sample sizes and thresholds")
        lines.append(
            t(
                "同一总结段涉及不同样本时，请核对人群与结局。表内不同指标跨过同一阈值时，请逐列说明。",
                "Check cohorts and outcomes where sample sizes differ. Describe each measure separately when results cross the stated threshold.",
            )
        )
        for x in q["denominators"]:
            lines.append(
                f"- P{x['summary']} · "
                + t("表", "Table ")
                + x["table"]
                + " · "
                + ", ".join(
                    f"n={n} (R{','.join(map(str, rs))})" for n, rs in x["rows"].items()
                )
                + " · "
                + t("段内未明确", "Unmentioned")
                + " "
                + (", ".join(x["unmentioned"]) or "—")
            )
        for x in q["mixed"]:
            lines.append(
                "- "
                + t("表", "Table ")
                + x["table"]
                + f" R{x['row']} · P{x['method']} (< {x['threshold']}) · "
                + ", ".join(f"C{c['column']} {c['p']}" for c in x["tests"])
                + " · "
                + t("例外表述", "Exception wording")
                + " "
                + positions(x["exception"])
            )
        if not q["mixed"] and not q["denominators"]:
            lines.append(t("未提取到上述候选。", "No such signals extracted."))
        section("总结、正文和表格数字", "Summary, body and table values")
        lines.extend(
            [
                t(
                    "按研究编号与数值关联小数和百分比，优先保留覆盖更多同组数值的表。R、C 是从 1 起算的原表行和单元格序号。相同数字可能对应不同指标。横线和单语数字需人工核实。",
                    "Decimal and percentage matches within a study favor tables covering more values. R/C are one-based source rows and cells. Equal numbers may refer to different metrics. Inspect gaps and single-language values.",
                ),
                "",
            ]
        )
        table(
            [
                t("研究", "Study"),
                t("数值", "Value"),
                t("总结", "Summaries"),
                t("结果相关段", "Result candidates"),
                t("表格候选", "Table candidates"),
                t("另一语言未定位", "Not located in"),
            ],
            [
                (
                    x["study"],
                    x["value"],
                    " / ".join(
                        k + " " + positions(ps) for k, ps in x["summaries"].items()
                    ),
                    positions(x["body"]),
                    ", ".join(
                        f"T{c['table']} R{c['row']} C{c['column']} "
                        + c.get("conversion", "")
                        for c in x["cells"]
                    )
                    or "—",
                    ", ".join(x["missing"]) or "—",
                )
                for x in q["links"]
            ],
        )
    if data["patterns"]:
        section("写作模式与样文复用", "Writing patterns and exemplar comparison")
        lines.extend(
            [
                t(
                    "样文按全文哈希去重，仅统计同语种且排除当前稿。对照时先核对研究类型。以下为单篇特征或样文建议，不参与校规判定。",
                    "Unique same-language samples exclude this paper. Check genre before adapting any pattern. These observations are advisory.",
                ),
                "",
            ]
        )
        hints = {
            "gap": t("说明现有证据留下的问题", "Name the gap left by prior work"),
            "limitations": t(
                "把局限与受影响的结论对应", "Link limitations to affected claims"
            ),
            "integration": t(
                "在分项讨论后综合各研究", "Synthesize the component studies"
            ),
            "parallel": t(
                "方法、结果、讨论沿用同一研究序号",
                "Keep study IDs across methods, results and discussion",
            ),
            "contribution": t("逐项说明个人贡献", "Describe contributions per study"),
            "transitions": t(
                "用上一项结果引出下一项问题",
                "Connect the next question to earlier results",
            ),
            "table_links": t(
                "正文数字与表号相互指引", "Point quantitative prose to its table"
            ),
            "abstract": t("中文摘要段落", "Chinese summary paragraphs"),
            "english": t("英文总结段落", "English summary paragraphs"),
            "german": t("德文总结段落", "German summary paragraphs"),
        }
        table(
            [
                t("可借鉴做法", "Pattern"),
                t("本稿定位", "Target"),
                t("样文支持篇数", "Samples"),
                t("样文哈希及段落", "Sample hashes and paragraphs"),
            ],
            [
                (
                    hints[g["pattern"]],
                    str(len(g["target"])) + " · " + positions(g["target"][:8]),
                    f"{len(g['sources'])}/{g['total']}" if g["total"] else "—",
                    ", ".join(
                        x["sha256"][:10] + " " + positions(x["positions"][:4])
                        for x in g["sources"]
                    )
                    or "—",
                )
                for g in data["patterns"]
            ],
        )
    if data["numbered"]:
        section("Word 自动编号", "Word numbering")
        table(
            ["P", t("列表", "List"), t("级别", "Level"), t("编号", "Label")],
            [(x["p"], x["list"], x["level"], x["label"]) for x in data["numbered"]],
        )
    return "\n".join(lines) + "\n"
