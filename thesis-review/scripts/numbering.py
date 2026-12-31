"""Resolve heading list labels separately from the original paragraph text."""

import re
from collections import defaultdict
from word import W, attr


def digits(value, fmt):
    if fmt in ("upperRoman", "lowerRoman"):
        s = ""
        for n, letter in (
            (1000, "M"),
            (900, "CM"),
            (500, "D"),
            (400, "CD"),
            (100, "C"),
            (90, "XC"),
            (50, "L"),
            (40, "XL"),
            (10, "X"),
            (9, "IX"),
            (5, "V"),
            (4, "IV"),
            (1, "I"),
        ):
            k, value = divmod(value, n)
            s += letter * k
        return s.lower() if fmt == "lowerRoman" else s
    if (
        fmt in ("chineseCounting", "chineseCountingThousand", "ideographTraditional")
        and 0 < value < 100
    ):
        c = "零一二三四五六七八九"
        return (
            (c[value // 10] if value >= 20 else "")
            + ("十" if value >= 10 else "")
            + (c[value % 10] if value % 10 else "")
        )
    if fmt in ("upperLetter", "lowerLetter") and 1 <= value <= 26:
        return chr((64 if fmt == "upperLetter" else 96) + value)
    return str(value) if fmt in ("decimal", None) else ""


class Numbering:
    def __init__(self, xml, styles):
        self.styles = styles
        self.lists = {}
        self.counts = defaultdict(dict)
        self.links = defaultdict(list)
        if xml is None:
            return
        templates = {
            attr(v, "abstractNumId"): v for v in xml.findall(W + "abstractNum")
        }
        for node in xml.findall(W + "num"):
            nid = attr(node, "numId")
            template = templates.get(attr(node.find(W + "abstractNumId")))
            if template is None:
                continue
            levels = {attr(l, "ilvl"): l for l in template.findall(W + "lvl")}
            starts = {}
            for ov in node.findall(W + "lvlOverride"):
                idx = attr(ov, "ilvl")
                if ov.find(W + "lvl") is not None:
                    levels[idx] = ov.find(W + "lvl")
                starts[idx] = attr(ov.find(W + "startOverride"))
            self.lists[nid] = {}
            for idx, l in levels.items():
                if not idx or not re.fullmatch("[0-8]", idx):
                    continue
                level = int(idx)
                start = starts.get(idx) or attr(l.find(W + "start")) or "1"
                if not re.fullmatch(r"\d{1,5}", start):
                    continue
                self.lists[nid][level] = (
                    int(start),
                    attr(l.find(W + "numFmt")),
                    attr(l.find(W + "lvlText")) or "",
                    attr(l.find(W + "lvlRestart")),
                )
                sid = attr(l.find(W + "pStyle"))
                if sid:
                    self.links[sid].append((nid, level))

    def resolve(self, sid, pp, role):
        chain = []
        while sid in self.styles and sid not in chain:
            chain.append(sid)
            sid = attr(self.styles[sid].find(W + "basedOn"))
        nid = idx = None
        for pr in [pp] + [self.styles[k].find(W + "pPr") for k in chain]:
            if pr is None:
                continue
            if nid is None:
                nid = attr(pr.find(W + "numPr/" + W + "numId"))
            if idx is None:
                idx = attr(pr.find(W + "numPr/" + W + "ilvl"))
        if nid == "0":
            return None
        for k in chain:
            options = [
                (a, b)
                for a, b in self.links[k]
                if (nid is None or nid == a) and (idx is None or idx == str(b))
            ]
            if len(options) == 1:
                nid, depth = options[0]
                idx = str(depth)
                break
        if nid not in self.lists or not re.fullmatch("[0-8]", idx or "0"):
            return None
        depth = int(idx or 0)
        levels = self.lists[nid]
        if depth not in levels:
            return None
        counters = self.counts[nid]
        for j in list(counters):
            if (
                j > depth
                and levels[j][3] not in ("0",)
                and depth < int(levels[j][3] or j)
            ):
                del counters[j]
        start, fmt, pat, _ = levels[depth]
        counters[depth] = counters.get(depth, start - 1) + 1
        if (
            role not in ("title", "h1", "h2", "h3")
            or depth > 2
            or not re.search("%[1-9]", pat)
        ):
            return None
        for i in set(int(n) - 1 for n in re.findall("%([1-9])", pat)):
            if i not in levels:
                return None
            value = digits(counters.get(i, levels[i][0]), levels[i][1])
            if not value:
                return None
            pat = pat.replace("%" + str(i + 1), value)
        return {
            "list": nid,
            "level": depth + 1,
            "label": pat.strip(),
            "source": "numbering.xml",
        }


def tables(body, paragraphs, rows):
    """Bind nearby table captions by document order, preserving original paragraph IDs."""
    by = {r["id"]: r for r in rows}
    keys = {p: i for i, p in enumerate(paragraphs, 1)}
    records = []
    last = None
    for node in body.iter():
        if node in keys and keys[node] in by:
            last = by[keys[node]]
        if node.tag != W + "tbl":
            continue
        if last and last["role"] == "table":
            data = []
            for tr in node.findall(W + "tr"):
                cells = []
                for cell in tr.findall(W + "tc"):
                    # Word may encode ± as a font symbol. Never join two digits across it.
                    text = "".join(
                        (n.text or "")
                        if n.tag == W + "t"
                        else " ± "
                        if n.tag == W + "sym"
                        and (attr(n, "char") or "").upper() in ("F0B1", "00B1")
                        else " "
                        if n.tag in (W + "sym", W + "tab", W + "br", W + "p")
                        else ""
                        for n in cell.iter()
                    )
                    cells.append(" ".join(text.split()))
                data.append(cells)
            records.append({"caption": last["id"], "cells": data})
        last = None
    return records
