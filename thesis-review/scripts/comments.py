"""Anchor native Word comments to runs, preserving original ZIP parts where possible."""

from collections import defaultdict
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from word import MAIN, W, sha, walk


def annotate(src, report, dest, ids=None):
    if Path(src).suffix.lower() != ".docx":
        raise ValueError("PDF is read-only / PDF 仅供只读检查")
    from docx import Document
    from docx.text.paragraph import Paragraph
    from docx.text.run import Run
    from lxml import etree as xml

    from presentation import describe

    if sha(src) != report["document"]["sha256"]:
        raise ValueError("Stale report / 稿件版本已变化")
    if report["document"]["revisions"]:
        raise ValueError(
            "Resolve tracked changes on a separate copy first / 请先核对未决修订"
        )
    if Path(dest).suffix.lower() != ".docx":
        raise ValueError("Expected new .docx")
    doc = Document(src)
    if not hasattr(doc, "add_comment"):
        raise ValueError("python-docx >= 1.2 required")
    pars = list(walk(doc._element.body, "p"))
    en = report.get("output_lang", report.get("language")) == "en"
    groups = defaultdict(list)
    skipped = []
    if ids and set(ids) - {f["id"] for f in report["findings"]}:
        raise ValueError("Unknown ID")
    for f in report["findings"]:
        if ids and f["id"] not in ids:
            continue
        if not ids and f.get("decision"):
            skipped.append(f["id"])
            continue
        pos = f["paragraph"]
        if not pos:
            skipped.append(f["id"])
            continue
        p = pars[pos - 1]
        runs = list(walk(p, "r"))
        if any(
            n.tag
            in {
                W + "instrText",
                W + "fldChar",
                W + "fldSimple",
                W + "commentRangeStart",
                W + "commentRangeEnd",
                W + "commentReference",
                W + "drawing",
                W + "pict",
                W + "object",
            }
            for n in p.iter()
        ):
            skipped.append(f["id"])
            continue
        indexes = [
            i
            for i, r in enumerate(runs, 1)
            if r.getparent() is p
            and any((x.text or "").strip() for x in r.iter(W + "t"))
        ]
        if f.get("runs"):
            indexes = [i for i in indexes if i in f["runs"]]
        elif f.get("quote"):
            matched = [
                i
                for i in indexes
                if f["quote"]
                in "".join(n.text or "" for n in runs[i - 1].iter(W + "t"))
            ]
            if len(matched) == 1:
                indexes = matched
        if not indexes:
            skipped.append(f["id"])
            continue
        groups[pos].append((indexes, f))
    if not groups:
        raise ValueError("No safely anchorable findings / 没有可安全定位的批注")
    original = [(c.comment_id, c.text) for c in doc.comments]
    added = []
    for pos, items in groups.items():
        p = pars[pos - 1]
        para = Paragraph(p, doc)
        runs = list(walk(p, "r"))
        ids_in_p = sorted({n for idx, _ in items for n in idx})
        selected = [Run(runs[n - 1], para) for n in ids_in_p]
        comment = doc.add_comment(
            selected,
            text="\n\n".join(describe(f, en) for _, f in items),
            author="Thesis Review",
            initials="TR",
        )
        added.append(comment.comment_id)
    buf = BytesIO()
    doc.save(buf)
    out = BytesIO()
    with (
        ZipFile(src) as old,
        ZipFile(buf) as tmp,
        ZipFile(out, "w", ZIP_DEFLATED) as result,
    ):
        if any(n.lower().startswith("_xmlsignatures/") for n in old.namelist()):
            raise ValueError("Signed DOCX")
        changed = {MAIN, "word/comments.xml"}
        if "word/comments.xml" not in old.namelist():
            changed.update({"word/_rels/document.xml.rels", "[Content_Types].xml"})
        for n in old.namelist():
            result.writestr(n, tmp.read(n) if n in changed else old.read(n))
        for n in changed - set(old.namelist()):
            result.writestr(n, tmp.read(n))

        def texts(z):
            return [n.text for n in xml.fromstring(z.read(MAIN)).iter(W + "t")]

        if texts(old) != texts(tmp):
            raise ValueError("Body changed")
    with ZipFile(out) as z:
        root = xml.fromstring(z.read(MAIN))
        for tag in ("commentRangeStart", "commentRangeEnd", "commentReference"):
            keys = [int(n.get(W + "id")) for n in root.iter(W + tag)]
            if any(keys.count(i) != 1 for i in added):
                raise ValueError("Invalid comment anchors")
    check = Document(out)
    if [(c.comment_id, c.text) for c in check.comments][
        : len(original)
    ] != original or len(check.comments) != len(original) + len(added):
        raise ValueError("Comments changed")
    with Path(dest).open("xb") as file:
        file.write(out.getvalue())
    return {"comments": len(added), "skipped": skipped}
