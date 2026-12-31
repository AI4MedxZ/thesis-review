"""Command-line entrypoint. All paths are relative to the caller."""

import argparse
import json
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from audit import audit
from institution import ai_draft, choose
from presentation import KIND, make
from profiles import active, build, read
from word import load, resolved
from workflow import prepare


def write(path, data):
    p = Path(path)
    if not p.parent.exists():
        from private_output import protect
        protect(p.parent)
    with p.open("x", encoding="utf-8") as file:
        file.write(
            data
            if isinstance(data, str)
            else json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Word / PDF 学位论文检查 · 不覆盖原文件"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    learn = sub.add_parser("learn", help="提取候选校规、模板和样文统计")
    learn.add_argument(
        "--spec", action="append", default=[], help="可重复，支持 .md/.txt/.docx/.pdf"
    )
    learn.add_argument("--template", help="学校 Word 或 PDF 模板")
    learn.add_argument("--cache", help="Local cache / 论文知识库")
    learn.add_argument(
        "--sample", action="append", default=[], help="可重复，优秀论文 .docx / .pdf"
    )
    library = sub.add_parser(
        "library", help="Local personal and exemplar style statistics"
    )
    library.add_argument("--own", action="append", default=[])
    library.add_argument("--sample", action="append", default=[])
    library.add_argument("--discipline", default="")
    library.add_argument("--extend")
    lint = sub.add_parser("lint", help="检查规则包")
    lint.add_argument("profile")
    for command in (learn, lint):
        command.add_argument("--lang", choices=("auto","en","zh"), default="en")
    inspect = sub.add_parser("inspect", help="提取带段落编号的文字，供逐章审阅")
    inspect.add_argument(
        "--runs", action="store_true", help="附加每个文字片段的直接及继承格式"
    )
    check = sub.add_parser("check", help="输出 report.md 和 report.json")
    check.add_argument("--supplement", help="Completed second-pass Deep worklist")
    check.add_argument("--deep-config", help="Optional local reading questions JSON")
    check.add_argument("--stage",choices=("draft","blind","defense","archive"))
    check.add_argument("--library")
    check.add_argument("--discipline", default="", help="Optional free-form label for matching exemplars")
    check.add_argument("--profile", help="已复核或候选规则包")
    check.add_argument("--review", help="带原文摘录的人工或模型审阅 JSON")
    check.add_argument(
        "--mode",
        choices=(
            "quick", "standard", "deep", "parallel", "committee",
            "format",
            "writing",
            "full",
            "mentor",
            "defense",
            "blind",
            "recheck",
            "final",
        ),
        default="deep", metavar="{deep,parallel,committee}", help="Review strategy (default deep). Task shortcuts include format, writing, blind, defense, final and recheck.",
    )
    check.add_argument("--lang", choices=("auto", "en", "zh"), default="en")
    check.add_argument(
        "--no-page-images",
        action="store_true",
        help="For a Word + PDF check, omit page image copies after separate visual review",
    )
    check.add_argument("--pdf", help="Same draft exported from Word / 同版 PDF")
    check.add_argument(
        "--samples",
        action="append",
        default=[],
        help="Reuse learned sample patterns from a learn JSON file",
    )
    check.add_argument("--previous", help="Previous report.json")
    check.add_argument("--accept", help="Prior finding ID to reason JSON / 保留理由")
    comment = sub.add_parser(
        "comment", help="Create native Word comments in a new copy"
    )
    comment.add_argument("--report", required=True)
    comment.add_argument("--ids")
    fix = sub.add_parser("fix", help="仅修复已选定的字体和字号差异，另存副本")
    for arg in ("profile", "report", "ids"):
        fix.add_argument("--" + arg, required=True)
    for cmd in (inspect, check, fix, comment):
        cmd.add_argument("paper", help="待审论文 DOCX 或只读 PDF")
    for cmd in (library, learn, inspect, check, fix, comment):
        cmd.add_argument(
            "-o",
            "--output",
            required=True,
            type=Path,
            help="新文件路径；check 指定报告目录",
        )
    for cmd in (inspect, check, lint, fix):
        cmd.add_argument("--context", help="Academic scope and ISO dates (JSON)")
    inspect.add_argument("--profile", help="Apply bound paragraph roles")
    args = parser.parse_args()
    import sys
    if sys.version_info < (3, 9):
        parser.error("Python 3.9+ required")
    try:
        if args.command == "lint":
            rules, notes = active(choose(args.profile, args.context))
            print(
                f"可比较 {len(rules)} 项，其中已核实 {sum(r['status'] == 'required' for r in rules)} 项。" if args.lang == "zh" else
                f"{len(rules)} comparable rules, {sum(r['status'] == 'required' for r in rules)} verified.",
                *notes,
                sep="\n",
            )
            return
        from private_output import protect
        from environment import doctor
        dest = args.output
        if args.command in ("fix", "comment"):
            doctor("comments/repair")
        if args.command == "learn" and args.cache and not Path(args.cache).exists():
            protect(args.cache)
        if args.command == "library":
            from style_library import extend, read_library

            write(
                dest,
                extend(
                    args.own,
                    args.sample,
                    args.discipline,
                    read_library(args.extend) if args.extend else None,
                ),
            )
        elif args.command == "learn":
            pack = build(args.spec, args.template, args.sample, args.cache)
            write(dest, pack)
            print(
                f"提取 {len(pack['rules'])} 条规则，{len(pack['pending'])} 行待解读。请复核后再启用强制检查。" if args.lang == "zh"
                else f"{len(pack['rules'])} candidate rules, {len(pack['pending'])} lines pending. Verify before enforcing."
            )
        elif args.command == "inspect":
            doc = resolved(load(args.paper), choose(args.profile, args.context))
            if not args.runs:
                for row in doc["rows"]:
                    row.pop("runs")
            write(dest, doc)
        elif args.command == "check":
            strategy = args.mode if args.mode in ("parallel","committee") else "deep"
            args.mode={"quick":"format","standard":"deep","parallel":"deep","committee":"deep"}.get(args.mode,args.mode)
            if args.mode!="deep" and (args.supplement or args.deep_config):
                raise ValueError("Use --mode deep for Deep options")
            doc = load(args.paper)
            pack = choose(args.profile, args.context)
            if args.library:
                from style_library import read_library

                pack = dict(
                    pack,
                    library=dict(
                        read_library(args.library), discipline=args.discipline
                    ),
                )
            if args.samples:
                known = {x["sha256"]: x for x in pack.get("samples", [])}
                for file in args.samples:
                    for sample in read(file)["samples"]:
                        known[sample["sha256"]] = sample
                pack = dict(pack, samples=list(known.values()))
            primary = read(args.review) if args.review else None
            previous = read(args.previous) if args.previous else None
            accepted = read(args.accept) if args.accept else {}
            if not isinstance(accepted,dict) or any(not isinstance(v,str) or not v.strip() for v in accepted.values()):
                raise ValueError("Each exception requires a reason")
            review = primary
            if args.mode=="deep":
                import deep
                supplement=read(args.supplement) if args.supplement else None
                if args.supplement and not isinstance(supplement,dict):
                    raise ValueError("Invalid Deep supplement")
                review=deep.combine(primary,supplement)
                deep_accept={k:accepted.pop(k) for k in list(accepted) if k.startswith("D")}
                custom=read(args.deep_config) if args.deep_config else {}
            report = audit(doc, pack, review)
            import manuscript
            stage=args.stage or {"blind":"blind","defense":"defense","final":"archive"}.get(args.mode,"draft")
            report["submission"]=manuscript.scan(resolved(doc,pack),args.paper,stage)
            if any(
                (dest / f).exists()
                for f in (
                    "deep.md", "deep-review.json", "deep-index.md",
                    "report.md",
                    "report.json",
                    "coverage.md",
                    "evidence.md",
                    "logic.md",
                    "outline.md",
                    "defense.md",
                    "ai-use-draft.md",
                    "pages",
                )
            ):
                raise FileExistsError("该目录已有报告，请使用新的输出目录")
            if args.mode == "recheck" and not args.previous:
                raise ValueError("Recheck requires --previous")
            if not dest.exists():
                protect(dest)
            visual = None
            if args.no_page_images and not args.pdf:
                raise ValueError("--no-page-images needs a Word paper with --pdf")
            if doc.get("format") == "pdf":
                if args.pdf:
                    raise ValueError("PDF input already has its own pages. Omit --pdf")
                from pdfinput import render

                visual = render(args.paper, resolved(doc, pack), dest)
            elif args.pdf:
                from pages import inspect_pdf

                visual = inspect_pdf(
                    args.pdf, resolved(doc, pack), dest, not args.no_page_images
                )
            prepare(
                doc,
                args.paper,
                report,
                pack,
                review,
                args.mode,
                args.lang,
                previous,
                accepted,
                visual,
            )
            if args.mode=="deep":
                from deep_render import render as deep_files
                queue=deep.build(doc,pack,report,primary,supplement,args.discipline,custom,previous,deep_accept)
                files=deep_files(report)
                for name,content in files.items():
                    write(dest/name,content)
                write(dest/"deep-review.json",queue)
            if args.mode == "deep":
                report["mode"] = strategy
                if strategy != "deep":
                    report["panel_status"] = "pending independent review"
                    write(dest/"panel-request.json",dict(mode=strategy, reviewers=5, cross_examination=strategy=="committee", status=report["panel_status"]))
            draft = ai_draft(pack, doc, review, report["output_lang"])
            if draft:
                write(dest / "ai-use-draft.md", draft)
                report["ai_draft"] = "ai-use-draft.md"
            text, coverage = make(report)
            from evidence import md

            if report.get("writing"):
                from writing import render as writing_files

                for name, content in writing_files(report).items():
                    write(dest / name, content)
            write(dest / "evidence.md", md(report))
            write(dest / "report.json", report)
            write(dest / "report.md", text)
            write(dest / "coverage.md", coverage)
            print(
                {
                    KIND[k] if report["output_lang"] == "en" else k: n
                    for k, n in report["counts"].items()
                }
            )
        elif args.command == "comment":
            from comments import annotate

            print(
                annotate(
                    args.paper,
                    read(args.report),
                    dest,
                    args.ids.split(",") if args.ids else None,
                )
            )
        else:
            from repair import repair

            report = read(args.report)
            groups = {g["id"]: g["fixable"] for g in report.get("groups", [])}
            chosen = []
            for item in args.ids.split(","):
                if item in groups and not groups[item]:
                    raise ValueError("Group has no eligible items")
                chosen.extend(groups.get(item, [item]))
            repair(
                args.paper,
                choose(args.profile, args.context),
                report,
                list(dict.fromkeys(chosen)),
                dest,
            )
        print(dest)
    except (
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        IndexError,
        OSError,
        ParseError,
        BadZipFile,
        ImportError,
    ) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
