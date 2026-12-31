"""Protect generated directories without changing the project's ignore file."""
from pathlib import Path
import sys


def protect(folder):
    folder = Path(folder)
    if folder.is_symlink():
        raise ValueError(f"Choose a private directory instead of a link: {folder}")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    marker = folder / ".gitignore"
    if marker.is_symlink():
        raise ValueError(f"Unexpected link at {marker}")
    try:
        with marker.open("x", encoding="utf-8") as handle:
            handle.write("# Thesis Review private output\n*\n")
    except FileExistsError:
        # Never rewrite user rules, even if they contain exceptions.
        if marker.read_bytes().strip().splitlines()[-1:] != [b"*"]:
            print(f"Existing ignore rules preserved in {folder}. Check git status before sharing. "
                  "已有忽略规则未修改，分享前请核对 Git 状态。", file=sys.stderr)
    return folder
