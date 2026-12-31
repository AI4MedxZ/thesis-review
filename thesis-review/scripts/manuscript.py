"""Non-normative submission checks. No outbound requests."""
import re
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from word import W


def counts(rows):
    parts=[]
    for row in rows:
        if row["role"]!="abstract":
            continue
        chunk=re.split(r"关\s*键\s*词|主\s*题\s*词",row["text"])[0]
        parts.append(chunk)
        if chunk!=row["text"]:
            break
    text=" ".join(parts)
    return dict(han=len(re.findall(r"[㐀-鿿]",text)), latin=len(re.findall(r"[A-Za-z]+",text)),
                numbers=len(re.findall(r"\d+(?:\.\d+)?",text)), compact=len(re.sub(r"\s","",text)))


def scan(doc,path,stage):
    rows=doc["rows"]
    parts=[("P"+str(x["id"]),x["text"]) for x in rows if x["role"] not in ("toc","ref")]
    if doc.get("format")!="pdf":
        with ZipFile(path) as z:
            xml=ET.fromstring(z.read("word/document.xml"))
            for i,t in enumerate(xml.iter(W+"tbl"),1):
                for j,r in enumerate(t.findall(W+"tr"),1):
                    parts.append((f"T{i} R{j}"," ".join(n.text or "" for n in r.iter(W+"t"))))
    hints=[]
    for loc,text in parts:
        s=re.sub(r"\s+","",text)
        if re.search(r"此页作为|请在此处|请删除本|此处填写|点击此处|insert(?:title|name)here|《[_＿]*》",s,re.I):
            hints.append([loc,"模板说明或空字段","Template or empty field"])
        if stage=="blind" and re.search(r"^(?:致谢|acknowledg[e]?ments)|(?:作者姓名|指导教师(?!签名|签字)|导师姓名|学生姓名)[:：]?[㐀-鿿a-zA-Z]{2,}|^(?:supervisor|candidate)[:：][a-z㐀-鿿]",s,re.I):
            hints.append([loc,"署名或致谢线索","Attribution clue"])
        if stage=="archive" and re.search("签字|签名|signature",s,re.I):
            hints.append([loc,"归档签署位置需目视核对","Verify signatures visually"])
    return dict(stage=stage,abstract=counts(rows),hints=hints)


def render(report,en):
    data=report.get("submission")
    if not data:
        return []
    out=["",("## Submission checks" if en else "## 提交阶段核对")+" · "+data["stage"],""]
    if not report["ledger"]["confirmed"] or not report["findings"]:
        out+=["**Compliance not established.**" if en else "**尚不能判断合规。零提示或缺少已核实校规时须人工复核。**"]
    c=data["abstract"]
    out+=[("Abstract estimate · Han / Latin runs / numbers / non-space characters" if en else
           "中文摘要估算 · 汉字 / 连续英文字母组 / 数值 / 非空白字符")+
           f" · {c['han']} / {c['latin']} / {c['numbers']} / {c['compact']}",
          "Check boundaries and institutional counting policy." if en else "按识别到的摘要正文估算，请按校规复核边界与口径。"]
    for loc,zh,eng in data["hints"]:
        out.append("- "+loc+" · "+(eng if en else zh))
    return out
