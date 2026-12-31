"""Read the main story of a transitional Word document, without launching Word."""

import hashlib
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAIN = "word/document.xml"
CN = re.compile(r"[\u3400-\u9fff]")
LAT = re.compile(r"[A-Za-z]")
LABELS = {
    "body": "正文",
    "h1": "一级标题",
    "h2": "二级标题",
    "h3": "三级标题",
    "abstract": "中文摘要正文",
    "english": "英文摘要正文",
    "german": "德文总结正文",
    "keywords": "关键词",
    "figure": "图题",
    "table": "表题",
    "ref": "参考文献条目",
    "front": "前置或未归类",
    "title": "功能页标题",
    "toc": "目录项",
    "other": "其他",
    "page": "页面",
    "doc": "全文",
}
SPECIAL = {
    "tableofcontents": "toc",
    "contents": "toc",
    "图目录": "toc",
    "表目录": "toc",
    "插图目录": "toc",
    "图表目录": "toc",
    "zusammenfassung": "german",
    "deutschezusammenfassung": "german",
    "englishsummary": "english",
    "germansummary": "german",
    "summary(german)": "german",
    "summary(english)": "english",
    "summary(deutsch)": "german",
    "summary(englisch)": "english",
    "zusammenfassung(deutsch)": "german",
    "zusammenfassung(englisch)": "english",
    "英文总结": "english",
    "德文总结": "german",
    "德文摘要": "german",
    "summary": "english",
    "englishabstract": "english",
    "eidesstattlicheversicherung": "other",
    "curriculumvitae": "other",
    "erklärung": "other",
    "listoffigures": "toc",
    "listoftables": "toc",
    "bibliography": "ref",
    "workscited": "ref",
    "referencelist": "ref",
    "referenceslist": "ref",
    "listofreferences": "ref",
    "acknowledgements": "other",
    "acknowledgments": "other",
    "appendix": "other",
    "appendices": "other",
    "declaration": "other",
    "abbreviations": "other",
    "listofabbreviations": "other",
    "摘要": "abstract",
    "中文摘要": "abstract",
    "abstract": "english",
    "英文摘要": "english",
    "目录": "toc",
    "参考文献": "ref",
    "references": "ref",
    "致谢": "other",
    "附录": "other",
    "声明": "other",
    "原创性声明": "other",
    "学位论文原创性声明": "other",
}
ALIASES = {
    "simsun": "宋体",
    "simhei": "黑体",
    "kaiti": "楷体",
    "fangsong": "仿宋",
    "microsoft yahei": "微软雅黑",
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def attr(node, key="val", default=None):
    return node.get(W + key, default) if node is not None else default


def flat(el):
    return "".join(
        (n.text or "")
        if n.tag == W + "t"
        else " "
        if n.tag in (W + "tab", W + "br")
        else ""
        for n in el.iter()
    ).strip()


def walk(el, tag):
    for n in el:
        if n.tag == W + tag:
            yield n
        elif n.tag in [
            W + t
            for t in (
                "ins",
                "moveTo",
                "sdt",
                "sdtContent",
                "smartTag",
                "hyperlink",
                "fldSimple",
                "customXml",
            )
        ]:
            yield from walk(n, tag)


def props(pr, out, style=False):
    if pr is None:
        return
    for node in pr:
        name = node.tag.split("}")[-1]
        v = attr(node)
        if name == "sz" and v:
            out["size"] = int(v) / 2
        if name == "b":
            on = v not in ("0", "false", "off")
            if not style:
                out["bold"] = on
            elif on:
                out["bold"] = not out.get("bold", False)
        if name == "rFonts":
            for key, prop in [("eastAsia", "cn"), ("ascii", "latin")]:
                theme = attr(node, key + "Theme")
                if theme:
                    out[prop] = None
                elif attr(node, key):
                    font = attr(node, key)
                    out[prop] = ALIASES.get(font.lower(), font)
        if name == "jc":
            out["align"] = {"start": "left", "end": "right"}.get(v, v)
        if name == "outlineLvl":
            out["level"] = int(v)
        if name == "spacing" and pr.tag == W + "pPr":
            if attr(node, "line"):
                rule = attr(node, "lineRule", "auto")
                val = int(attr(node, "line"))
                out["line"] = (
                    f"{val / 240:g}倍"
                    if rule == "auto"
                    else ("固定" if rule == "exact" else "最小") + f"{val / 20:g}磅"
                )
            for side in ("before", "after"):
                if attr(node, side):
                    out[side] = int(attr(node, side)) / 20
                if attr(node, side + "Lines") or attr(node, side + "Autospacing") in (
                    "1",
                    "true",
                ):
                    out[side] = None
        if name == "ind":
            if attr(node, "firstLineChars") is not None:
                out["indent"] = f"{int(attr(node, 'firstLineChars')) / 100:g}字符"
            elif attr(node, "firstLine") is not None:
                out["indent"] = f"{int(attr(node, 'firstLine')) / 20:g}磅"
            if attr(node, "hanging") or attr(node, "hangingChars"):
                out["indent"] = None


def classify(text, style, level, zone):
    compact = re.sub(r"\s+", "", text).lower()
    if re.match(r"^(toc|目录)\s*\d", style, re.IGNORECASE):
        return "toc", zone
    if re.match(
        r"^(table of figures|图表目录|插图目录)", style, re.IGNORECASE
    ) or re.search(r"(?:[.·…]\s*){3,}\d+\s*$", text):
        return "toc", zone
    if re.match(
        r"^(?:angabenzu(?:den)?verwendetenki|erklärungüberdienichtverwendungvonki|aiusedeclaration|人工智能使用声明)",
        compact,
    ):
        return "title", "other"
    if style.casefold().strip() in {"endnote bibliography","bibliography","zotero bibliography"} and compact not in SPECIAL:
        return "ref", zone
    if "caption" in style.casefold() and re.match(r"(?i)^appendix\s+[a-z0-9]+[.:]",text):
        return "title", "other"
    if compact in SPECIAL:
        return "title", SPECIAL[compact]
    if re.match(r"^appendix\s+[a-z0-9]\b", text, re.IGNORECASE) and not re.search(
        r"(?i)\b(?:shows?|provides?|presents?|contains?)\b|[.]\s", text
    ):
        return "title", "other"
    if re.match(r"^(?:key\s*words|index terms)\s*[:：—-]", text, re.IGNORECASE):
        return "keywords", "front"
    special = re.match(r"^(\d+(?:\.\d+)*)\.?\s+(.+)$", text)
    if special:
        name = re.sub(r"\s+", "", special[2]).lower()
        if name in SPECIAL and SPECIAL[name] in {
            "ref",
            "english",
            "german",
            "abstract",
        }:
            return ("h1" if "." not in special[1] else "h2"), SPECIAL[name]
    if zone == "toc" and re.match(
        r"^(?:figure|fig\.?|table|图|表)\s*\d", text, re.IGNORECASE
    ):
        return "toc", zone
    en_caption = re.match(
        r"^(figure|fig\.?|table)(?:\s+|(?=\d+[.:]))(\d+(?:[.-]\d+)*|[IVXLCDM]+)(:|[–—]|\.(?!\d)|\s|$)",
        text,
        re.IGNORECASE,
    )
    if (
        en_caption
        and not re.match(
            r"^(?:and|or|in|of|to|is|are|was|has|depicts|provides|evaluates|displays|compares|describes|outlines|contains)\b",
            text[en_caption.end() :].strip(),
            re.IGNORECASE,
        )
        and (
            "caption" in style.lower()
            or (
                en_caption[3] in (".", ":", "–", "—")
                and not re.match(
                    r"^(?:shows?|presents?|illustrates?|lists|reports?|demonstrates?)\b",
                    text[en_caption.end() :].strip(),
                    re.IGNORECASE,
                )
            )
            or not re.search(
                r"\b(shows?|illustrates?|summari[sz]es?|presents?|lists|reports?|demonstrates?)\b",
                text,
                re.IGNORECASE,
            )
        )
    ):
        return ("table" if en_caption[1].lower() == "table" else "figure"), zone
    if re.match(r"^(?:关键词|关键字|key\s*words)\s*[：:]", text, re.IGNORECASE):
        return "keywords", "front"
    if re.match(r"^(?:摘\s*要|abstract)\s*[：:]", text, re.IGNORECASE):
        summary_role = "english" if compact.startswith("a") else "abstract"
        return (
            summary_role if re.split(r"[：:]", text, 1)[-1].strip() else "title"
        ), summary_role
    if re.match(r"^(?:附录\s*[A-Z一二三四五六\d]|致\s*谢$)", text):
        return "title", "other"
    if re.match(
        r"^[图表]\s*\d+(?:[.．\-–－]\d+)*(?:\s+|[：:、]|$)", text
    ) and not re.search(r"[。！？]$", text):
        return ("figure" if text[0] == "图" else "table"), zone
    m = re.match(r"^(?:heading|标题)\s*(\d+)", style, re.IGNORECASE)
    rank = int(m[1]) if m else level + 1 if level is not None and level < 9 else None
    if (
        not rank
        and len(text) < 120
        and not text.endswith(".")
        and (
            re.match(
                r"^chapter\s+(?:\d+|[ivxlcdm]+|one|two|three|four|five|six|seven|eight|nine|ten)\b(?!\.\d)",
                text,
                re.IGNORECASE,
            )
            or compact
            in {
                "introduction",
                "literaturereview",
                "relatedwork",
                "methodology",
                "methods",
                "results",
                "discussion",
                "conclusion",
                "conclusions",
                "resultsanddiscussion",
                "conclusionsandfuturework",
            }
        )
    ):
        rank = 1
    if (
        not rank
        and len(text) < 240
        and not re.search(r"[。；！？.]$", text)
        and re.match(r"^\d+(?:[.．]\d+){1,2}\s+[A-Z\u3400-\u9fff]", text)
    ):
        rank = 1 + len(re.findall("[.．]", text.split()[0]))
    if not rank and len(text) < 90 and not re.search(r"[。；！？.]$", text):
        if re.match(r"^第\s*[零〇一二三四五六七八九十百\d]+\s*章", text) or compact in (
            "绪论",
            "引言",
            "结论",
            "总结与展望",
        ):
            rank = 1
        elif re.match(r"^\d+(?:[.．]\d+){0,3}\s+[^\W\d_]", text):
            rank = 1 + len(re.findall("[.．]", text.split()[0]))
    if rank:
        return (f"h{rank}" if rank <= 3 else "other"), "body"
    return zone, zone


def resolved(doc, pack):
    ov = pack.get("overrides")
    if not ov:
        return doc
    if ov.get("sha256") != doc["sha256"]:
        raise ValueError("段落角色映射与当前稿件不匹配")
    rows = [dict(r) for r in doc["rows"]]
    lookup = {r["id"]: r for r in rows}
    for num, role in ov["roles"].items():
        if int(num) not in lookup or role not in set(LABELS) - {"doc", "page"}:
            raise ValueError("未知段号或角色")
        lookup[int(num)]["role"] = role
    return dict(doc, rows=assign_chapters(rows))


def assign_chapters(rows):
    chapter = ""
    for r in rows:
        if r["role"] in ("title", "h1"):
            chapter = r["text"][:100]
        r["chapter"] = chapter
    return rows


def load(path):
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        from pdfinput import extract

        return extract(path)
    if path.suffix.lower() != ".docx":
        raise ValueError("论文和模板请先用 Word 另存为 .docx")
    with ZipFile(path) as z:

        def xml(name):
            if z.getinfo(name).file_size > 100_000_000:
                raise ValueError("单个 XML 超过 100 MB，请分卷检查")
            return ET.fromstring(z.read(name))

        root = xml(MAIN)
        styles = (
            xml("word/styles.xml")
            if "word/styles.xml" in z.namelist()
            else ET.Element(W + "styles")
        )
        numbering = (
            xml("word/numbering.xml") if "word/numbering.xml" in z.namelist() else None
        )
        fields = [n.text or "" for n in root.iter(W + "instrText")] + [
            attr(n, "instr", "") for n in root.iter(W + "fldSimple")
        ]
    body = root.find(W + "body")
    if body is None:
        raise ValueError("未找到 Word 正文，请另存为普通 Word 文档（非 Strict）")
    catalog = {attr(x, "styleId"): x for x in styles.findall(W + "style")}
    default = next(
        (
            i
            for i, s in catalog.items()
            if attr(s, "default") == "1" and attr(s, "type") == "paragraph"
        ),
        "Normal",
    )
    defaults = {
        "bold": False,
        "align": "left",
        "indent": "0字符",
        "before": 0,
        "after": 0,
        "line": "1倍",
    }
    for kind in ("pPr", "rPr"):
        props(styles.find(f"{W}docDefaults/{W}{kind}Default/{W}{kind}"), defaults)

    def apply(sid, values):
        chain = []
        while sid in catalog and sid not in chain:
            chain.append(sid)
            sid = attr(catalog[sid].find(W + "basedOn"))
        for key in reversed(chain):
            for k in ("pPr", "rPr"):
                props(catalog[key].find(W + k), values, True)

    rows = []
    zone = "front"
    chapter = ""
    sections = []
    from numbering import Numbering, tables

    counter = Numbering(numbering, catalog)
    paragraphs = list(walk(body, "p"))
    pictures = []
    for i, p in enumerate(paragraphs, 1):
        if (
            any(True for _ in p.iter(W + "drawing"))
            or p.find(".//" + W + "pict") is not None
        ):
            pictures.append(i)
        pp = p.find(W + "pPr")
        sec = p.find(f"{W}pPr/{W}sectPr")
        if sec is not None:
            sections.append(sec)
        sid = attr(p.find(f"{W}pPr/{W}pStyle"), default=default)
        style = (
            attr(catalog[sid].find(W + "name"), default=sid) if sid in catalog else sid
        )
        base = defaults.copy()
        apply(sid, base)
        props(pp, base)
        runs = []
        for j, r in enumerate(walk(p, "r"), 1):
            t = "".join(
                (n.text or "")
                if n.tag == W + "t"
                else " "
                if n.tag in (W + "br", W + "tab")
                else ""
                for n in r
            )
            if not t:
                continue
            val = base.copy()
            rp = r.find(W + "rPr")
            apply(attr(r.find(f"{W}rPr/{W}rStyle")), val)
            props(rp, val)
            runs.append({"id": j, "text": t, "fmt": val})
        t = "".join(r["text"] for r in runs).strip()
        if not t:
            continue
        role, zone = classify(t, style, base.get("level"), zone)
        numbering_info = counter.resolve(sid, pp, role)
        if numbering_info:
            role = "h" + str(numbering_info["level"])
            if zone == "front":
                zone = "body"
        if role in ("h1", "title"):
            chapter = t[:50]
        rows.append(
            {
                "id": i,
                **({"numbering": numbering_info} if numbering_info else {}),
                "text": t,
                "role": role,
                "chapter": chapter,
                "style": style,
                "fmt": base,
                "runs": runs,
            }
        )
    if not rows:
        raise ValueError(
            "未提取到可检查的文字段落。请确认正文不是图片、文本框或纯表格。"
        )
    if body.find(W + "sectPr") is not None:
        sections.append(body.find(W + "sectPr"))
    pages = []
    for sec in sections:
        dims = {}
        for prop, key in (
            ("top", "top"),
            ("bottom", "bottom"),
            ("left", "left"),
            ("right", "right"),
            ("header", "header"),
            ("footer", "footer"),
            ("width", "w"),
            ("height", "h"),
        ):
            v = attr(sec.find(W + ("pgSz" if key in ("w", "h") else "pgMar")), key)
            if v is not None:
                dims[prop] = round(int(v) * 25.4 / 1440, 2)
        pages.append(dims)
    return {
        "name": path.name,
        "format": "docx",
        "sha256": sha(path),
        "rows": rows,
        "pages": pages,
        "toc": any(re.search(r"\bTOC\b", s, re.IGNORECASE) for s in fields),
        "revisions": any(
            next(root.iter(W + k), None) is not None
            for k in ("ins", "del", "moveFrom", "moveTo", "rPrChange", "pPrChange")
        ),
        "table_data": tables(body, paragraphs, rows),
        "picture_paragraphs": pictures,
        "tables": len(list(body.iter(W + "tbl"))),
        "drawings": len(list(body.iter(W + "drawing"))),
    }


def observe(row, key):
    if key not in ("cn", "latin", "digits", "size", "bold"):
        yield None, row["fmt"].get(key)
        return
    for run in row["runs"]:
        text = run["text"]
        if not text.strip():
            continue
        if key == "cn" and not CN.search(text):
            continue
        if key == "latin" and not LAT.search(text):
            continue
        if key == "digits" and not re.search(r"[0-9]", text):
            continue
        yield run["id"], run["fmt"].get("latin" if key == "digits" else key)


def language(doc):
    body = " ".join(r["text"] for r in doc["rows"] if r["role"] == "body") or " ".join(
        r["text"] for r in doc["rows"]
    )
    return "zh" if len(CN.findall(body)) * 3 >= len(LAT.findall(body)) else "en"
