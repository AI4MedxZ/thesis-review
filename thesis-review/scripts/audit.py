"""Audit only measurable rules. Keep language observations separate."""

import re
from collections import Counter, defaultdict

from consistency import signals
from logic import asserted
from profiles import NAMES, active, chapters
from word import LABELS, language, observe


def compare(k, actual, expected, row):
    if actual is None:
        return None
    if k == "indent" and actual.endswith("磅") != expected.endswith("磅"):
        if actual.startswith(("0磅", "0字符")) and expected.startswith(
            ("0磅", "0字符")
        ):
            return True
        sizes = {v for _, v in observe(row, "size")}
        if len(sizes) != 1 or None in sizes:
            return None
        size = next(iter(sizes))

        def pt(v):
            return float(v[:-1]) if v.endswith("磅") else float(v[:-2]) * size

        return True if abs(pt(actual) - pt(expected)) < 0.15 else None
    if k in ("cn", "latin", "digits"):
        return actual.casefold() == expected.casefold()
    if type(actual) in (float, int):
        return abs(actual - expected) <= 0.06
    return actual == expected


def audit(doc, pack, review=None):
    from word import resolved

    doc = resolved(doc, pack)
    rows = doc["rows"]
    lookup = {r["id"]: r for r in rows}
    pdf = doc.get("format") == "pdf"
    rules, notes = active(pack)
    findings = []
    coverage = []
    if not any(r["status"] == "required" for r in rules):
        notes.append("没有生效的已核实校规。当前结果不能证明符合学校要求。")
    if doc["revisions"]:
        notes.append("发现修订标记。请先核对 Word 最终显示版本，禁止自动修复。")
    if any(r["role"] == "front" for r in rows):
        notes.append("前置或未归类段落未套用正文规则。请核对封面、标题和正文起点。")
    if pack.get("pending"):
        notes.append(
            f"有 {len(pack['pending'])} 行规范未自动解析，详见规则包 pending。"
        )

    def add(kind, row, issue, advice, source, **extra):
        location = extra.pop("location", "全文")
        if row:
            location = f"P{row['id']} · {LABELS[row['role']]}" + (
                f" · {row['chapter']}" if row["chapter"] else ""
            )
        findings.append(
            dict(
                id=f"F{len(findings) + 1:04d}",
                kind=kind,
                location=location,
                paragraph=row["id"] if row else None,
                quote=(extra.pop("excerpt", None) or row["text"])[:120] if row else "",
                issue=issue,
                advice=advice,
                source=source,
                **extra,
            )
        )

    def check_rule(rule):
        role, k, want = rule["role"], rule["key"], rule["value"]
        stats = {
            "role": role,
            "key": k,
            "value": want,
            "source": rule["source"],
            "status": rule["status"],
            "checked": 0,
            "differ": 0,
            "unknown": 0,
        }
        coverage.append(stats)

        def check(row, actual, runs=None, loc="全文", mode=None):
            equal = compare(k, actual, want, row) if mode is None else mode
            if equal is None:
                stats["unknown"] += 1
            else:
                stats["checked"] += 1
            if equal:
                return
            if equal is not None:
                stats["differ"] += 1
            kind = (
                "待复核"
                if equal is None
                else {
                    "required": "校规差异",
                    "template": "模板差异",
                    "candidate": "候选差异",
                }[rule["status"]]
            )
            can_fix = (
                kind == "校规差异"
                and k in ("size", "cn", "latin")
                and not doc["revisions"]
            )
            action = (
                "请在 Word 中核对实际显示及样式来源"
                if equal is None
                else "按条款调整"
                if kind == "校规差异"
                else "先确认该要求是否适用"
            )
            add(
                kind,
                row,
                f"{LABELS[role]} · {NAMES[k]}",
                action,
                rule["source"],
                location=loc,
                actual=actual,
                expected=want,
                key=k,
                runs=runs or [],
                fixable=can_fix,
            )
            if row and runs:
                parts = {run["id"]: run["text"] for run in row["runs"]}
                spans = [parts[num] for num in runs]
                findings[-1]["fragments"] = [
                    v[:45] + ("…" if len(v) > 45 else "") for v in spans[:3]
                ]

        if pdf and (
            role not in ("page", "doc")
            or (role == "page" and k not in ("width", "height"))
            or k == "toc"
        ):
            stats["unknown"] += 1
            notes.append(f"{role}.{k} · DOCX required")
            return
        if role == "page":
            for i, page in enumerate(doc["pages"], 1):
                value = page.get(k)
                if (
                    k in ("width", "height")
                    and rule.get("orientation") == "either"
                    and page.get("width")
                    and page.get("height")
                ):
                    value = sorted([page["width"], page["height"]])[int(k == "height")]
                if pdf and value is not None and abs(value - want) < 0.6:
                    value = want
                check(None, value, loc=f"p.{i}" if pdf else f"第 {i} 节")
        elif role == "doc":
            if k.startswith("english_"):
                n = sum(
                    len(re.findall(r"\b[\w'-]+\b", r["text"]))
                    for r in rows
                    if r["role"] == "english"
                )
                check(
                    None,
                    n if n else None,
                    mode=(n >= want if k.endswith("min") else n <= want) if n else None,
                )
            elif k.startswith("abstract_"):
                n = sum(
                    len(re.sub(r"\s", "", r["text"]))
                    for r in rows
                    if r["role"] == "abstract"
                )
                check(
                    None,
                    n if n else None,
                    mode=(n >= want if k.endswith("min") else n <= want) if n else None,
                )
            elif k == "toc":
                check(None, doc["toc"])
            else:
                present = any(r["role"] == k for r in rows)
                check(None, present if present or not want else None)
        else:
            for row in rows:
                if row["role"] != role:
                    continue
                grouped = defaultdict(list)
                for rid, val in observe(row, k):
                    grouped[val]
                    if rid is not None:
                        grouped[val].append(rid)
                for val, runs in grouped.items():
                    check(row, val, runs)
        if not stats["checked"] and not stats["unknown"]:
            notes.append(f"{LABELS[role]} · {NAMES[k]} 未找到适用对象，未验证。")

    for rule in rules:
        check_rule(rule)

    prev = 0
    cites = {}
    entries = {}
    for row in rows:
        t = row["text"]
        role = row["role"]
        if role == "title":
            prev = 0
        if role in ("h1", "h2", "h3"):
            level = int(role[1])
            if level > prev + 1:
                add(
                    "结构提示",
                    row,
                    "标题层级可能跳级",
                    "检查上级标题是否缺失或误用了样式。",
                    "标题顺序",
                )
            prev = level
        if role == "ref":
            m = re.match(r"^\[(\d+)\]", t)
            if m:
                if m[1] in entries:
                    add(
                        "结构提示",
                        row,
                        "参考文献编号重复",
                        "核对条目和文中引文编号。",
                        f"同号条目 P{entries[m[1]]['id']}",
                    )
                entries[m[1]] = row
        if role not in ("body", "abstract", "english"):
            continue
        for hit in re.finditer(r"\[([0-9 ,，、\-–]+)\]", t):
            match = hit[1]
            if "," in match and (
                re.search(r"[∈∉=≤≥]\s*$", t[: hit.start()])
                or re.match(r"\s*(?:eV|keV|MHz|GHz|cm|km|K|ms|mm)\b", t[hit.end() :])
            ):
                continue
            for number in re.findall(r"\d+", match):
                cites.setdefault(number, row)
            for start, end in re.findall(r"(\d+)\s*[-–]\s*(\d+)", match):
                if 1 < int(end) - int(start) < 100:
                    for n in range(int(start) + 1, int(end)):
                        cites.setdefault(str(n), row)
        if asserted(
            r"效果(?:非常|特别|十分)?好|显著(?:提高|提升|改善|降低)|大幅(?:提高|提升|下降|降低)",
            t,
        ) and not re.search(r"\d+(?:\.\d+)?\s*(?:%|％|倍|个百分点)|[pP]\s*[<=>＜]", t):
            add(
                "写作建议",
                row,
                "核查效果判断的依据",
                "指出比较基线、指标与结果所在图表；若称统计显著，说明检验依据。缺少数据时收窄表述。",
                "本段用词提示，需结合上下文",
            )
        if asserted(r"在所有场景|适用于任何|彻底解决|完全消除|普遍适用", t):
            add(
                "写作建议",
                row,
                "核查结论的适用范围",
                "将结论限定到实际验证的对象与条件，补充局限。",
                "本段范围用语",
            )
        if re.search(
            r"待补充|此处插入|\bTODO\b|未找到引用源|错误[！!].*书签|Error! (?:Bookmark|Reference source)|\bTBD\b",
            t,
            re.IGNORECASE,
        ):
            add(
                "结构提示",
                row,
                "可能有占位符或断开的引用",
                "检查原文并更新相应域。",
                "正文标记",
            )
    if entries:
        for n in sorted(set(cites) - set(entries), key=int):
            add(
                "结构提示",
                cites[n],
                f"未匹配到文献 [{n}]",
                "核对条目或自动编号，脚本只对照显式方括号编号。",
                "正文和文后参考文献",
            )
    cross = signals(rows, pack, add)
    from logic import detect

    cross["reasoning"] = detect(rows, pack, add)
    samples = [s for s in pack.get("samples", []) if s["sha256"] != doc["sha256"]]
    if len(samples) != len(pack.get("samples", [])):
        notes.append("已排除与待审论文内容完全相同的样文文件。")
    lang = language(doc)
    samples = [s for s in samples if s.get("language", lang) == lang]
    base = [c for s in samples for c in s["chapters"] if c["sub"]]
    for key, issue, advice in [
        ("lead", "可考虑补充章首导读", "用一两句交代本章要解决的问题及与前章的联系。"),
        (
            "summary",
            "未见明确标注的本章小结",
            "核对章末是否已归纳主要发现及局限，避免机械重复。",
        ),
    ]:
        n = sum(c[key] for c in base)
        if base and n / len(base) >= 0.75:
            for c in chapters(doc):
                if c["sub"] and not c[key]:
                    add(
                        "样文建议",
                        lookup[c["id"]],
                        issue,
                        advice,
                        f"样文有小节的章节中 {n}/{len(base)} 符合此特征。"
                        + "、".join(s["name"] for s in samples),
                    )
    merged = []
    if review is not None:
        if review["sha256"] != doc["sha256"]:
            raise ValueError("写作审阅与当前稿件版本不符")
        # Match by both paragraph and issue, since a rule update can renumber findings.
        covered = set()
        for item in review["items"]:
            row = lookup.get(item["paragraph"])
            if (
                not row
                or not all(
                    isinstance(item.get(k), str) and item[k].strip()
                    for k in ("quote", "issue", "advice", "source")
                )
                or item["quote"] not in row["text"]
            ):
                raise ValueError(f"审阅缺少依据或引文不匹配 {item}")
            add("审阅意见", row, item["issue"], item["advice"], item["source"])
            findings[-1]["quote"] = item["quote"]
            for name in item.get("addresses", []):
                matches = [
                    f
                    for f in findings
                    if f["kind"] in ("写作建议", "样文建议", "结构提示")
                    and f["paragraph"] == row["id"]
                    and f["issue"] == name
                ]
                if not matches:
                    raise ValueError(f"找不到同段提示 {name}")
                for entry in matches:
                    covered.add(entry["id"])
                    merged.append(dict(entry, explained_by=findings[-1]["id"]))
        findings = [f for f in findings if f["id"] not in covered]
    return {
        "language": lang,
        "crosscheck": cross,
        "document": {k: v for k, v in doc.items() if k not in ("rows", "table_data")},
        "paragraphs": len(rows),
        "roles": dict(Counter(r["role"] for r in rows)),
        "counts": dict(Counter(f["kind"] for f in findings)),
        "notes": notes,
        "coverage": coverage,
        "findings": findings,
        "merged": merged,
        "review_attached": review is not None,
    }


def clean(value):
    if type(value) is bool:
        return "是" if value else "否"
    if value is None:
        return "无法确定"
    return (
        str(value)
        .replace("\n", " ")
        .replace("|", "／")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("[", "［")
        .replace("]", "］")
    )


def markdown(report):
    doc = report["document"]
    lines = [
        f"# 论文检查 · {clean(doc['name'])}",
        "",
        f"非空段落 {report['paragraphs']}　分节 {len(doc['pages'])}　表格 {doc['tables']}　绘图对象 {doc['drawings']}",
        "",
        "　".join(f"**{k} {v}**" for k, v in report["counts"].items())
        or "已检查范围内未发现差异。",
        "",
        "P 为主文档段落序号（含空段，不计表格），R 为段内文字片段序号。请用引文定位。只有已核实的规则计入校规差异。",
        "",
        "## 范围和待确认项",
        "",
    ]
    lines.extend("- " + clean(n) for n in report["notes"])
    lines.append(
        "- 章节由样式和文字推断。表格内部、公式、文本框、页眉页脚内容、实际分页和目录页码需在 Word 复核。"
    )
    if not report["review_attached"]:
        lines.append("- 本报告只含脚本检查，尚未合并逐章语义审阅。")
    if report["merged"]:
        lines.append(
            f"- 已把 {len(report['merged'])} 条同段提示归入审阅意见。原提示保留在 JSON 的 merged 中。"
        )
    for kind in (
        "校规差异",
        "待复核",
        "候选差异",
        "模板差异",
        "结构提示",
        "审阅意见",
        "写作建议",
        "样文建议",
    ):
        if kind not in report["counts"]:
            continue
        lines += [
            "",
            f"## {kind}",
            "",
            "| 编号 | 位置与摘录 | 问题 | 实际 → 预期 | 建议 | 依据 |",
            "|---|---|---|---|---|---|",
        ]
        for f in report["findings"]:
            if f["kind"] != kind:
                continue
            pos = clean(f["location"])
            if f.get("runs"):
                pos += " R" + ", ".join(map(str, f["runs"]))
            if f.get("fragments"):
                pos += (
                    "<br>对应文字 "
                    + "、".join("「" + clean(t) + "」" for t in f["fragments"])
                    + (" 等" if len(f["runs"]) > 3 else "")
                )
            elif f["quote"]:
                pos += "<br>" + clean(f["quote"])
            diff = (
                clean(f["actual"]) + " → " + clean(f["expected"])
                if "expected" in f
                else "—"
            )
            lines.append(
                f"| {f['id']}{' *' if f.get('fixable') else ''} | {pos} | {clean(f['issue'])} | {diff} | {clean(f['advice'])} | {clean(f['source'])} |"
            )
    lines += [
        "",
        "## 检查覆盖",
        "",
        "星号表示能在副本中单独修复。统计按分节、段落或同段相同格式的文字组计算，无法确定的项目不算通过。",
        "",
        "| 对象 | 属性 | 预期 | 类型 | 已比较 | 差异 | 未知 | 依据 |",
        "|---|---|---|---|---:|---:|---:|---|",
    ]
    for s in report["coverage"]:
        status = {"required": "已核实", "candidate": "候选", "template": "模板"}[
            s["status"]
        ]
        lines.append(
            f"| {LABELS[s['role']]} | {NAMES[s['key']]} | {clean(s['value'])} | {status} | {s['checked']} | {s['differ']} | {s['unknown']} | {clean(s['source'])} |"
        )
    return "\n".join(lines) + "\n"
