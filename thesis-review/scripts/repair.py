"""Opt-in local formatting changes to a new file, with a matching audit."""

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from audit import audit
from word import MAIN, W, load, walk


def repair(src, pack, report, ids, dest):
    if Path(src).suffix.lower() != ".docx":
        raise ValueError("PDF is read-only / PDF 仅供只读检查")
    from lxml import etree as xml
    from docx.oxml.text.font import CT_RPr

    if Path(dest).suffix.lower() != ".docx":
        raise ValueError("输出必须为 .docx")
    current = load(src)
    if current["sha256"] != report["document"]["sha256"]:
        raise ValueError("论文已变更，请重新检查")
    if current["revisions"]:
        raise ValueError("有未决修订，暂不支持修复")
    fresh = audit(current, pack)
    if report["coverage"] != fresh["coverage"]:
        raise ValueError("规则已变更，请重新检查")
    expected = {f["id"]: f for f in fresh["findings"] if f.get("fixable")}
    old = {
        f["id"]: {
            k: v
            for k, v in f.items()
            if k not in ("signature", "anchor", "prior", "decision")
        }
        for f in report["findings"]
        if not f.get("decision")
    }
    if not ids or any(i not in expected or expected[i] != old.get(i) for i in ids):
        raise ValueError("只能选择原报告中带星号且仍然匹配的编号")
    buf = BytesIO()

    def parse(data):
        # Use typed run properties, leaving text nodes and package parts untouched.
        parser = xml.XMLParser(resolve_entities=False, no_network=True)
        lookup = xml.ElementNamespaceClassLookup()
        ns = lookup.get_namespace(W[1:-1])
        ns["rPr"] = CT_RPr
        parser.set_element_class_lookup(lookup)
        return xml.fromstring(data, parser)

    def content(root):
        return [(n.tag, n.text) for n in root.iter() if n.text is not None]

    with ZipFile(src) as z:
        if len(set(z.namelist())) != len(z.namelist()) or any(
            n.lower().startswith("_xmlsignatures/") for n in z.namelist()
        ):
            raise ValueError("重复包部件或数字签名文档，跳过修复")
        root = parse(z.read(MAIN))
        before = content(root)
        paras = list(walk(root.find(W + "body"), "p"))
        for i in ids:
            item = expected[i]
            p = paras[item["paragraph"] - 1]
            if any(
                next(p.iter(W + k), None) is not None
                for k in (
                    "fldChar",
                    "instrText",
                    "fldSimple",
                    "drawing",
                    "object",
                    "pict",
                )
            ):
                raise ValueError(f"{i} 涉及域或对象，请在 Word 中处理")
            runs = list(walk(p, "r"))
            for rid in item["runs"]:
                r = runs[rid - 1]
                rp = r.find(W + "rPr")
                if rp is None:
                    rp = r.makeelement(W + "rPr")
                    r.insert(0, rp)
                key = item["key"]
                if key == "size":
                    target = rp.get_or_add_sz()
                    target.set(W + "val", str(int(item["expected"] * 2)))
                else:
                    target = rp.get_or_add_rFonts()
                    font = "eastAsia" if key == "cn" else "ascii"
                    target.attrib.pop(W + font + "Theme", None)
                    target.set(W + font, item["expected"])
        data = xml.tostring(
            root, encoding="UTF-8", xml_declaration=True, standalone=True
        )
        if content(parse(data)) != before:
            raise ValueError("文档文字变化，已停止")
        with ZipFile(buf, "w") as out:
            for info in z.infolist():
                out.writestr(
                    info.filename, data if info.filename == MAIN else z.read(info)
                )
        with ZipFile(buf) as check:
            if any(z.read(n) != check.read(n) for n in z.namelist() if n != MAIN):
                raise ValueError("其他部件发生变化")
    with TemporaryDirectory() as tmp:
        tmpfile = Path(tmp) / "copy.docx"
        tmpfile.write_bytes(buf.getvalue())
        copied = load(tmpfile)
        if "overrides" in pack:
            pack = dict(
                pack, overrides=dict(pack["overrides"], sha256=copied["sha256"])
            )
        after = audit(copied, pack)
        for i in ids:
            target = expected[i]
            if any(
                f.get("key") == target["key"]
                and f["paragraph"] == target["paragraph"]
                and set(f["runs"]) & set(target["runs"])
                for f in after["findings"]
            ):
                raise ValueError(f"{i} 复查未通过")
    with Path(dest).open("xb") as file:
        file.write(buf.getvalue())
