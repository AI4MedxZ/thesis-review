"""Read the text layer in physical page order. Never synthesize Word properties."""

import re
from collections import Counter

from word import SPECIAL, assign_chapters, classify, sha


def lines_of(page):
    lines = []
    for l in page.extract_text_lines(x_tolerance_ratio=0.18):
        t = l["text"].strip()
        if not t:
            continue
        if (
            l["top"] < page.height * 0.075 or l["bottom"] > page.height * 0.91
        ) and re.fullmatch(
            r"(?:.{0,90}\|\s*)?\d{1,4}|CHAPTER \d+\..*|CONTENTS|BIBLIOGRAPHY|APPENDIX [A-Z]\..*",
            t,
        ):
            continue
        cs = l["chars"]
        sz = Counter(round(c["size"], 1) for c in cs).most_common(1)[0][0]
        bold = sum(
            bool(re.search("bold|cmbx|cmmib|黑体", c["fontname"], re.IGNORECASE))
            for c in cs
        ) > 0.65 * len(cs)
        lines.append(
            {
                "text": t,
                "bold": bold,
                "size": sz,
                "box": [round(l[k], 2) for k in ("x0", "top", "x1", "bottom")],
            }
        )
    return lines


def paired(lines):
    """Infer a pair only when two distinct title + prose blocks have language evidence."""
    starts = [
        i
        for i, l in enumerate(lines)
        if l["bold"] and (not i or not lines[i - 1]["bold"])
    ]
    if len(starts) != 2 or starts[0] > 1:
        return {}
    out = {}
    for i, end in zip(starts, [starts[1], len(lines)]):
        t = " ".join(l["text"] for l in lines[i:end] if not l["bold"]).lower()
        if len(t) < 160:
            return {}
        de = len(re.findall(r"\b(?:der|die|das|und|ist|werden|von|des|mit|eine)\b", t))
        en = len(re.findall(r"\b(?:the|and|is|with|for|from|of|to)\b", t))
        if max(de, en) < 4 or de == en:
            return {}
        role = "german" if de > en else "english"
        for j in range(i, end):
            if not lines[j]["bold"]:
                out[j] = role
    return out if len(set(out.values())) == 2 else {}


def body_font(raw, fallback):
    """Vote per page so dense bibliographies cannot dominate by line count."""
    votes=Counter()
    for lines in raw:
        sizes=Counter(l["size"] for l in lines if l["box"][1]>70
                      and len(l["text"])>=26 and not l["bold"])
        if sizes:
            votes[sizes.most_common(1)[0][0]]+=1
    return votes.most_common(1)[0][0] if votes else fallback


def blocks(lines, page, rows, zone, body_size):
    pair = paired(lines) if zone == "front" else {}
    leaders = sum(bool(re.search(r"(?:[.…·]\s*){3,}\d+$", l["text"])) for l in lines)
    toc = (leaders >= 3 and not re.match(r"(?i)^appendix", lines[0]["text"])) or (
        lines
        and re.sub(r"\s+", "", lines[0]["text"]).lower()
        in {"contents", "listoffigures", "listoftables", "目录", "图目录", "表目录"}
    )
    keyword_end=max((i for i,line in enumerate(lines)
                     if re.match(r"(?i)^(?:key\s*words|关\s*键\s*词|主题词)\s*[:：]",line["text"])), default=-1)
    prev = None
    for i, l in enumerate(lines):
        t, box = l["text"], l["box"]
        key = re.sub(r"\s+", "", t).lower()
        large = l["size"] > body_size * 1.12
        emph = large or l["bold"]
        style = "PDF"
        numbered = re.match(
            r"^(\d+(?:[.．]\d+){0,3})[.、]?\s*((?:[^\W\d_]|\d+[a-zA-Z]).*)$", t
        )
        if (
            numbered
            and not re.match(r"^[.、]?\s+", t[len(numbered[1]):])
            and not re.match(r"[\u3400-\u9fff]", numbered[2])
        ):
            numbered = None
        if toc:
            role, zone = "toc", "toc"
        elif pair:
            role = pair.get(i, "front")
            if role in ("english", "german"):
                style = "inferred-summary"
        elif (
            prev
            and re.fullmatch(r"CHAPTER\s+(?:\d+|[IVX]+)", prev["text"], re.IGNORECASE)
            and large
        ):
            prev["text"] += " " + t
            prev["bbox"][3] = box[3]
            continue
        elif (
            key in SPECIAL
            or (
                key
                in {
                    "introduction",
                    "methods",
                    "methodology",
                    "results",
                    "discussion",
                    "conclusion",
                    "conclusions",
                    "引言",
                    "绪论",
                    "结论",
                    "总结与展望",
                }
                and (emph or i == 0 or zone in ("front", "toc"))
            )
            or re.match(
                r"^(?:CHAPTER\s+\w+(?![\w.])|第.{1,9}章|APPENDIX [A-Z]$)",
                t,
                re.IGNORECASE,
            )
        ):
            role, zone = classify(t, style, None, zone)
        elif zone in ("abstract","english","german") and i<=keyword_end:
            role=zone
        elif (zone in ("abstract","english","german") and numbered
              and not large and "." not in numbered[1]
              and re.match(r"^\d+[.、]\s*",t)
              and not re.match(r"(?i)^\d+[.、]\s*(?:introduction|引言|绪论|前言)$",t)):
            role=zone
        elif (
            numbered
            and (zone != "other" or large)
            and (
                emph
                or (
                    len(t) < 65
                    and len(numbered[2]) >= 4
                    and not re.search(r"[.;,。]$", t)
                    and zone not in ("other", "ref")
                    and ("." in numbered[1] or i == 0)
                    and numbered[2][0].isupper()
                )
            )
            and not re.match(r"^(?:to |and |or |vs\.|[a-z]\))", numbered[2])
        ):
            rank = 1 + len(re.findall(r"[.．]", numbered[1]))
            role = "h" + str(rank) if rank <= 3 else "other"
            zone = SPECIAL.get(re.sub(r"\s+", "", numbered[2]).lower(), "body")
        elif (re.match(r"^[图表]\s*\d+(?:[.．-]\d+)*",t)
              and (l["size"] < body_size*.97 or l.get("near_image") or l["bold"])
              and not re.match(r"^[图表]\s*[\d.．-]+\s*(?:中|显示|所示|可见|和|与|为|的|说明|展示)",t)):
            role="figure" if t.startswith("图") else "table"
        elif zone == "ref":
            role = "ref"
        elif zone == "other" and not re.match(
            r"^(?:Figure|Table|图|表)\s*\d", t, re.IGNORECASE
        ):
            role = "other"
        elif re.match(
            r"^(?:fig(?:ure)?\.?|table|图|表)\s*\d+(?:[.-]\d+)*(?:[:：]|\.(?!\d))\s*(?!shows?\b)",
            t,
            re.IGNORECASE,
        ) and not re.match(
            r"^(?:figure|table)\s*\d+\.\d+\s+(?:shows?|lists|presents?|illustrates?)\b",
            t,
            re.IGNORECASE,
        ):
            role = "table" if re.match("table|表", t, re.IGNORECASE) else "figure"
        elif zone in ("english", "abstract", "german"):
            role = zone
        elif l["size"] < body_size * 0.88 or re.match(r"^[\d.]+\s*[()≥<-]", t):
            role = "other"
        elif (
            (large or (emph and zone in ("front", "toc")))
            and not numbered
            and zone not in ("front", "toc")
            and len(t) < 65
        ):
            role, new = classify(t, style, None, zone)
            if role in ("h1", "h2", "h3"):
                zone = new
        else:
            role = zone if zone != "toc" else "front"
            if role == "body" and re.match(
                r"^(?:Figure|Table|图|表)\s*\d", t, re.IGNORECASE
            ):
                maybe, _ = classify(t, style, None, zone)
                if (
                    maybe in ("figure", "table")
                    and not re.search(
                        r"(?i)^(?:figure|table)\s*[\d.]+\s+(?:and|or|in|of|to|is|was|are|has|depicts)\b",
                        t,
                    )
                    and not re.match(r"^(?:Figure|Table)\s*[\d.]+\)", t, re.IGNORECASE)
                ):
                    role = maybe
        if role in ("figure","table","other") and zone=="body" and re.match(r"^[图表]\s*[\d.．-]+\s*(?:所示|显示|中|说明|展示|可见|和|与|为|的)",t):
            role="body"
        if (
            prev
            and role in ("body", "english", "german", "abstract")
            and prev["role"] == role
            and len(prev["text"]) < 1200
            and not re.search(r"[.!?。！？:]$", prev["text"])
            and box[1] - prev["bbox"][3] < l["size"] * 1.65
            and not re.match(r"^(?:[•·]|[ivx]+\.)\s", t)
        ):
            sep = "" if re.search(r"[\u3400-\u9fff]$", prev["text"]) else " "
            prev["text"] += sep + t
            prev["bbox"] = [
                min(prev["bbox"][0], box[0]),
                prev["bbox"][1],
                max(prev["bbox"][2], box[2]),
                box[3],
            ]
            continue
        prev = {
            "id": len(rows) + 1,
            "page": page,
            "bbox": box,
            "text": t,
            "role": role,
            "style": style,
            "fmt": {},
            "runs": [],
        }
        rows.append(prev)
    return zone


def align_summary(rows):
    # Repair premature section changes only within a matching title/keyword pair.
    start=None
    for i,row in enumerate(rows):
        text=re.sub(r"\s","",row["text"]).lower()
        if row["role"] in ("title","toc","ref") or re.match(r"^(?:第.{1,6}章|chapter\d)",text):
            start=None
            if row["role"]=="title" and SPECIAL.get(text) in ("abstract","english"):
                start=i
                lang=SPECIAL[text]
        elif start is not None and row["page"]-rows[start]["page"]<=8:
            if re.match(r"^(keywords|关键词|主题词)[:：]",text):
                if text.startswith("keywords")== (lang=="english"):
                    for j in range(start+1,i+1):
                        if rows[j]["role"] in ("h1","h2","h3","body","front","keywords"):
                            rows[j]["role"]=lang
                start=None


def extract(path):
    from pdf_errors import reading_pdf
    with reading_pdf(path, "pdfplumber"):
        return _extract(path)


def _extract(path):
    import pdfplumber

    pages = []
    raw = []
    sizes = Counter()
    with pdfplumber.open(path) as pdf:
        for i, p in enumerate(pdf.pages, 1):
            lines = lines_of(p)
            for line in lines:
                line["near_image"]=any(0 <= line["box"][1]-im["bottom"] < 32 for im in p.images)
            raw.append(lines)
            for l in lines:
                if len(l["text"]) > 45:
                    sizes[l["size"]] += len(l["text"])
            items = lines + [
                {"box": [a["x0"], a["top"], a["x1"], a["bottom"]]} for a in p.images
            ]
            flags = []
            main = [
                l
                for l in items
                if l["box"][3] > p.height * 0.09 and l["box"][1] < p.height * 0.91
            ]
            if not main:
                flags.append("blank_or_graphics_only")
            elif max(l["box"][3] for l in main) < p.height * 0.42 and i < len(
                pdf.pages
            ):
                flags.append("large_bottom_gap")
            if any(
                l["box"][0] < -1
                or l["box"][2] > p.width + 1
                or l["box"][1] < -1
                or l["box"][3] > p.height + 1
                for l in lines
            ):
                flags.append("overflow")
            pages.append(
                {
                    "width": round(p.width * 25.4 / 72, 2),
                    "height": round(p.height * 25.4 / 72, 2),
                    "images": len(p.images),
                    "words": sum(len(l["text"].split()) for l in lines),
                    "flags": flags,
                }
            )
            p.close()
    rows = []
    zone = "front"
    typical = sizes.most_common(1)[0][0] if sizes else 11
    typical=body_font(raw,typical)
    repeated=Counter(line["text"] for lines in raw for line in lines
                     if line["box"][1]<65 and line["size"]<typical)
    for n, lines in enumerate(raw, 1):
        lines=[l for l in lines if not (
            (l["box"][1]<65 and (l["size"]<typical or (l["size"]<=typical and not l["bold"] and repeated[l["text"]]>=3)) and
             (repeated[l["text"]]>1 or re.search(r"学位论文|University.*(?:Master|Doctor)|^第.{1,6}章",l["text"])))
            or (l["box"][1]>pages[n-1]["height"]*72/25.4*.9 and re.fullmatch("[IVXLCDM]+",l["text"])))]
        zone = blocks(lines, n, rows, zone, typical)
    align_summary(rows)
    if not rows:
        from pdf_errors import no_text
        raise no_text(path)
    return {
        "name": path.name,
        "format": "pdf",
        "sha256": sha(path),
        "rows": assign_chapters(rows),
        "pages": pages,
        "toc": None,
        "revisions": None,
        "tables": None,
        "drawings": None,
        "no_text_pages": [i for i, p in enumerate(pages, 1) if not p["words"]],
    }


def render(path, doc, dest):
    from pdf_errors import reading_pdf
    with reading_pdf(path, "pypdfium2", "Pillow"):
        return _render(path, doc, dest)


def _render(path, doc, dest):
    from pathlib import Path

    import pypdfium2 as pdfium

    directory = Path(dest) / "pages"
    directory.mkdir(parents=True, exist_ok=False)
    images = pdfium.PdfDocument(str(path))
    pages = []
    flags = []
    try:
        for i, p in enumerate(doc["pages"], 1):
            page = images[i - 1]
            png = directory / f"{i:04d}.png"
            try:
                page.render(scale=min(1.7, 2200 / max(page.get_size()))).to_pil().save(
                    png, compress_level=2
                )
            finally:
                page.close()
            pages.append(
                {
                    "page": i,
                    "image": "pages/" + png.name,
                    "words": p["words"],
                    "images": p["images"],
                }
            )
            flags.extend({"page": i, "code": f} for f in p["flags"])
    finally:
        images.close()
    for a, b in zip(doc["rows"], doc["rows"][1:]):
        if a["page"] < b["page"] and a["role"] in ("h1", "h2", "h3"):
            flags.append(
                {
                    "page": a["page"],
                    "code": "possible_orphan_heading",
                    "paragraph": a["id"],
                }
            )
    return {
        "sha256": doc["sha256"],
        "pages": pages,
        "flags": flags,
        "anchors": {str(r["id"]): r["page"] for r in doc["rows"]},
        "matched": 1.0,
        "direct": True,
    }
