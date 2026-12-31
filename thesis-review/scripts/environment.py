"""Inspect optional dependencies without importing optional packages on DOCX-only runs."""
from importlib import import_module, metadata
from pathlib import Path
import re
import sys

REQUIREMENTS = Path(__file__).resolve().parents[1] / "requirements.txt"
MODULES = {"python-docx": "docx", "Pillow": "PIL"}
FEATURES = {"pdf": ("pdfplumber", "pypdf", "pypdfium2", "Pillow"),
            "comments/repair": ("python-docx", "lxml")}


def minimums():
    lines = (line.split("#", 1)[0].strip() for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines())
    return dict(line.split(">=", 1) for line in lines if line)


def at_least(value, minimum):
    # Requirements use numeric release floors only. Pre-releases at the floor
    # are lower than the final release, including development snapshots.
    match = re.fullmatch(r"(\d+(?:\.\d+)*)(?:(?:a|b|rc)\d+)?(?:\.post\d+)?(?:\.dev\d+)?", value.split("+")[0])
    if not match:
        return False
    have = tuple(map(int, match[1].split(".")))
    need = tuple(map(int, minimum.split(".")))
    length = max(len(have), len(need))
    have, need = (v + (0,)*(length-len(v)) for v in (have, need))
    return have > need or (have == need and not re.search(r"a|b|rc|dev", match[0]))


def doctor(feature=None, *, only=None, lang="en"):
    def tr(en, zh):
        return zh if lang == "zh" else en
    if sys.version_info < (3, 9):
        raise ValueError("Python 3.9+ required / 需要 Python 3.9 或更高版本")
    if feature is None:
        print("Python", sys.version.split()[0], tr("· DOCX OK","· DOCX 可用"))
    floors = minimums()
    for group, packages in FEATURES.items():
        if feature and group != feature:
            continue
        if lang == "zh" and group == "comments/repair":
            group = "批注和修复"
        issues, details = [], []
        for name in packages:
            if only is not None and name not in only:
                continue
            required = floors[name]
            try:
                current = metadata.version(name)
            except metadata.PackageNotFoundError:
                issues.append(f"{name}>={required} " + tr("missing", "未安装"))
                continue
            if not at_least(current, required):
                issues.append(f"{name} {current} " + tr(f"requires >= {required}", f"需要 >= {required}"))
                continue
            try:
                import_module(MODULES.get(name, name))
            except Exception:
                issues.append(f"{name} {current} " + tr("failed to import", "加载失败"))
                continue
            details.append(f"{name} {current}")
        if issues:
            hint = f'"{sys.executable}" -m pip install -r "{REQUIREMENTS}"'
            message = group + " · " + ", ".join(issues) + "\n" + hint
            if feature:
                raise ValueError(message)
            print(message)
        elif not feature:
            print(group, tr("OK", "可用"), ", ".join(details))
