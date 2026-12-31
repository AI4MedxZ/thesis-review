"""Cross-check cached Word fields, printed lists and actual page labels."""

import re
import unicodedata
from collections import Counter
from consistency import CAP, refkey


def key(t):
    return re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", t).casefold())


def entry(row):
    t = row["text"].strip()
    if row["role"] != "toc":
        return
    m = re.match(r"(.+?)(?:\s+|[.…·]{2,})(\d+)\s*$", t)
    if not m:
        return
    title = m[1].rstrip(" .·…")
    head = re.match(
        r"(?:第\s*[一二三四五六七八九十百\d]+\s*章|(?:chapter\s+)?\d+(?:[.．]\d+)*)",
        title,
        re.I,
    )
    cap = CAP.match(title)
    if not (head or cap):
        return
    kind, num = refkey(cap) if cap else ("section", head[0])
    return dict(p=row["id"], kind=kind, label=num, cache=int(m[2]), title=title)


def page_numbers(pages):
    # Trust consecutive visible page labels only. Never infer pages from a TOC offset.
    candidates = {}
    for i, t in enumerate(pages, 1):
        for m in (
            re.match(r"^\s*[-–—]?\s*(\d{1,5})(?=\s|$)", t),
            re.search(r"(?:^|\s)(\d{1,5})\s*[-–—]?\s*$", t),
        ):
            if m:
                candidates.setdefault(i, set()).add(int(m[1]))
    result = {}
    for i, nums in candidates.items():
        valid = [
            n for n in nums if any(n + d in candidates.get(i + d, ()) for d in (-1, 1))
        ]
        if len(valid) == 1:
            result[i] = valid[0]
    return result


def compare(doc, pages, images):
    """Match using independent text anchors. Ambiguous hits stay open."""
    entries = [x for r in doc["rows"] if (x := entry(r))]
    printed = page_numbers(pages)
    fields = []
    for i, t in enumerate(pages, 1):
        pos = 0
        for match in re.finditer(r"(?:[.·…]\s*){2,}(\d+)(?=\s|$)", t):
            fields.append((i, key(t[pos : match.start()]), int(match[1])))
            pos = match.end()
    clean = [
        key(re.sub(r"^\s*" + str(printed.get(i)) + r"\s+", "", t))
        for i, t in enumerate(pages, 1)
    ]
    listed = set()
    for x in entries:
        name = key(x["title"])
        found = [(i, n) for i, t, n in fields if name[:30] in t]
        if len(found) == 1:
            x["list_page"], x["export"] = found[0]
            listed.add(x["list_page"])

    def locate(name, heading=False):
        for size in (24, 48, 90):
            hits = [
                i
                for i, t in enumerate(clean, 1)
                if i not in listed and name[:size] in t
            ]
            if len(hits) == 1:
                return hits[0]
            if heading and hits:
                top = [i for i in hits if clean[i - 1].find(name[:size]) < 32]
                if len(top) == 1:
                    return top[0]
            if not hits:
                break

    results = []
    for x in entries:
        page = locate(key(x.pop("title")), x["kind"] == "section")
        actual = printed.get(page)
        export = x.get("export")
        state = (
            "unknown"
            if actual is None or export is None
            else "export_mismatch"
            if actual != export
            else "cache_changed"
            if actual != x["cache"]
            else "match"
        )
        results.append(dict(x, physical=page, actual=actual, state=state))
    figures = []
    pics = doc.get("picture_paragraphs", [])
    rows = doc["rows"]
    for i, r in enumerate(rows):
        if r["role"] != "figure":
            continue
        m = CAP.match(r["text"])
        if not m:
            continue
        cp = locate(key(r["text"]))
        nextrow = rows[i + 1] if i + 1 < len(rows) else {}
        legend = None
        if nextrow.get("role") in ("body", "other") and re.match(
            r"^(?:[（(][A-Za-z0-9]|[注說说]|Note[s]?\b|Legend\b|Abbreviations\b)",
            nextrow["text"],
            re.I,
        ):
            legend = locate(key(nextrow["text"]))
        near = [p for p in pics if 0 <= r["id"] - p <= 3]
        figures.append(
            dict(
                label=refkey(m)[1],
                p=r["id"],
                caption=cp,
                legend=legend,
                picture_p=max(near) if near else None,
            )
        )
    # Resolve picture order only if every pairing is locally plausible.
    paired = [x for x in figures if x["caption"] and x["picture_p"]]
    sequence = []
    if paired:
        left = min(x["caption"] for x in paired) - 1
        right = max(x["caption"] for x in paired) + 1
        sequence = [
            i for i, n in enumerate(images, 1) if left <= i <= right for _ in range(n)
        ]
    ordered = (
        len(sequence) == len(paired)
        and len({x["picture_p"] for x in paired}) == len(paired)
        and all(0 <= x["caption"] - page <= 1 for page, x in zip(sequence, paired))
    )
    anchors = {x["p"]: p for x, p in zip(paired, sequence)} if ordered else {}
    for x in figures:
        cp = x["caption"]
        ip = anchors.get(x["p"])
        if (
            not ip
            and cp
            and x["picture_p"]
            and 1 < cp <= len(images)
            and images[cp - 1] == 0
            and images[cp - 2] > 0
        ):
            ip = cp - 1
        x["picture"] = ip
        x["issues"] = []
        if cp and ip and ip != cp:
            x["issues"].append("image_caption")
        if cp and x["legend"] == cp + 1:
            x["issues"].append("caption_legend")
    return dict(
        index=results,
        counts=dict(Counter(x["state"] for x in results)),
        figures=figures,
        paired=len(anchors),
    )


def read_pages(path):
    from pypdf import PdfReader

    with open(path, "rb") as stream:
        return [
            " ".join((p.extract_text() or "").split()) for p in PdfReader(stream).pages
        ]
