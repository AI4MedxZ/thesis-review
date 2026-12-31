"""Folder-based intake. Never guess which of multiple papers to check."""

import argparse
import intake
from environment import doctor
from private_output import protect
from zipfile import BadZipFile
from xml.etree.ElementTree import ParseError
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile


def files(root, folder, exts):
    return sorted(
        p
        for p in (root / folder).glob("*")
        if p.is_file()
        and p.suffix.lower() in exts
        and not p.name.startswith((".", "~$"))
    )


def main():
    parser = argparse.ArgumentParser(
        description="Review a folder of Chinese or English theses with versioned local outputs"
    )
    parser.add_argument("inputs", nargs="*", type=Path, help="Local attachments")
    parser.add_argument("--spec", action="append", type=Path, default=[])
    parser.add_argument("--template", type=Path)
    parser.add_argument("--sample", action="append", type=Path, default=[])
    parser.add_argument("--doctor", action="store_true")
    parser.add_argument("--estimate", action="store_true")
    parser.add_argument("--init", choices=("en","zh"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--supplement",type=Path)
    parser.add_argument("--deep-config",type=Path)
    parser.add_argument("--library", type=Path)
    parser.add_argument("--stage")
    parser.add_argument("--discipline")
    parser.add_argument("--paper", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--context", type=Path)
    parser.add_argument("--review", type=Path)
    history = parser.add_mutually_exclusive_group()
    history.add_argument("--previous", type=Path)
    history.add_argument("--fresh", action="store_true")
    parser.add_argument("--accept", type=Path)
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--samples", type=Path, action="append", default=[])
    parser.add_argument("--lang", choices=("en", "zh", "auto"), default="en")
    parser.add_argument(
        "--mode",
        choices=(
            "learn",
            "quick", "standard", "deep", "parallel", "committee",
            "format",
            "full",
            "writing",
            "blind",
            "mentor",
            "defense",
            "recheck",
            "final",
        ),
        default="deep", metavar="{deep,parallel,committee}", help="Review strategy (default deep). Task shortcuts include format, writing, blind, defense, final and recheck.",
    )
    args = parser.parse_args()
    def tr(en, zh):
        return zh if args.lang == "zh" else en
    base = args.root.resolve()
    library = base / "review-library"
    target = base / "review-results"
    alternate = base / "检查结果"  # Read older reports without moving them.
    if sys.version_info < (3, 9):
        parser.error(tr("Python 3.9+ required", "需要 Python 3.9 或更高版本"))
    if args.doctor:
        doctor(lang=args.lang)
        return
    if args.estimate and (args.mode not in ("deep","standard","parallel","committee") or args.init):
        parser.error(tr("--estimate requires deep, parallel or committee", "仅支持三种评审模式的预算预估"))
    if args.init:
        for names in intake.FOLDERS.values():
            folder = base / names[int(args.init=="en")]
            if not folder.exists():
                protect(folder)
        print(base)
        return
    def progress(en, zh):
        print(zh if args.lang == "zh" else en, flush=True)
    progress("[1/4] Identifying files", "[1/4] 识别材料")
    identity = {}
    try:
        groups, direct = intake.route(args, base, files)
        paper = next(iter(groups["paper"]), None)
        pdf = args.pdf
        if not direct and not pdf and paper and paper.suffix.lower()==".docx" and paper.with_suffix(".pdf").exists():
            pdf = paper.with_suffix(".pdf")
        if paper and args.mode != "learn":
            text = intake.text_of(paper)
            if args.mode in ("deep","standard","parallel","committee"):
                budget = intake.estimate(text,args.mode)
                progress(f"Rough token budget incl. cache ~{budget:,} (pre-release estimate, not a limit)",
                         f"含缓存总量粗估约 {budget:,} token（发布前样本外推，非上限）")
            if args.estimate:
                return
            lookup = not args.fresh and not args.previous
            prior = target if not lookup or (target/"latest.json").is_file() else alternate
            identity, match = intake.revision(prior, paper, text, lookup=lookup)
            if match:
                args.previous = match
                progress("Comparing likely revision with "+str(match), "疑似修订稿，对照 "+str(match))
    except (BadZipFile, ParseError):
        parser.error(tr("Cannot read document. Export a valid DOCX or PDF.", "文件损坏或格式不符，请重新导出。"))
    except (ValueError, ImportError, OSError) as exc:
        parser.error(str(exc))
    if args.estimate:
        parser.error(tr("--estimate requires a draft","估算需要提供论文"))
    progress("[2/4] Preparing rules", "[2/4] 整理校规")
    if not groups["spec"] and not args.profile:
        progress("No guidelines. Compliance unverified.", "未提供校规，合规性待核实。")
    cli = [sys.executable, str(Path(__file__).with_name("thesis.py"))]
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    if args.mode == "recheck" and not args.previous:
        parser.error(tr("Choose --previous explicitly", "请用 --previous 指定历史报告"))
    profile = args.profile
    if not profile:
        protect(library)
        templates = groups["template"]
        profile = library / "guidelines" / (stamp + "-candidate.json")
        learn = ["learn","--lang",args.lang, "--cache", str(library), "-o", str(profile)]
        if templates:
            learn += ["--template", str(templates[0])]
        for f in groups["spec"]:
            learn += ["--spec", str(f)]
        for f in groups["sample"]:
            learn += ["--sample", str(f)]
        subprocess.run(cli + learn, check=True)
    if args.mode == "learn":
        subprocess.run(
            cli
            + ["lint", str(profile), "--lang",args.lang]
            + (["--context", str(args.context)] if args.context else []),
            check=True,
        )
        return
    progress("[3/4] Checking draft", "[3/4] 检查论文")
    protect(target)
    run = target / f"{stamp}-{paper.stem[:50]}"
    cmd = [
        "check",
        str(paper),
        "--profile",
        str(profile),
        "--lang",
        args.lang,
        "--mode",
        args.mode,
        "-o",
        str(run),
    ]
    for opt, value in (
        ("--supplement",args.supplement),
        ("--deep-config",args.deep_config),
        ("--context", args.context),
        ("--library", args.library),
        ("--stage",args.stage),
        ("--discipline", args.discipline),
        ("--previous", args.previous),
        ("--pdf", pdf),
        ("--review", args.review),
        ("--accept", args.accept),
    ):
        if value:
            cmd += [opt, str(value)]
    for file in args.samples:
        cmd += ["--samples", str(file)]
    subprocess.run(cli + cmd, check=True)
    from review_progress import describe
    result = json.loads((run / "report.json").read_text(encoding="utf-8"))
    print("[4/4]", describe(result, result.get("output_lang", args.lang)))
    print(run / "report.md")
    # This file is an index, never a source of approval or automatic rule selection.
    with NamedTemporaryFile(
        mode="w", dir=target, encoding="utf-8", delete=False
    ) as pointer:
        json.dump(
            {
                "report": str(run / "report.json"),
                "profile": str(profile.resolve()),
                "draft": paper.name,
                "identity": identity,
            },
            pointer,
            ensure_ascii=False,
            indent=2,
        )
    os.replace(pointer.name, target / "latest.json")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.returncode) from None
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from None
