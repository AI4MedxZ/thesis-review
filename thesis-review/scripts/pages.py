"""Inspect PDF geometry and make page images for a human or multimodal review."""

import re
from pathlib import Path

from word import sha


def compact(text):
    return re.sub(r"\W", "", text.casefold())


def inspect_pdf(path, doc, dest, keep_images=True):
    from pdf_errors import reading_pdf
    with reading_pdf(path, "pdfplumber", "pypdfium2", "Pillow"):
        return _inspect_pdf(path, doc, dest, keep_images)


def _inspect_pdf(path, doc, dest, keep_images):
    import pdfplumber
    import pypdfium2 as pdfium

    directory = Path(dest) / "pages"
    if keep_images:
        directory.mkdir(parents=True, exist_ok=False)
    images = pdfium.PdfDocument(str(path))
    pages = []
    text = []
    image_counts = []
    flags = []
    try:
        with pdfplumber.open(path) as pdf:
            for i, page in enumerate(pdf.pages):
                if keep_images:
                    bitmap = images[i]
                    png = directory / f"{i + 1:04d}.png"
                    bitmap.render(
                        scale=min(1.7, 2200 / max(bitmap.get_size()))
                    ).to_pil().save(png)
                    bitmap.close()
                image_counts.append(
                    sum(im["width"] > 44 and im["height"] > 32 for im in page.images)
                )
                words = page.extract_words()
                text.append(compact(page.extract_text() or ""))
                h = page.height
                main = [
                    w
                    for w in words + page.images
                    if w["bottom"] > h * 0.09 and w["top"] < h * 0.91
                ]
                pages.append(
                    {
                        "page": i + 1,
                        **({"image": "pages/" + png.name} if keep_images else {}),
                        "words": len(words),
                        "images": len(page.images),
                    }
                )

                def flag(code, number=i + 1):
                    flags.append({"page": number, "code": code})

                if not main:
                    flag("blank_or_graphics_only")
                elif (
                    max(w["bottom"] for w in main) < h * 0.42 and i < len(pdf.pages) - 1
                ):
                    flag("large_bottom_gap")
                if any(
                    w["x0"] < -1
                    or w["x1"] > page.width + 1
                    or w["top"] < -1
                    or w["bottom"] > h + 1
                    for w in words + page.images
                ):
                    flag("overflow")
                if (
                    any(
                        re.match(
                            r"^(?:figure|fig\.?|图)\s*\d", line["text"], re.IGNORECASE
                        )
                        and line["top"] < h * 0.18
                        for line in page.extract_text_lines(return_chars=False)
                    )
                    and not page.images
                ):
                    flag("possible_split_figure")
                page.close()
    finally:
        images.close()
    anchors = {}
    tested = 0
    paragraphs = doc["rows"]
    for row in paragraphs:
        key = compact(row["text"])
        if len(key) < 5:
            continue
        tested += 1
        hits = [i + 1 for i, t in enumerate(text) if key[:32] in t]
        if len(hits) == 1:
            anchors[str(row["id"])] = hits[0]
    for i, b in enumerate(paragraphs[1:]):
        a = paragraphs[i]
        x, y = anchors.get(str(a["id"])), anchors.get(str(b["id"]))
        if x and y and x + 1 == y and a["role"] in ("h1", "h2", "h3"):
            flags.append(
                {"page": x, "code": "possible_orphan_heading", "paragraph": a["id"]}
            )
    match = len(anchors) / max(tested, 1)
    if match < 0.4:
        flags.append({"page": None, "code": "weak_document_match"})
    pagination = {}
    if match >= 0.4:
        from pagination import compare, read_pages

        pagination = compare(doc, read_pages(path), image_counts)
        list_pages = {x.get("list_page") for x in pagination["index"]}
        flags = [
            f
            for f in flags
            if not (f["code"] == "possible_split_figure" and f["page"] in list_pages)
        ]
    return {
        "pagination": pagination,
        "sha256": sha(path),
        "pages": pages,
        "flags": flags,
        "anchors": anchors if match >= 0.4 else {},
        "matched": round(match, 3),
    }
