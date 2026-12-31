"""Evidence links, not automated scientific judgments. No paper-specific rules."""

import re
from collections import defaultdict, Counter
from decimal import Decimal
from consistency import CAP, refkey

SUMMARIES = ("abstract", "english", "german")
SECTIONS = {
    "question": r"introduction|objectives?|research questions?|aims?|引言|绪论|研究问题|研究目的",
    "method": r"methods?|methodology|研究方法|材料与方法|实验设计|方法",
    "result": r"results?|findings|结果|研究发现",
    "discussion": r"discussion|讨论",
    "contribution": r"contributions?|个人贡献|作者贡献|成果与贡献",
}
ORDINALS = [
    ("first", "erst", "一"),
    ("second", "zweit", "二"),
    ("third", "dritt", "三"),
    ("fourth", "viert", "四"),
    ("fifth", "fünft", "五"),
    ("sixth", "sechst", "六"),
    ("seventh", "siebt", "七"),
    ("eighth", "acht", "八"),
    ("ninth", "neunt", "九"),
    ("tenth", "zehnt", "十"),
]


def study(text):
    m = re.search(
        r"\b(?:study|experiment|studie)\s*#?\s*(\d+)\b|(?:第\s*)?([一二三四五六七八九十]|\d+)\s*项研究|(?:研究|实验)\s*([一二三四五六七八九十]|\d+)",
        text,
        re.I,
    )
    if m:
        v = next(x for x in m.groups() if x)
        return int(v) if v.isdigit() else " 一二三四五六七八九十".index(v)
    for i, (en, de, _) in enumerate(ORDINALS, 1):
        if re.search(
            rf"\b(?:{en} (?:study|experiment)|{de}e[nrms]? studie)\b", text, re.I
        ):
            return i


def section(text):
    return next(
        (k for k, pattern in SECTIONS.items() if re.search(pattern, text, re.I)), None
    )


def segments(text):
    """Split only at explicit study markers, never by paragraph order."""
    names = "|".join(a for a, _, _ in ORDINALS)
    prefixes = "|".join(b for _, b, _ in ORDINALS)
    pattern = rf"\b(?:study|experiment|studie)\s*#?\s*\d+\b|\b(?:{names}) (?:study|experiment)\b|\b(?:{prefixes})e[nrms]? studie\b|第\s*(?:[一二三四五六七八九十]|\d+)\s*项研究|(?:研究|实验)\s*(?:[一二三四五六七八九十]|\d+)"
    markers = list(re.finditer(pattern, text, re.I))
    if not markers:
        yield None, text
    for i, m in enumerate(markers):
        yield (
            study(m[0]),
            text[
                m.start() if i else 0 : markers[i + 1].start()
                if i + 1 < len(markers)
                else None
            ],
        )


def mapping(rows):
    groups = defaultdict(lambda: defaultdict(list))
    scope = {}
    stack = {}
    stage = current = None
    for r in rows:
        t, role, p = r["text"], r["role"], r["id"]
        if role == "toc":
            continue
        if role in SUMMARIES:
            for num, _ in segments(t):
                if num and p not in groups[num][role]:
                    groups[num][role].append(p)
            scope[p] = (role, None)
            continue
        label = re.sub(r"^(?:(?:\d+[.．]?)+|第[一二三四五六七八九十\d]+章)\s*", "", t)
        starts = re.match(
            r"^(?:study\s*#?\d|experiment\s*\d|(?:研究|实验)\s*[一二三四五六七八九十\d]|第[一二三四五六七八九十\d]+项研究)",
            label,
            re.I,
        )
        if role in ("h1", "h2", "h3", "title"):
            depth = int(role[1]) if role != "title" else 1
            stack = {k: v for k, v in stack.items() if k < depth}
            parent_stage, parent_id = stack.get(max(stack, default=0), (None, None))
            current = study(label) if starts else parent_id
            stage = parent_stage or section(t)
            stack[depth] = (stage, current)
            if current and stage and (starts or not parent_stage):
                groups[current][stage].append(p)
        elif role == "body" and starts:
            current = study(label)
            if stage and (
                stage in ("question", "contribution") or not groups[current][stage]
            ):
                groups[current][stage].append(p)
        scope[p] = (stage, current)
    requested = [
        k for k in (*SECTIONS, *SUMMARIES) if any(k in g for g in groups.values())
    ]
    for k in ("method", "result", "discussion"):
        if k not in requested:
            requested.append(k)
    matrix = [
        dict(
            number=n,
            positions=dict(g),
            missing=[k for k in requested if not g[k]],
            duplicate=[k for k in ("method", "result", "discussion") if len(g[k]) > 1],
        )
        for n, g in sorted(groups.items())
    ]
    return matrix, scope


def patterns(rows, matrix):
    cues = {
        "limitations": r"局限|不足|\blimitations?\b",
        "integration": r"综合讨论|综合分析|integrat\w* (?:discussion|interpretation)|overall (?:discussion|conclusions?)",
        "gap": r"尚不清楚|有待|尚缺|remains? (?:unclear|unknown)|limited (?:evidence|insight)|little is known",
        "transitions": r"在此基础上|基于上述|^(?:given these|building on|beyond |taken together|aufbauend)",
    }
    result = {
        k: [
            r["id"]
            for r in rows
            if r["role"] in ("body", "h1", "h2", "h3", *SUMMARIES)
            and re.search(pat, r["text"], re.I)
        ]
        for k, pat in cues.items()
    }
    for k in SUMMARIES:
        result[k] = [r["id"] for r in rows if r["role"] == k]
    result["parallel"] = [
        g["positions"]["method"][0]
        for g in matrix
        if all(g["positions"].get(k) for k in ("method", "result", "discussion"))
    ]
    result["contribution"] = [
        p for g in matrix for p in g["positions"].get("contribution", [])
    ]
    result["table_links"] = [
        r["id"]
        for r in rows
        if r["role"] == "body"
        and any(refkey(m)[0] == "table" for m in CAP.finditer(r["text"]))
        and next(measurements(r["text"]), None) is not None
    ]
    return result


def compare_patterns(current, samples):
    sources = {
        x["sha256"]: x
        for x in samples
        if x.get("sha256")
        and x["sha256"] != current["sha256"]
        and x.get("language") == current["language"]
        and x.get("patterns")
    }
    return [
        dict(
            pattern=k,
            target=ids,
            sources=[
                {"sha256": h, "positions": x["patterns"][k]}
                for h, x in sources.items()
                if x["patterns"].get(k)
            ],
            total=len(sources),
        )
        for k, ids in current["patterns"].items()
        if ids or any(x["patterns"].get(k) for x in sources.values())
    ]


def measurements(t, lang=None):
    # Avoid conflating references and confidence intervals with point estimates.
    t = CAP.sub(" ", t)
    t = re.sub(
        r"(?:\d+(?:[.,]\d+)?\s*[%％]\s*)?(?:CI\b|置信区间)\s*[:：,，]?\s*[\[(（]?\s*[+−-]?\d+(?:[.,]\d+)?\s*[%％]?\s*(?:[–—−-]|to|至|,\s+)\s*[+−-]?\d+(?:[.,]\d+)?\s*[%％]?",
        " ",
        t,
        flags=re.I,
    )
    t = re.sub(
        r"(?:章节?|小节|sections?|chapters?)\s*\d+(?:[.．]\d+)+", " ", t, flags=re.I
    )
    for m in re.finditer(r"(?<![\d.])([+−-]?\d+(?:[.,]\d+)?)(\s*[%％])?", t):
        raw = m[1]
        if re.search(r"(?:\bp\s*[<=>≤≥]|\bCI\s*|\bn\s*=)\s*$", t[: m.start()], re.I):
            continue
        if not m[2] and not re.search("[.,]", raw):
            continue
        if not m[2] and re.match(
            r"[1-9]\d{0,2}" + (r"\." if lang == "german" else ",") + r"\d{3}$", raw
        ):
            continue
        if raw.startswith("-") and m.start() and t[m.start() - 1].isdigit():
            raw = raw[1:]
        pct = bool(m[2] or re.match(r"\s*[–-]\s*\d+(?:[.,]\d+)?\s*[%％]", t[m.end() :]))
        yield (Decimal(raw.replace(",", ".").replace("−", "-")), pct)


def cell_metric(cell, percentage_column=False):
    # Intervals are not estimates. Only use the leading value and n (%) cells.
    text = cell.strip()
    if percentage_column:
        m = re.match(r"^[\d,]+\s*\((\d+(?:[.,]\d+)?)\s*%?\)", text)
        if m:
            return (Decimal(m[1].replace(",", ".")), True)
    if re.match(r"^(?:Δ\w*\s*=\s*)?[+−-]?\d", text):
        return next(
            measurements(re.split(r"\s*(?:\(|±|;|,\s*[pP]\s*[<=>])", text)[0]), None
        )


def crosscheck(doc, scope):
    rows = doc["rows"]
    by = {r["id"]: r for r in rows}
    tables = defaultdict(list)
    table_labels = {}
    thresholds = defaultdict(set)
    threshold_p = {}
    body = defaultdict(list)
    summary = defaultdict(lambda: defaultdict(list))
    for p, r in by.items():
        stage, n = scope.get(p, (None, None))
        if stage in SUMMARIES:
            for group, piece in segments(r["text"]):
                for v in dict.fromkeys(measurements(piece, stage)):
                    summary[group, v][stage].append(p)
        if stage == "method":
            from logic import thresholds_in

            for value in thresholds_in(r["text"]):
                thresholds[n].add(value)
                threshold_p[n] = p
        if r["role"] == "body" and stage in ("result", None):
            for v in set(measurements(r["text"])):
                body[n, v].append(p)
    mixed = []
    for block in doc.get("table_data", []):
        pid = block["caption"]
        m = CAP.match(by[pid]["text"])
        if not m or by[pid]["role"] != "table":
            continue
        label = refkey(m)[1]
        table_labels[pid] = label
        stage, n = scope.get(pid, (None, None))
        if stage not in ("result", None):
            continue
        size = None
        pct = False
        hazard = set()
        for ri, row in enumerate(block["cells"], 1):
            if not row:
                continue
            if re.search(r"\bn\s*\(\s*%\s*\)", row[0], re.I):
                pct = True
            ns = re.search(r"\bn\s*=\s*([\d,]+)", row[0], re.I)
            if ns and not any(row[1:]):
                size = ns[1].replace(",", "")
            elif not any(row[1:]):
                size = None
            if re.search(r"\bHR\b", " ".join(row), re.I):
                hazard.update(
                    j for j, c in enumerate(row, 1) if re.search(r"\bHR\b", c, re.I)
                )
            tests = []
            for ci, cell in enumerate(row, 1):
                value = cell_metric(cell, pct)
                if value is not None:
                    tables[n, value].append(
                        dict(table=label, caption=pid, row=ri, column=ci, n=size)
                    )
                    if (
                        ci in hazard
                        and not value[1]
                        and value[0] > 1
                        and re.match(r"^(?:overall|total|总体|合计)", row[0], re.I)
                    ):
                        tables[n, ((value[0] - 1) * 100, True)].append(
                            dict(
                                table=label,
                                caption=pid,
                                row=ri,
                                column=ci,
                                n=size,
                                conversion="(HR−1)×100",
                            )
                        )
                if len(thresholds[n]) != 1:
                    continue
                threshold = next(iter(thresholds[n]))
                pm = re.search(
                    r"(?<![A-Za-z])[Pp]\s*([<=>])\s*(0[.,]\d+|1(?:\.0+)?)", cell
                )
                if not pm:
                    continue
                val = Decimal(pm[2].replace(",", "."))
                if (pm[1] == "<" and val > threshold) or (
                    pm[1] == ">" and val < threshold
                ):
                    continue
                tests.append(
                    dict(
                        column=ci,
                        p=pm[0],
                        below=val < threshold or (pm[1] == "<" and val == threshold),
                    )
                )
            if len({x["below"] for x in tests}) == 2:
                evidence = [
                    r["id"]
                    for r in rows
                    if r["role"] == "body"
                    and any(
                        refkey(m) == ("table", label) for m in CAP.finditer(r["text"])
                    )
                    and re.search("except|除.+外|例外", r["text"], re.I)
                ]
                mixed.append(
                    dict(
                        table=label,
                        caption=pid,
                        row=ri,
                        threshold=str(threshold),
                        method=threshold_p[n],
                        tests=tests,
                        exception=evidence,
                    )
                )
    links = []
    comparisons = defaultdict(lambda: defaultdict(set))
    langs = defaultdict(set)
    support = Counter()
    for n, v in summary:
        langs[n].update(summary[n, v])
        support.update((n, c) for c in set(x["caption"] for x in tables[n, v]))
    for (n, v), sources in summary.items():
        cells = tables[n, v]
        # Prefer the source table covering the largest group of reported values.
        if len(cells) > 1:
            best = max(support[n, c["caption"]] for c in cells)
            cells = [c for c in cells if support[n, c["caption"]] == best]
        # Keep unmatched percentages visible for manual reconciliation.
        if (
            not cells
            and not body[n, v]
            and v[0] == v[0].to_integral_value()
            and len(sources) == len(langs[n])
            and not v[1]
        ):
            continue
        for p in [i for ids in sources.values() for i in ids]:
            if len(cells) == 1 and cells[0]["n"]:
                hit = cells[0]
                comparisons[hit["table"], p][hit["n"]].add(hit["row"])
        links.append(
            dict(
                study=n,
                value=str(v[0]) + ("%" if v[1] else ""),
                summaries=dict(sources),
                body=body[n, v],
                cells=cells,
                missing=sorted(langs[n] - sources.keys()),
            )
        )
    denominators = []
    for (table, p), groups in comparisons.items():
        if len(groups) < 2:
            continue
        text = re.sub(r"(?<=\d)[,.](?=\d)", "", by[p]["text"])
        denominators.append(
            dict(
                table=table,
                summary=p,
                rows={k: sorted(v) for k, v in groups.items()},
                unmentioned=[
                    k for k in groups if not re.search(r"(?<!\d)" + k + r"(?!\d)", text)
                ],
            )
        )
    return dict(
        links=links, mixed=mixed, denominators=denominators, tables=len(table_labels)
    )
