"""Portable, read-only input routing. The caller supplies accessible local paths."""
import hashlib
import json
import re
import sys
from pathlib import Path

FOLDERS = {"spec": ("学校规范", "guidelines"), "paper": ("我的论文", "drafts"),
           "template": ("模板", "templates", "Word模板"), "sample": ("优秀论文样例", "reference-theses")}
FORMATS = {".docx", ".pdf"}


def text_of(path):
    if path.suffix.lower() in {".txt", ".md"}:
        return path.read_text(encoding="utf-8-sig")
    from word import load
    doc = load(path)
    return "\n".join(row["text"] for row in doc["rows"]) + "\n" + "\n".join(
        " ".join(map(str, row)) for table in doc.get("table_data", []) for row in table["cells"])


def classify(path, text):
    name = path.stem.lower()
    start = text[:600].lower()
    roles = set()
    for role, pattern in {
        "template": r"template|模板|样板|insert (?:your )?title|在此输入题目",
        "sample": r"exemplar|sample thesis|样文|样例|优秀论文|参考论文",
        "spec": r"guidelines?|requirements?|formatting rules|论文规范|格式要求|撰写规范|学校规范|模拟规范|撰写要求|校规|论文要求",
    }.items():
        if re.search(pattern, name) or re.search(pattern, start.split("\n", 1)[0][:140]):
            roles.add(role)
    if path.suffix.lower() in FORMATS and re.search(r"draft|my.thesis|我的论文|初稿|修订稿", name):
        roles.add("paper")
    if "paper" in roles and len(roles)>1:
        raise ValueError(f"Conflicting clues / 材料角色冲突 {path.name} (--paper, --spec, --template, --sample)")
    if len(roles) == 1:
        return roles.pop()
    if not roles:
        if path.suffix.lower() in {".txt", ".md"} or re.search(r"页边距|行间距|font size|line spacing|margins?", start):
            return "spec"
        if re.search(r"abstract|摘要|introduction|引言|绪论|references|参考文献", text, re.I):
            return "paper"
    raise ValueError(f"Unclear role / 请指定文件角色 {path.name} (--paper, --spec, --template, --sample)")


def route(args, base, files):
    direct = bool(args.inputs or args.paper or args.spec or args.template or args.sample)
    groups = {k: [] for k in FOLDERS}
    if not direct:
        for key, names in FOLDERS.items():
            for name in names:
                groups[key] += files(base, name, FORMATS | ({".txt", ".md"} if key=="spec" else set()))
    else:
        groups.update(spec=args.spec, sample=args.sample, paper=[args.paper] if args.paper else [],
                      template=[args.template] if args.template else [])
    paths = [*args.inputs, *(p for g in groups.values() for p in g)]
    if args.pdf:
        paths.append(args.pdf)
    if len({p.resolve() for p in paths}) != len(paths):
        raise ValueError("Duplicate input / 请勿重复指定文件")
    for p in paths:
        if not p.is_file() or p.suffix.lower() not in FORMATS | {".md", ".txt"}:
            raise ValueError(f"Unsupported or missing file / 文件不存在或不支持 {p.name}")
    for p in args.inputs:
        groups[classify(p, text_of(p))].append(p)
    for k in ("paper", "sample", "template"):
        if any(p.suffix.lower() not in FORMATS for p in groups[k]):
            raise ValueError(f"{k} requires DOCX or PDF")
    if args.pdf and args.pdf.suffix.lower() != ".pdf":
        raise ValueError("--pdf requires a PDF")
    if len(groups["template"]) > 1:
        raise ValueError("Multiple templates / 请用 --template 指定一份模板")
    papers = groups["paper"]
    if len(papers)==2 and {p.suffix.lower() for p in papers}==FORMATS and papers[0].stem==papers[1].stem and not args.pdf:
        args.pdf = next(p for p in papers if p.suffix.lower()==".pdf")
        papers.remove(args.pdf)
    if args.mode!="learn" and len(papers)!=1:
        raise ValueError("Select one draft with --paper / 请指定一份论文，样文用 --sample")
    if args.pdf and (len(papers)!=1 or papers[0].suffix.lower()!=".docx"):
        raise ValueError("--pdf requires one DOCX draft / 请同时指定 Word 主稿")
    if args.profile and direct and any(groups[k] for k in ("spec","template","sample")):
        raise ValueError("Choose --profile or fresh sources / 已有规则与新材料请分开使用")
    for key, group in groups.items():
        for p in group:
            print(key, p.name, flush=True)
    return groups, direct


def estimate(text, mode):
    # Rough scaling against the three pre-release development manuscripts.
    units = len(re.findall(r"[\u3400-\u9fff]", text))
    units += (len(text)-units)/4
    return round(max(1, units) * {"parallel": 2521136, "committee":4877273}.get(mode,478384)/37000)


def revision(target, paper, text, *, lookup=True):
    """Only match substantial text overlap and a stable version-independent name."""
    def stem(name):
        return re.sub(r"[-_. ]*(?:v\d+|rev\d+|revised|修订稿|修改稿|第\d+版)$", "", Path(name).stem.lower())
    blocks = sorted({hashlib.sha256(t.strip().encode()).hexdigest()
                     for t in text.splitlines() if len(t.strip())>=18})
    record = dict(name=paper.name, blocks=blocks, digest=hashlib.sha256(text.encode()).hexdigest())
    if not lookup:
        return record, None
    index = target / "latest.json"
    if not index.is_file():
        return record, None
    try:
        last = json.loads(index.read_text(encoding="utf-8"))
        if not isinstance(last, dict) or not isinstance(last.get("report"), str):
            raise ValueError("Invalid pointer")
        if "identity" not in last:  # Older reports lack a matching signature.
            return record, None
        old = last["identity"]
        if (not isinstance(old, dict) or not isinstance(old.get("name"), str)
                or not isinstance(old.get("blocks"), list)
                or not all(isinstance(x, str) for x in old["blocks"])
                or not isinstance(old.get("digest"), str)):
            raise ValueError("Invalid identity")
        report = Path(last["report"]).resolve()
        prior = set(old["blocks"])
        common = len(prior.intersection(blocks))
        if (target.resolve() in report.parents and report.name=="report.json" and report.is_file()
                and stem(paper.name) and stem(paper.name)==stem(old["name"])
                and old["digest"] != record["digest"] and common >= 3
                and common >= .6*max(len(prior),len(blocks))):
            previous = json.loads(report.read_text(encoding="utf-8"))
            if (not isinstance(previous, dict) or not isinstance(previous.get("document"),dict)
                    or previous["document"].get("name") != old["name"]
                    or not isinstance(previous.get("sections"),dict)
                    or not isinstance(previous.get("profile_digest"),str)
                    or not isinstance(previous.get("findings"),list)):
                raise ValueError("Invalid previous report")
            return record, report
    except (ValueError, TypeError, OSError, RuntimeError, RecursionError):
        print("Unreadable revision history. Automatic comparison skipped. "
              "历史索引或旧报告无法读取，已跳过自动匹配。", file=sys.stderr)
    return record, None
