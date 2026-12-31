"""Lossless host review ledger. Each TSV has three fields and no header."""
import argparse
import json
from pathlib import Path


def rows(path):
    for i, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        fields = line.split("\t")
        if len(fields) != 3 or not all(f.strip() for f in fields):
            raise ValueError(f"{path.name} line {i}: expected three nonempty fields")
        yield fields


def assemble(first, challenges=None, rulings=None):
    if len(first) != 5 or len({p.resolve() for p in first}) != 5:
        raise ValueError("Provide five distinct first reviews")
    committee = challenges is not None
    if committee and (len(challenges) != 5 or rulings is None):
        raise ValueError("Committee requires all challenges and chair decisions")
    if not committee and rulings is not None:
        raise ValueError("Decisions require challenges")
    records = {}
    for i, path in enumerate(first, 1):
        for j, fields in enumerate(rows(path), 1):
            key = ("K" if committee else "P") + f"{i}:{j}"
            records[key] = dict(original=fields, action="keep")
    for i, path in enumerate(challenges or [], 1):
        for line, vote, why in rows(path):
            key = f"K{i % 5 + 1}:{line}"
            if key not in records or "challenge" in records[key] or vote not in (
                "keep", "uncertain", "drop", "保留", "降级", "剔除"
            ):
                raise ValueError(f"Invalid challenge {key}")
            records[key]["challenge"] = dict(reviewer=i, vote=vote, reason=why)
    if committee:
        for key, action, reason in rows(rulings):
            if key not in records or "reason" in records[key] or action not in ("keep", "uncertain", "drop"):
                raise ValueError(f"Invalid ruling {key}")
            records[key].update(action=action, reason=reason)
    accepted = {}
    for key, item in records.items():
        if committee:
            if "challenge" not in item:
                raise ValueError(f"Missing challenge {key}")
            if item["challenge"]["vote"] not in ("keep", "保留") and "reason" not in item:
                raise ValueError(f"Unresolved challenge {key}")
            item.setdefault("reason", "Chair accepts unopposed finding")
        if item["action"] != "drop":
            line = "\t".join(item["original"])
            item["output_row"] = accepted.setdefault(line, len(accepted) + 1)
    return records, list(accepted)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", nargs=5, type=Path)
    parser.add_argument("--challenges", nargs=5, type=Path)
    parser.add_argument("--rulings", type=Path)
    parser.add_argument("-o", type=Path, required=True)
    args = parser.parse_args()
    records, accepted = assemble(args.first, args.challenges, args.rulings)
    from private_output import protect
    args.o.mkdir(parents=True, exist_ok=False)
    protect(args.o)
    for name, lines in (("findings.tsv", accepted),
                        ("drop.txt", [k for k, v in records.items() if v["action"] == "drop"])):
        (args.o / name).write_text("".join(line + "\n" for line in lines), encoding="utf-8")
    (args.o / "ledger.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
