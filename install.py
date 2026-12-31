"""Install the same standalone skill in one or more local project directories."""

import argparse
import json
import subprocess
import sys
from runpy import run_path
import os
import tempfile
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def files(skill_only=False):
    selected = []
    for line in (ROOT / "tools/RELEASE.txt").read_text(encoding="utf-8").splitlines():
        rel = Path(line)
        if not rel.parts or rel.is_absolute() or ".." in rel.parts or rel in selected:
            raise ValueError("Invalid release path")
        if skill_only and rel.parts[0] != "thesis-review":
            continue
        path = ROOT / rel
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"Missing file or symbolic link: {rel}")
        selected.append(rel)
    if Path("thesis-review/SKILL.md") not in selected:
        raise ValueError("Missing skill entry")
    return selected


TARGETS = {
    "portable": ".thesisreview",
    "codex": ".agents",
    "claude": ".claude",
    "gemini": ".gemini",
    "cursor": ".cursor",
    "agents": ".agents",
}


def install(root, hosts, link):
    src = Path(__file__).resolve().parent / "thesis-review"
    approved = files(skill_only=True)
    targets = [
        Path(root).expanduser().resolve() / p / "skills" / src.name
        for p in dict.fromkeys(TARGETS[k] for k in hosts)
    ]
    for target in targets:
        if Path(root).expanduser().resolve() not in target.parent.resolve().parents:
            raise ValueError("Skill directory points outside this project")
        if target.resolve() == src:
            raise FileExistsError(str(target))
        if target.exists() or target.is_symlink():
            raise FileExistsError(f"Existing installation preserved at {target}")
        if src in target.resolve().parents:
            raise ValueError("Choose a directory outside the skill")
    created = []
    summaries = []
    try:
        for target in targets:
            if target.resolve() != src:
                target.parent.mkdir(parents=True, exist_ok=True)
                if link:
                    target.symlink_to(src, target_is_directory=True)
                else:
                    target.mkdir()
                created.append(target)
                if not link:
                    for rel in approved:
                        dest = target / rel.relative_to(src.name)
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(ROOT / rel, dest)
            summaries.append((target, *verify(target)))
    except (Exception, KeyboardInterrupt):
        for target in reversed(created):
            if target.is_symlink():
                target.unlink()
            else:
                shutil.rmtree(target)
        raise
    for target, python, features in summaries:
        version = run_path(str(src/"scripts/release_info.py"))["VERSION"]
        print("Thesis Review", version, "·", tr("Installed", "安装成功"), "·", tr(setup, {"basic":"基础版","full":"完整版","offline":"离线版"}[setup]))
        print(tr("Client", "客户端"), ", ".join(h for h in hosts if TARGETS[h] == target.parents[1].name))
        print(target)
        print("Python", python)
        if setup == "full":
            print(tr("Sample report verified", "示例报告已验证"))
        print(tr("Word synthetic scan passed", "Word 虚构样例检查通过"))
        for key, label in [("pdf", "PDF"), ("comments/repair", tr("Word comments and repairs", "Word 批注与修复"))]:
            print(label, tr("Ready", "可用") if features[key] else tr("Missing dependencies", "依赖不完整"))
        if not all(features.values()):
            print(tr("To enable optional features, rerun with a named client and --action update --setup full",
                     "启用可选功能时，请指定客户端并使用 --action update --setup full"))
        print(tr("Next · Attach your draft and guidelines. Ask: Use the thesis-review skill in Deep mode.",
                 "下一步 · 附上论文和学校要求，发送“请调用 thesis-review Skill，以 Deep 模式审阅论文。”"))


setup = "basic"
language = "en"


def tr(en, zh):
    return zh if language == "zh" else en


def verify(target):
    python = Path(sys.executable)
    if setup == "full":
        env = target / ".venv"
        print(tr("Setting up a private Python environment…", "正在配置独立 Python 环境…"), flush=True)
        subprocess.run([python, "-m", "venv", env], check=True)
        python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        subprocess.run([python, "-I", "-m", "pip", "--disable-pip-version-check", "install",
                        "--quiet", "--no-input", "-r", target/"requirements.txt"], check=True)
    data = subprocess.check_output([python, "-B", "-E", "-X", "utf8", target/"scripts/readiness.py"])
    features = json.loads(data)
    if setup == "full":
        if not all(features.values()):
            raise ValueError(tr("Run --doctor to check optional dependencies", "请用 --doctor 核对依赖"))
        with tempfile.TemporaryDirectory() as work:
            demo = Path(work)/"sample"
            subprocess.run([python, "-B", "-E", "-X", "utf8", ROOT/"examples/demo.py", demo], check=True)
            subprocess.run([python, "-B", "-E", "-X", "utf8", target/"scripts/project.py", "--root", work,
                            "--paper", demo/"draft.docx", "--profile", demo/"rules.json",
                            "--review", demo/"review.json"], check=True, stdout=subprocess.DEVNULL)
            latest = json.loads((Path(work)/"review-results/latest.json").read_text(encoding="utf-8"))
            if "ctDNA" not in Path(latest["report"]).with_suffix(".md").read_text(encoding="utf-8"):
                raise ValueError(tr("Sample report failed validation", "示例报告未通过验证"))
    return python, features


def detect(root):
    hints = {"codex": ("CODEX_THREAD_ID", "CODEX_CI"),
             "claude": ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"),
             "cursor": ("CURSOR_TRACE_ID", "CURSOR_AGENT"),
             "gemini": ("GEMINI_CLI",)}
    found = [k for k, tags in hints.items() if any(os.getenv(t) for t in tags)]
    if not found:
        found = [k for k in hints if (root / TARGETS[k]).is_dir()]
    if len(found) == 1:
        return found[0]
    print(tr("Host unclear. Using portable SKILL.md", "未能唯一识别客户端，使用通用入口"))
    return "portable"


def maintain(root, host, action):
    target = root / TARGETS[host] / "skills" / "thesis-review"
    if (root not in target.parent.resolve().parents or target.resolve() == ROOT/"thesis-review"
            and not target.is_symlink() or not (target/"SKILL.md").is_file()
            or "name: thesis-review" not in (target/"SKILL.md").read_text(encoding="utf-8")[:200]):
        raise ValueError(tr("Choose an existing Thesis Review installation inside this project", "请指定当前项目中已安装 Thesis Review 的客户端"))
    backups = root/".thesisreview-backups"
    if backups.is_symlink():
        raise ValueError("Unsafe backup directory")
    protect = run_path(str(ROOT / "thesis-review/scripts/private_output.py"))["protect"]
    protect(backups)
    backup = Path(tempfile.mkdtemp(prefix=host+"-", dir=backups))/target.name
    target.rename(backup)
    print(tr("Backup", "备份"), backup)
    if action == "update":
        try:
            install(root, [host], False)
        except (Exception, KeyboardInterrupt):
            if not target.exists() and not target.is_symlink():
                backup.rename(target)
            raise


if __name__ == "__main__":
    cli = argparse.ArgumentParser(
        description="Project skill installer. Existing entries are never overwritten."
    )
    cli.add_argument("hosts", nargs="*", metavar="HOST", help="auto, codex, claude, gemini, cursor, agents, portable")
    cli.add_argument("--root", default=".")
    cli.add_argument(
        "--link",
        action="store_true",
        help="Reference the original directory instead of copying",
    )
    cli.add_argument("--action", choices=("install","update","uninstall"), default="install")
    cli.add_argument("--setup", choices=("basic","offline","full"), default=None,
                     help="basic and offline use current Python without downloads. full installs dependencies in a dedicated venv")
    cli.add_argument("--lang", choices=("en","zh"), default="en")
    args = cli.parse_args()
    language = args.lang
    setup = args.setup or "basic"
    if sys.version_info < (3, 9):
        cli.error(tr("Use Python 3.9+", "请使用 Python 3.9 及以上版本"))
    root = Path(args.root).expanduser().resolve()
    hosts = args.hosts or ["auto"]
    if hosts == ["auto"]:
        hosts = [detect(root)]
    if any(h not in TARGETS for h in hosts):
        cli.error(tr("Choose a supported client", "请选择支持的客户端") + " (auto, codex, claude, gemini, cursor, agents, portable)")
    if args.action == "update" and not args.setup and len(hosts) == 1:
        if (root/TARGETS[hosts[0]]/"skills/thesis-review/.venv").is_dir():
            setup = "full"
    if args.action != "uninstall" and setup == "full" and (args.link or sys.version_info < (3,10)):
        cli.error(tr("Full setup requires Python 3.10+ and a copy without --link",
                     "完整版需要 Python 3.10 以上，不能与 --link 同用"))
    try:
        if args.action != "install":
            if len(hosts) != 1 or args.link or not args.hosts or "auto" in args.hosts:
                cli.error(tr("Specify one explicit host for update or uninstall", "更新或卸载时请指定一个客户端"))
            maintain(root, hosts[0], args.action)
            if args.action == "uninstall":
                print(tr("Uninstalled. Papers retained.", "卸载完成，论文已保留。"))
        else:
            install(root, hosts, args.link)
            if "portable" in hosts:
                print(tr("Open", "打开"), root/TARGETS["portable"]/"skills/thesis-review/SKILL.md")
    except FileExistsError as exc:
        cli.error(tr(f"{exc}. Use --action update with a named host", "现有安装已保留。请指定客户端并使用 --action update"))
    except subprocess.CalledProcessError:
        cli.error(tr("Setup failed. Check Python, venv and package access. Retry with --setup offline for basic Word scans.",
                     "安装验证失败。请检查 Python、venv 和依赖下载权限。可用 --setup offline 离线安装基础 Word 功能。"))
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
