"""Generate bilingual navigation, review, mentor and oral defense files."""

from audit import clean
from discourse import FIELDS
from logic import MESSAGES

LABELS = {
    "subject": "研究对象或命题",
    "approach": "论证方法",
    "basis": "材料或依据",
    "assumptions": "关键前提",
    "scope": "适用范围",
    "change": "起止值",
    "interval": "区间",
    "difference": "差值",
    "ratio": "比值",
    "proportion": "百分比",
    "points": "百分点",
    "estimate": "其他数值",
    "design": "设计或前提",
    "population": "对象",
    "baseline": "比较基线",
    "endpoint": "结局或推断目标",
    "time": "时间窗",
    "model": "模型或推理方法",
    "correct": "需修正",
    "qualify": "补充限定",
    "style": "表达建议",
    "question": "研究问题",
    "method": "方法",
    "result": "结果",
    "evidence": "证据",
    "conclusion": "结论",
    "discussion": "讨论",
    "context": "背景",
    "limit": "局限",
    "gap": "研究缺口",
    "aim": "目标",
    "inference": "解释",
    "contrast": "对照文献",
    "synthesis": "综合",
    "other": "待归类",
    "future": "展望",
    "supported": "有支持",
    "partial": "部分支持",
    "conflict": "有冲突",
    "unclear": "待核实",
    "median": "句长中位数",
    "first_person": "第一人称句占比 (%)",
    "hedge": "限定语句占比 (%)",
    "own": "本人",
    "example": "同领域样文",
    "sign": "方向",
    "numbers": "数字",
    "negation": "否定",
    "condition": "条件",
    "causal": "因果",
    "citations": "引文",
    "threshold": "阈值",
    "significance": "显著性",
    "universal": "全称判断",
    "alignment": "需重新对齐",
    "english": "英文",
    "abstract": "中文",
    "german": "德文",
}


def ids(ns):
    return ", ".join("P" + str(n) for n in ns) or "—"


def table(labels, records):
    return (
        ["", "| " + " | ".join(labels) + " |", "|" + "---|" * len(labels)]
        + ["| " + " | ".join(clean(x) for x in row) + " |" for row in records]
        + [""]
    )


def render(report):
    en = report["output_lang"] == "en"

    def t(c, e):
        return e if en else c

    def l(k):
        return k.replace("_", " ") if en else LABELS.get(k, k)

    def h(c, e):
        return "\n## " + t(c, e) + "\n"

    w = report["writing"]
    args = w["claims"]
    outline = w["outline"]
    sections = [
        "# " + t("反向提纲与段落功能", "Reverse outline and paragraph functions"),
        "",
        t(
            "每段抽取一个代表性原句片段。PDF 的单位是文本块。功能和章间关系由线索推断，跨页续句请合读。",
            "One representative extract per paragraph or PDF block. Functions are cues. Read continuations together.",
        ),
    ]
    previous = None
    records = []
    for x in outline:
        if previous != x["chapter"]:
            if records:
                sections += table(labels, records)
            records = []
            previous = x["chapter"]
            sections += ["\n## " + clean(previous or t("前置内容", "Front matter"))]
        labels = [
            "P",
            t("实页", "Page"),
            t("前段功能 → 本段功能", "Previous → current function"),
            t("原句节选", "Extract"),
        ]
        records.append(
            [
                x["p"],
                x["page"]
                or (report.get("visual") or {})
                .get("anchors", {})
                .get(str(x["p"]), "—"),
                (l(x["previous"]) + " → " if x["previous"] else "") + l(x["move"]),
                x["lead"],
            ]
        )
    if records:
        sections += table(labels, records)
    out = [
        "# " + t("写作与论证审阅", "Writing and reasoning review"),
        "",
        t(
            "[反向提纲](outline.md) · [导师与答辩](defense.md) · [数值与结构](evidence.md) · [主报告](report.md)",
            "[Outline](outline.md) · [Mentor and defense](defense.md) · [Evidence](evidence.md) · [Report](report.md)",
        ),
    ]
    if w["topics"]:
        out += [h("跨段落修改清单", "Related revisions")]
        out += table(
            [
                t("优先级", "Priority"),
                t("问题", "Issue"),
                t("位置与意见", "Locations and findings"),
                t("统一修改", "Action"),
            ],
            [
                (
                    l(x["priority"]),
                    x["issue"],
                    ids(x["paragraphs"]) + " · " + ", ".join(x["items"]),
                    x["action"],
                )
                for x in w["topics"]
            ],
        )
    out += [
        h("论证核对", "Argument review"),
        t(
            "逐条判断来自带原文锚点的审阅记录。引文核对只能验证位置。",
            "Verdicts come from the attached review. A quote verifies location only.",
        ),
    ]
    if not args["complete"]:
        out += [
            "",
            t("未完成的研究编号", "Pending studies")
            + " "
            + str(args["missing"] or "—")
            + " · "
            + t("尚未对应的分项目标", "Unmapped objectives")
            + " "
            + ids(args["unmapped"]),
        ]
    if not args["chains"]:
        out += [
            "",
            t(
                "尚未附加语义审阅。请先核对下列目标候选与 evidence.md 的研究矩阵。",
                "No semantic assessment attached. Verify objective candidates and the study matrix in evidence.md.",
            ),
            ids([x["p"] for x in outline if x["move"] == "aim"][:20]),
        ]
    mentor = [
        "# " + t("导师审阅与模拟答辩", "Mentor review and oral defense"),
        "",
        t(
            "优先处理矛盾和证据不足。下面是练习问题和备答依据，不能预测答辩结果。",
            "Prioritize conflicting or incomplete evidence. These are rehearsal prompts, not predictions.",
        ),
    ]
    for g in args["chains"]:
        n = g["study"]
        label = t("问题 ", "Question ") + str(n)
        out += ["\n### " + label + " · " + l(g["verdict"]), "", clean(g["claim"]), ""]
        if g["gaps"]:
            out += [t("待补证", "Open evidence") + " · " + ", ".join(g["gaps"])]
        out += table(
            [t("环节", "Step"), t("段落", "Locations"), t("可检索原文", "Anchor")],
            [
                (
                    l(k),
                    ids(g[k]),
                    ("P" + str(g["quotes"][k]["p"]) + " · " + g["quotes"][k]["quote"])
                    if k in g["quotes"]
                    else "—",
                )
                for k in FIELDS
            ],
        )
        out += [
            " · ".join(
                "**" + l(k) + "** " + clean(v or "—") for k, v in g["frame"].items()
            ),
            "",
        ]
        for k, zh, eng in [
            ("note", "判断", "Verdict rationale"),
            ("counter", "反例或限制", "Counterevidence"),
            ("revision", "修改动作", "Revision"),
        ]:
            if g[k]:
                out += ["- **" + t(zh, eng) + "**　" + clean(g[k])]
        mentor += [
            "\n## " + label + " · " + ids(g["conclusion"]),
            "",
            clean(g["claim"] or g["note"] or "—"),
            "",
        ]
        for zh, eng, value in [
            ("导师意见", "Supervisor", g["mentor"] or g["revision"] or g["note"]),
            (
                "委员追问",
                "Examiner",
                g["defense"]
                or t(
                    "如果移除最强的一条证据，结论还剩下哪一部分？",
                    "What survives if the strongest piece of evidence is removed?",
                ),
            ),
            ("答题依据", "Preparation", g["answer"] or g["counter"] or g["note"]),
        ]:
            mentor += ["- **" + t(zh, eng) + "**　" + clean(value or "—")]
        mentor += [
            "- "
            + t("回到方法与结果", "Revisit methods and results")
            + " · "
            + ids(g["method"] + g["evidence"])
        ]
    if not args["chains"]:
        focus = [
            x
            for x in outline
            if x["move"] in ("aim", "limit", "inference", "gap", "result")
        ]
        for x in sorted(focus, key=lambda x: x["move"] != "aim")[:4]:
            mentor += [
                "\n### P" + str(x["p"]),
                "",
                clean(x["lead"]),
                "",
                t(
                    "导师建议把该段与原始结果并排核对。答辩时，请解释这项研究设计排除了哪些替代解释，还有哪些无法排除？",
                    "Compare the paragraph with primary results. Which alternative explanations can this design rule out, and which remain?",
                )
                if x["move"] == "aim"
                else t(
                    "指出该段判断依赖的前提。哪项观察会使你改变判断？",
                    "Identify the assumption behind this passage. What observation would change your conclusion?",
                ),
            ]
    out += [
        h("引言、讨论与综合", "Introduction, discussion and synthesis"),
        t(
            "未定位到提示词时先读原文。检查缺口是否引出具体问题、讨论是否解释差异和外推边界。",
            "Read the original when no cue matches. Check how the gap leads to questions and how the discussion explains differences and limits.",
        ),
    ]
    for group in w["chapters"]:
        out += ["", "**" + l(group["stage"]) + "**"]
        for move, ps in group["locations"].items():
            out += ["- " + l(move) + " · " + ids(ps[:8]) + " (" + str(len(ps)) + ")"]
    for item in w["sections"]:
        out += [
            "",
            "**" + clean(item["focus"]) + "** · " + ids(item["paragraphs"]),
            "",
            clean(item["assessment"]),
            "",
            clean(item["action"]),
        ]
    if not w["sections"]:
        for g in w["chapters"]:
            if g["stage"] == "question":
                out += [
                    "",
                    t(
                        "检查研究缺口如何导向目标。若衔接断开，先写清未解决的具体比较，再引出问题。",
                        "Connect the unresolved comparison to an explicit objective before stating the method.",
                    ),
                ]
            else:
                out += [
                    "",
                    t(
                        "对照文献与限制段落，解释相反结果的可能来源，再给出有条件的结论。",
                        "Explain divergent results in light of earlier work and limitations before drawing a bounded conclusion.",
                    ),
                ]
    if w["synthesis"]:
        a = w["synthesis"]
        out += ["", ids(a["paragraphs"])]
        for k, c, e in [
            ("common", "共同结论", "Shared findings"),
            ("differences", "差异", "Differences"),
            ("limit", "比较边界", "Limits"),
            ("implication", "总问题与启示", "Overall implication"),
        ]:
            out += ["- **" + t(c, e) + "**　" + clean(a[k])]
    elif len(args["chains"]) > 1 or len(report["analysis"]["studies"]) > 1:
        out += [
            t(
                "多研究综合待核实。分别说明共同发现、差异来源、不可直接比较的理由和整体贡献。",
                "Synthesis pending. Explain shared findings, differences, limits on comparison and overall contribution.",
            )
        ]
    out += [h("自动提示与反例", "Automatic signals and counterexamples")]
    for x in report["crosscheck"]["reasoning"]:
        issue, advice = MESSAGES[x["code"]][2 if en else 0 :][:2]
        out += [
            "- **"
            + issue
            + "** · "
            + ids(x["related"])
            + " "
            + clean(x["detail"])
            + " · "
            + clean(x["quote"])
            + " · "
            + advice
        ]
    if not report["crosscheck"]["reasoning"]:
        out += [
            t(
                "未命中专门的语气或分组规则。仍须查看表格和上下文。",
                "No dedicated claim or group signal. Inspect the tables and context.",
            )
        ]
    if w["estimates"]:
        out += [
            h("摘要数值与单位候选", "Candidate summary estimates and units"),
            t(
                "按原文片段初分，复核时查阅 evidence.md 及原表。",
                "Check fragments against evidence.md and the original tables.",
            ),
        ]
        out += table(
            [
                t("位置", "Location"),
                t("类型", "Type"),
                t("数值", "Value"),
                t("上下文", "Context"),
            ],
            [
                (ids([v["p"]]), l(v["kind"]), v["raw"], v["context"])
                for v in w["estimates"]
            ],
        )
    out += [h("保留原意的改写", "Minimal rewrites")]
    if not w["edits"]:
        out += [
            t(
                "尚无经定位的替换句。请先核实主张再改写。",
                "No anchored replacements supplied. Verify claims before rewriting.",
            )
        ]
    for it in w["edits"]:
        out += [
            "\n### P" + str(it["p"]),
            "",
            "> " + clean(it["quote"]),
            "",
            clean(it["replacement"]),
            "",
            clean(it["why"]),
        ]
        if it["check"]:
            out += [
                "",
                t("改写改变了下列线索，须复核", "Changes to verify")
                + " · "
                + ", ".join(l(k) for k in it["check"]),
            ]
    out += [h("个人风格与跨论文观察", "Personal style and exemplar library")]
    st = w["style"]
    out += [
        t(
            "句长以中文汉字或英文词计。仅使用同语种且哈希不同的资料。样文不参与校规判定。",
            "Sentence lengths use Chinese characters or English words. Only distinct same-language sources are considered. Style is advisory.",
        )
    ]
    if not st["comparison"]:
        out += [
            t("本次没有适用的独立写作档案。", "No eligible external style profiles.")
        ]
    else:
        out += table(
            [
                t("资料", "Source"),
                "N",
                t("特征", "Feature"),
                t("本稿", "Draft"),
                t("参考中位数", "Reference median"),
                t("参考区间", "Range"),
            ],
            [
                (
                    l(a["kind"]),
                    a["n"],
                    l(a["feature"]),
                    a["value"],
                    a["reference"],
                    a["range"],
                )
                for a in st["comparison"]
            ],
        )
        for a in st["comparison"]:
            if a["outside"] and a["kind"] == "own":
                out += [
                    "- "
                    + l(a["feature"])
                    + " · "
                    + t(
                        "超出本人以往范围。先确认体裁差异，避免机械改成样文风格。",
                        "Outside your prior range. Consider genre before editing.",
                    )
                ]
        for sample in st["examples"]:
            out += [
                "- "
                + sample["sha256"][:10]
                + " · "
                + clean(sample["discipline"])
                + " · "
                + ", ".join(l(k) + " " + str(v) for k, v in sample["moves"].items())
            ]
    delta = w["revision"]
    if delta:
        out += [h("版本复查", "Revision review")]
        if delta["legacy"]:
            out += [
                t(
                    "旧报告缺少语义快照，无法判定逐段变更。",
                    "The previous report lacks semantic snapshots.",
                )
            ]
        else:
            out += [
                t("需重审的原论证", "Prior chains to revisit")
                + " "
                + str(delta["revisit"])
                + " · "
                + t("需复核的表题", "Changed table anchors")
                + " "
                + ids(delta["tables"])
            ]
            out += table(
                [t("原稿", "Previous"), t("新稿", "Current"), t("关注点", "Review")],
                [
                    (
                        ids(c["old"]),
                        ids(c["new"]),
                        ", ".join(l(k) for k in c["risks"]) or t("措辞", "Wording"),
                    )
                    for c in delta["changes"]
                ],
            )
    return {
        name: "\n".join(lines) + "\n"
        for name, lines in [
            ("logic.md", out),
            ("outline.md", sections),
            ("defense.md", mentor),
        ]
    }
