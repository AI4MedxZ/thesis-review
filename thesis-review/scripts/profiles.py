"""Versioned school rules. Extracted requirements are candidates until reviewed."""

import json
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from word import LABELS, MAIN, W, flat, language, load, observe, sha

FIELDS = {
    "digits": "数字字体",
    "cn": "中文字体",
    "latin": "西文字体",
    "size": "字号（磅）",
    "bold": "加粗",
    "align": "对齐",
    "indent": "首行缩进",
    "line": "行距",
    "before": "段前（磅）",
    "after": "段后（磅）",
}
PAGE = {
    "top": "上边距",
    "bottom": "下边距",
    "left": "左边距",
    "right": "右边距",
    "width": "纸宽",
    "height": "纸高",
    "header": "页眉距边界",
    "footer": "页脚距边界",
}
DOC = {
    "german": "德文总结",
    "english_min": "英文摘要最少词数",
    "english_max": "英文摘要最多词数",
    "toc": "自动目录域",
    "abstract": "中文摘要",
    "english": "英文摘要",
    "ref": "参考文献",
    "keywords": "关键词",
    "abstract_min": "中文摘要最少字符",
    "abstract_max": "中文摘要最多字符",
}
NAMES = {**FIELDS, **{k: v + "（毫米）" for k, v in PAGE.items()}, **DOC}
ROLES = set(LABELS) - {"other", "front", "title", "toc", "page", "doc"}
SIZES = {
    "小初": 36,
    "初号": 42,
    "小一": 24,
    "一号": 26,
    "小二": 18,
    "二号": 22,
    "小三": 15,
    "三号": 16,
    "小四": 12,
    "四号": 14,
    "小五": 9,
    "五号": 10.5,
    "小六": 6.5,
    "六号": 7.5,
}
ALIGN = {
    "左对齐": "left",
    "右对齐": "right",
    "居中": "center",
    "两端对齐": "both",
    "分散对齐": "distribute",
}
NUM = r"(\d+(?:\.\d+)?)"


def value_ok(k, v):
    if k in ("bold", "toc", "abstract", "english", "german", "ref", "keywords"):
        return type(v) is bool
    if k in ("cn", "latin", "digits"):
        return isinstance(v, str) and bool(v.strip()) and len(v) < 120
    if k == "align":
        return v in ALIGN.values()
    if k == "line":
        return (
            isinstance(v, str)
            and re.fullmatch(r"(\d+(\.\d+)?倍|(固定|最小)\d+(\.\d+)?磅)", v) is not None
        )
    if k == "indent":
        return isinstance(v, str) and re.fullmatch(NUM + "(字符|磅)", v) is not None
    return (
        type(v) in (float, int)
        and math.isfinite(v)
        and v >= 0
        and (k != "size" or (1 <= v <= 400 and v * 2 == int(v * 2)))
    )


def validate(pack):
    if (
        not isinstance(pack, dict)
        or pack.get("version") != 1
        or not isinstance(pack.get("rules"), list)
    ):
        raise ValueError("需要 version=1 和 rules 数组")
    identifiers = [
        r.get("id", f"R{i:04d}")
        for i, r in enumerate(pack["rules"], 1)
        if isinstance(r, dict)
    ]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("Duplicate rule ID")
    clause_ids = [c["id"] for c in pack.get("clauses", [])]
    if len(set(clause_ids)) != len(clause_ids):
        raise ValueError("Duplicate clause ID")
    for r in pack["rules"]:
        if not isinstance(r, dict) or not all(
            isinstance(r.get(k), str) and r[k].strip()
            for k in ("role", "key", "source", "status")
        ):
            raise ValueError(f"规则缺少 role/key/source/status 或出处为空 {r}")
        role, k = r["role"], r["key"]
        if "clause" in r and r["clause"] not in clause_ids:
            raise ValueError("Unknown source clause")
        if k not in (
            DOC
            if role == "doc"
            else PAGE
            if role == "page"
            else FIELDS
            if role in ROLES
            else {}
        ) or not value_ok(k, r.get("value")):
            raise ValueError(f"未知字段或单位错误 {r}")
        if r["status"] not in ("required", "candidate", "template", "off"):
            raise ValueError(f"未知状态 {r}")
    return pack


def active(pack):
    groups = defaultdict(list)
    for r in validate(pack)["rules"]:
        if r["status"] != "off":
            groups[(r["role"], r["key"])].append(r)
    rules = []
    notes = []
    for (role, k), group in groups.items():
        hard = [r for r in group if r["status"] == "required"]
        chosen = hard or group
        if k == "indent" and len(group) > 1:
            sizes = {
                r["value"]
                for r in groups.get((role, "size"), [])
                if r["status"] in ("required", "candidate", "template")
            }
            if len(sizes) == 1:
                size = next(iter(sizes))

                def to_pt(v, size=size):
                    return float(v[:-1]) if v.endswith("磅") else float(v[:-2]) * size

                if (
                    len({r["value"] for r in group}) > 1
                    and len({round(to_pt(r["value"]), 3) for r in group}) == 1
                    and len({r["value"] for r in hard}) <= 1
                ):
                    selected = (
                        hard
                        or [r for r in group if r["status"] == "candidate"]
                        or group
                    )
                    rules.append(selected[0])
                    notes.append(
                        f"{LABELS[role]}缩进在 {size:g} 磅字号下可等效换算，混合字号仍需核对。"
                        + " / ".join(f"{r['value']}（{r['source']}）" for r in group)
                    )
                    continue
        if len({r["value"] for r in group}) > 1:
            notes.append(
                f"{LABELS[role]} · {NAMES[k]} 来源不一致。"
                + " / ".join(f"{r['value']}（{r['source']}）" for r in group)
                + (
                    "。按已核实条款检查。"
                    if hard and len({r["value"] for r in hard}) == 1
                    else "。已暂停此项。"
                )
            )
        if len({r["value"] for r in chosen}) == 1:
            rules.append(
                dict(
                    chosen[0],
                    source=" / ".join(dict.fromkeys(r["source"] for r in chosen)),
                )
            )
    return rules, notes


def source_lines(path):
    p = Path(path)
    ext = p.suffix.lower()
    if ext == ".docx":
        with ZipFile(p) as z:
            doc = ET.fromstring(z.read(MAIN))
        for i, node in enumerate(doc.iter(W + "p"), 1):
            yield f"段{i}", flat(node)
    elif ext == ".pdf":
        from pdf_errors import reading_pdf, no_text
        with reading_pdf(p, "pypdf"):
            from pypdf import PdfReader
            found = False
            for i, page in enumerate(PdfReader(p).pages, 1):
                for line in (page.extract_text() or "").splitlines():
                    if line.strip():
                        found = True
                    yield f"页{i}", line
            if not found:
                raise no_text(p)
    elif ext in (".txt", ".md"):
        for i, line in enumerate(p.read_text(encoding="utf-8-sig").splitlines(), 1):
            yield f"行{i}", line
    else:
        raise ValueError("校规支持 TXT、MD、DOCX 或有文字层的 PDF")


def parse(line):
    """Only propose simple, single-scope clauses. Keep the full source for human review."""
    if re.search(
        r"(?i)\b(?:doi\s*:|10\.\d{4,9}/|https?://)|(?:^|\s)(?:sample|muster)\s*\d|无统一|不作要求|不限定|no (?:formal )?(?:guidelines|requirements|restrictions)",
        line,
    ):
        return
    if not re.search(r"[\u3400-\u9fff]", line):
        yield from parse_english(line)
        return
    bounds = re.search(
        r"(中文|英文)?摘要.{0,8}?(不少于|至少|不超过|至多)\s*(\d+)\s*(字|词|words?)",
        line,
        re.IGNORECASE,
    )
    if bounds:
        yield (
            "doc",
            ("english" if bounds[4] != "字" else "abstract")
            + ("_min" if bounds[2] in ("不少于", "至少") else "_max"),
            int(bounds[3]),
        )
        return
    if re.search(
        r"或|除外|不含|不得|不超过|建议|原则上|至少|以内|可选|例如|参考示例", line
    ):
        return
    if (
        re.search(r"(?<![a-z0-9])A4(?![a-z0-9])", line, re.IGNORECASE)
        and "横" not in line
    ):
        yield "page", "width", 210
        yield "page", "height", 297
    for m in re.finditer(
        r"([上下左右])(?:页边距|边距)?\s*[：:为]?\s*" + NUM + r"\s*(毫米|厘米|mm|cm)",
        line,
        re.IGNORECASE,
    ):
        yield (
            "page",
            {"上": "top", "下": "bottom", "左": "left", "右": "right"}[m[1]],
            float(m[2]) * (10 if m[3].lower() in ("厘米", "cm") else 1),
        )
    names = {
        "正文": "body",
        "一级标题": "h1",
        "二级标题": "h2",
        "三级标题": "h3",
        "图题": "figure",
        "表题": "table",
        "参考文献条目": "ref",
        "摘要正文": "abstract",
        "英文摘要正文": "english",
        "关键词": "keywords",
    }
    targets = re.findall("|".join(sorted(names, key=len, reverse=True)), line)
    if len(set(targets)) != 1:
        return
    role = names[targets[0]]

    def single(opts):
        found = [s for s in opts if s.lower() in line.lower()]
        return found[0] if len(found) == 1 else None

    zh = single(["宋体", "黑体", "楷体", "仿宋", "微软雅黑"])
    en = single(["Times New Roman", "Arial", "Calibri"])
    if zh:
        yield role, "cn", zh
    if en:
        if "数字" not in line or re.search("英文|西文|字母", line):
            yield role, "latin", en
        if "数字" in line:
            yield role, "digits", en
    sizes = re.findall("|".join(SIZES), line)
    if len(sizes) == 1:
        yield role, "size", SIZES[sizes[0]]
    elif not sizes:
        m = re.search(
            r"字号\s*[：:为]?\s*" + NUM + r"\s*(?:磅|pt)", line, re.IGNORECASE
        )
        if m:
            yield role, "size", float(m[1])
    if "加粗" in line:
        yield role, "bold", "不加粗" not in line
    align = single(ALIGN)
    if align:
        yield role, "align", ALIGN[align]
    m = re.search(r"首行缩进\s*([一二两三四\d]+)\s*个?字符", line)
    if m:
        n = m[1].translate(str.maketrans("一二两三四", "12234"))
        yield role, "indent", f"{int(n)}字符"
    m = re.search(NUM + r"\s*倍(?:行距)?", line)
    if m:
        yield role, "line", f"{float(m[1]):g}倍"
    elif "单倍行距" in line:
        yield role, "line", "1倍"
    m = re.search(r"固定(?:值|行距)?\s*[:：为]?\s*" + NUM + r"\s*磅", line)
    if m:
        yield role, "line", f"固定{float(m[1]):g}磅"
    for side, k in (("段前", "before"), ("段后", "after")):
        m = re.search(side + r"\s*" + NUM + r"\s*磅", line)
        if m:
            yield role, k, float(m[1])


def parse_english(line):
    s = line.lower().replace("–", "-").replace("‑", "-")
    if re.search(r"\b(optional|except|unless|or|may|should preferably|example)\b", s):
        return
    if re.search(r"\babstract\b", s):
        b = re.search(r"(\d+)\s*(?:-|to)\s*(\d+)\s*words?", s)
        if b:
            yield "doc", "english_min", int(b[1])
            yield "doc", "english_max", int(b[2])
            return
        b = re.search(
            r"(at least|minimum(?: of)?|at most|no more than|not exceed|maximum(?: of)?|up to|limited to)\s*[: ]*\s*(\d+)\s*words?",
            s,
        )
        if b:
            yield (
                "doc",
                "english_min"
                if b[1].startswith(("minimum", "at least"))
                else "english_max",
                int(b[2]),
            )
            return
    if re.search(r"\bnot\b", s):
        return
    if (
        re.search(r"\ba4\b", s)
        and "landscape" not in s
        and re.search(
            r"\b(?:size|paper|format|print\w*|page|din|sheet)\b|^\s*a4\s*$", s
        )
    ):
        yield "page", "width", 210
        yield "page", "height", 297
    if "margin" in s:
        sides = re.findall(r"\b(left|right|top|bottom)\b", s)
        vals = re.findall(r'(\d+(?:\.\d+)?)\s*[- ]?\s*(cm|mm|inches|inch|in\b|")', s)
        if len(vals) == 1:
            n, u = vals[0]
            for side in sides or ["top", "right", "bottom", "left"]:
                yield "page", side, float(n) * {"cm": 10, "mm": 1}.get(u, 25.4)
    scopes = {
        "body": r"\b(body(?: text)?|main text|normal text)\b",
        "h1": r"\b(chapter (?:titles?|headings?)|heading 1|level[ -]1 headings?)\b",
        "h2": r"\b(heading 2|level[ -]2 headings?)\b",
        "h3": r"\b(heading 3|level[ -]3 headings?)\b",
        "english": r"\babstract\b",
        "ref": r"\b(reference entries|bibliography|references)\b",
        "figure": r"\bfigure captions?\b",
        "table": r"\btable captions?\b",
        "keywords": r"\bkey ?words\b",
    }
    roles = [r for r, p in scopes.items() if re.search(p, s)]
    if len(roles) != 1:
        return
    role = roles[0]
    fonts = [
        f
        for f in (
            "Times New Roman",
            "Arial",
            "Calibri",
            "Cambria",
            "Georgia",
            "Garamond",
            "Aptos",
        )
        if f.lower() in s
    ]
    if len(fonts) == 1:
        yield role, "latin", fonts[0]
    sizes = re.findall(r"(\d+(?:\.\d+)?)\s*[- ]?\s*(?:pt|points?)\b", s)
    if (
        len(sizes) == 1
        and not re.search(r"before|after|exactly|indent", s)
        and value_ok("size", float(sizes[0]))
    ):
        yield role, "size", float(sizes[0])
    if re.search(r"\bbold\b", s):
        yield role, "bold", True
    for word, v in (
        ("centered", "center"),
        ("centred", "center"),
        ("justified", "both"),
        ("left-aligned", "left"),
        ("right-aligned", "right"),
    ):
        if word == "justified" and (
            re.search(
                r"\b(?:only justified|justified (?:in|by|if|when|on|for)|justified as)\b",
                s,
            )
            or not re.search(
                r"\b(?:fully|alignment|body|text|paragraphs?|entries|must be|should be)\b|:\s*justified",
                s,
            )
        ):
            continue
        if word in s:
            yield role, "align", v
    m = re.search(r"(single|double|1\.5|2\.0)[ -](?:line[ -])?spac(?:ed|ing)", s)
    if m:
        yield (
            role,
            "line",
            {"single": "1倍", "double": "2倍", "1.5": "1.5倍", "2.0": "2倍"}[m[1]],
        )
    m = re.search(
        r"first[ -]line indent(?:ation)?(?: of)?\s*[: ]*\s*(\d+(?:\.\d+)?)\s*(inch|in\b|pt)",
        s,
    )
    if m:
        yield role, "indent", f"{float(m[1]) * (1 if m[2] == 'pt' else 72):g}磅"


def chapters(doc):
    blocks = []
    current = None
    for r in doc["rows"]:
        role = r["role"]
        if role == "title":
            current = None
        if role == "h1":
            current = {
                "id": r["id"],
                "chars": 0,
                "sub": False,
                "lead": False,
                "summary": False,
            }
            blocks.append(current)
        if current is None:
            continue
        if role in ("h2", "h3"):
            current["sub"] = True
        if role == "body":
            current["chars"] += len(re.sub(r"\s", "", r["text"]))
            if not current["sub"]:
                current["lead"] = True
        if re.search(
            r"本章小结|本章总结|本章小結|^(?:\d+(?:\.\d+)*\s+)?(?:chapter )?summary$|^in this chapter,? we (?:have |presented|examined)",
            r["text"],
            re.IGNORECASE,
        ):
            current["summary"] = True
    return blocks


def fingerprint(doc):
    from research import mapping, patterns

    ch = chapters(doc)
    rows = doc["rows"]
    lens = [len(r["text"]) for r in rows if r["role"] == "body"]
    text = "\n".join(r["text"] for r in rows if r["role"] == "body")
    moves = {
        "objective": r"旨在|目的|研究问题|\b(?:aims?|purpose|objective|research question)\b",
        "method": r"采用|通过|方法|\b(?:using|method|approach|propose|applied)\b",
        "result": r"结果|发现|表明|\b(?:results?|found|showed|indicate[sd]?)\b",
        "scope": r"局限|限制|适用范围|\b(?:limitations?|restricted|confined|limited)\b",
        "future": r"展望|未来|今后|\bfuture (?:work|research)\b",
    }
    cues = {
        key: [
            r["id"]
            for r in rows
            if r["role"] in ("abstract", "english", "body")
            and re.search(pattern, r["text"], re.IGNORECASE)
        ]
        for key, pattern in moves.items()
    }
    sentences = [s for s in re.split(r"[。！？]|(?<=[.!?])\s+", text) if s.strip()]
    abstracts = {
        role: " ".join(r["text"] for r in rows if r["role"] == role)
        for role in ("abstract", "english")
    }
    return {
        "name": doc["name"],
        "sha256": doc["sha256"],
        "language": language(doc),
        "patterns": patterns(rows, mapping(rows)[0]),
        "summary_pages": {
            k: sorted({r["page"] for r in rows if r["role"] == k and "page" in r})
            for k in ("abstract", "english", "german")
        },
        "german_words": sum(
            len(r["text"].split()) for r in rows if r["role"] == "german"
        ),
        "inferred_summaries": any(r["style"] == "inferred-summary" for r in rows),
        "abstract_chars": len(re.sub(r"\s", "", abstracts["abstract"])),
        "abstract_words": len(re.findall(r"\b[\w'-]+\b", abstracts["english"])),
        "cues": cues,
        "headings": [
            {"p": r["id"], "title": r["text"][:120]}
            for r in rows
            if r["role"] in ("h1", "h2")
        ],
        "sentence_median_chars": statistics.median(map(len, sentences))
        if sentences
        else None,
        "numeric_citations": len(re.findall(r"\[\d+[^]]*\]", text)),
        "caption_followed_by_body": [
            r["id"]
            for i, r in enumerate(rows[:-1])
            if r["role"] in ("figure", "table") and rows[i + 1]["role"] == "body"
        ],
        "chapters": ch,
        "paragraph_median": statistics.median(lens) if lens else None,
        "roles": dict(Counter(r["role"] for r in rows)),
    }


def template_rules(doc):
    for role in sorted(ROLES | {"page"}):
        rows = (
            doc["pages"]
            if role == "page"
            else [r for r in doc["rows"] if r["role"] == role]
        )
        for key in PAGE if role == "page" else FIELDS:
            hist = Counter()
            for row in rows:
                values = (
                    {row.get(key)}
                    if role == "page"
                    else {v for _, v in observe(row, key)}
                )
                if len(values) == 1 and value_ok(key, next(iter(values))):
                    hist.update(values)
            if not hist:
                continue
            val, n = hist.most_common(1)[0]
            if n / len(rows) >= 0.75:
                yield {
                    "role": role,
                    "key": key,
                    "value": val,
                    "status": "template",
                    "source": f"{doc['name']} · {LABELS[role]} {n}/{len(rows)}",
                }


def cached(path, cache, folder, extract):
    if not cache:
        return extract(path)
    key = sha(path)
    target = Path(cache) / folder / f"v612-{key}.json"
    if target.exists():
        entry = read(target)
        if entry["digest"] != key:
            raise ValueError("Cache identity mismatch")
        return entry["data"]
    data = extract(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8") as file:
        json.dump({"digest": key, "data": data}, file, ensure_ascii=False, indent=2)
    return data


def template_pdf(doc):
    return {
        "sha256": doc["sha256"],
        "pages": [
            {
                "page": n,
                "width": p["width"],
                "height": p["height"],
                "heading": next(
                    (r["text"][:100] for r in doc["rows"] if r["page"] == n), ""
                ),
            }
            for n, p in enumerate(doc["pages"], 1)
        ],
    }


def build(specs, template, samples, cache=None):
    pack = {
        "version": 1,
        "rules": [],
        "sources": [],
        "samples": [],
        "pending": [],
        "clauses": [],
    }
    for path in specs:
        pack["sources"].append({"name": Path(path).name, "sha256": sha(path)})
        count = 0
        lines = cached(path, cache, "guidelines", lambda p: list(source_lines(p)))
        for pos, (loc, line) in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            count += 1
            if not re.search(r"[\u3400-\u9fff]", line):
                loc = (
                    loc.replace("行", "line ")
                    .replace("页", "p. ")
                    .replace("段", "paragraph ")
                )
            source = f"{Path(path).name} {loc} · {line}"
            cid = f"C{len(pack['clauses']) + 1:04d}"
            context = " ".join(x.strip() for _, x in lines[max(0, pos - 1) : pos + 3])
            pack["clauses"].append({"id": cid, "source": source, "context": context})
            rules = list(parse(line))
            if re.search(
                r"(?i)\b(unless|except|optional|excluding)\b|除外|例外|但不适用",
                context,
            ) and not re.search(r"[.。!?]$", line):
                rules = []
            if not rules:
                pack["pending"].append(source)
            for role, key, value in rules:
                pack["rules"].append(
                    {
                        "role": role,
                        "key": key,
                        "value": value,
                        **(
                            {"orientation": "either"}
                            if key in ("width", "height")
                            else {}
                        ),
                        "status": "candidate",
                        "clause": cid,
                        "source": source,
                    }
                )
        if not count:
            raise ValueError(f"{path} 未提取到正文，请先识别扫描件再导入")
    if template and Path(template).suffix.lower() == ".pdf":
        info = cached(template, cache, "templates", lambda p: template_pdf(load(p)))
        pack["sources"].append(
            dict(info, name=Path(template).name, kind="pdf-template")
        )
        template = None
    if template:
        pack["sources"].append({"name": Path(template).name, "sha256": sha(template)})
        rules = cached(
            template, cache, "templates", lambda p: list(template_rules(load(p)))
        )
        for r in rules:
            pack["rules"].append(
                dict(
                    r,
                    source=Path(template).name
                    + " · "
                    + r["source"].rsplit(" · ", 1)[-1],
                )
            )
    for sample in samples:
        info = cached(sample, cache, "sample-styles", lambda p: fingerprint(load(p)))
        info["name"] = Path(sample).name
        if not any(x["sha256"] == info["sha256"] for x in pack["samples"]):
            pack["samples"].append(info)
    for i, r in enumerate(pack["rules"], 1):
        r["id"] = f"R{i:04d}"
    return validate(pack)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))
