"""Cross-section signals are prompts for reading, never proofs of inconsistency."""

import re
from collections import defaultdict

CAP = re.compile(
    r"(?<![A-Za-z])(?P<label>图|表|figure|fig\.?|table)\s*(?P<num>\d+(?:[.．\-–－]\d+)*)",
    re.IGNORECASE,
)
ABBR = re.compile(r"\b[A-Z][A-Z0-9]{1,8}\b")
PERCENT = re.compile(r"(?<!\d)(\d+(?:\.\d+)?)\s*[%％]")


def refkey(m):
    return (
        "figure" if m["label"].lower() in {"图", "figure", "fig", "fig."} else "table",
        re.sub(r"[．\-–－]", ".", m["num"]),
    )


def signals(rows, pack, add):
    from logic import asserted

    captions = {}
    mentions = {}
    defs = {}
    seen = {}
    abstracts = defaultdict(set)
    metrics = defaultdict(list)
    evidence = defaultdict(list)
    variants = defaultdict(dict)
    for row in rows:
        t = row["text"]
        pid = row["id"]
        role = row["role"]
        if role in {"figure", "table"}:
            m = CAP.match(t)
            if m:
                key = refkey(m)
                if key in captions:
                    add(
                        "结构提示",
                        row,
                        "题注编号可能重复",
                        "核对图表编号及交叉引用。",
                        f"P{captions[key]['id']}, P{pid}",
                    )
                captions[key] = row
        if role not in {"abstract", "english", "body"}:
            continue
        for match in CAP.finditer(t):
            mentions.setdefault(refkey(match), row)
        for match in ABBR.findall(t):
            if match in {
                "II",
                "III",
                "IV",
                "VI",
                "VII",
                "VIII",
                "IX",
                "DOI",
                "ISBN",
                "TODO",
                "URL",
            }:
                continue
            seen.setdefault(match, pid)
            if re.search(
                r"[\(（]\s*"
                + match
                + r"\s*[\)）]|\b"
                + match
                + r"\s*[\(（][a-zA-Z\u4e00-\u9fff]",
                t,
            ):
                defs.setdefault(match, pid)
        for target, alternates in pack.get("terms", {}).items():
            for word in [target, *alternates]:
                if word and word in t:
                    variants[target].setdefault(word, pid)
        nums = {float(n) for n in PERCENT.findall(t)}
        if role in {"abstract", "english"}:
            abstracts[role] |= nums
        if len(nums) == 1:
            for key, pattern in (
                ("accuracy", r"准确率|\baccuracy\b"),
                ("recall", r"召回率|\brecall\b"),
                ("precision", r"精确率|\bprecision\b"),
                ("F1", r"\bF1\b"),
            ):
                if re.search(pattern, t, re.IGNORECASE):
                    metrics[key].append((pid, next(iter(nums)), role))
        for key, pattern in (
            (
                "question",
                r"研究问题|本文旨在|\bresearch question\b|\bwe aim\b|\bobjective\b",
            ),
            ("method", r"方法|采用|提出|\bmethod\b|\bwe (?:use|propose|apply)\b"),
            (
                "evidence",
                r"结果|实验|表明|\b(?:results?|findings|observed|experiments?)\b",
            ),
            ("conclusion", r"综上|结论|局限|\b(?:conclude|conclusion|limitations?)\b"),
        ):
            if re.search(pattern, t, re.IGNORECASE):
                evidence[key].append(pid)
        if (
            asserted(
                r"\b(?:significantly (?:better|outperform\w*|improv\w*)|very good|substantial improvement)\b",
                t,
            )
            and not nums
            and not re.search(r"\bp\s*[<=>]", t, re.IGNORECASE)
        ):
            add(
                "写作建议",
                row,
                "核查效果判断的依据",
                "补充比较对象、指标、效应量及适用的检验依据。",
                "本段用词提示，需结合上下文",
            )
        if asserted(
            r"\b(?:universally applicable|works? in all|always outperforms?|all possible (?:applications|users|patients|scenarios|situations)|guarantees? perfect)\b",
            t,
        ):
            add(
                "写作建议",
                row,
                "核查结论的适用范围",
                "限定到已验证的数据集、对象及条件。",
                "本段范围用语",
            )
    for (kind, num), r in mentions.items():
        if (kind, num) not in captions:
            add(
                "结构提示",
                r,
                f"{'图' if kind == 'figure' else '表'} {num} 未匹配到题注",
                "核对实际题注、自动编号或文本框。",
                "显式图表引用",
            )
    mismatch = (
        abstracts["abstract"]
        and abstracts["english"]
        and abstracts["abstract"] != abstracts["english"]
    )
    if mismatch:
        row = next(r for r in rows if r["role"] == "english")
        add(
            "结构提示",
            row,
            "中英文摘要百分数不一致",
            "核对同一指标、样本、单位和舍入精度。",
            f"ZH {sorted(abstracts['abstract'])}% / EN {sorted(abstracts['english'])}%"
            + (
                " · "
                + ", ".join(
                    f"P{p} {v:g}%"
                    for items in metrics.values()
                    for p, v, _ in items[:8]
                )
                if len(metrics) == 1
                else ""
            ),
        )
    index = {r["id"]: r for r in rows}
    for key, items in metrics.items():
        if (
            len({v for _, v, _ in items}) > 1
            and any(x[2] == "body" for x in items)
            and any(x[2] != "body" for x in items)
        ):
            if (
                mismatch
                and len(metrics) == 1
                and {r for _, _, r in items} == {"abstract", "english", "body"}
                and {v for _, v, _ in items}
                == abstracts["abstract"] | abstracts["english"]
            ):
                # Both prompts refer to the same estimates. Keep all locations.
                continue
            add(
                "结构提示",
                index[items[0][0]],
                "摘要和正文的指标值需核对",
                "检查是否在比较同一实验条件与数据集。",
                key + " · " + ", ".join(f"P{p} {v:g}%" for p, v, _ in items[:8]),
            )
    for term, found in variants.items():
        if len(found) > 1:
            add(
                "结构提示",
                index[
                    next(
                        (p for word, p in found.items() if word != term),
                        next(iter(found.values())),
                    )
                ],
                "同一术语出现多种写法",
                "按术语表核对语义后统一。",
                term + " · " + ", ".join(f"{word} P{p}" for word, p in found.items()),
            )
    return {
        "abbreviations": {
            k: {"first": v, "definition": defs.get(k)} for k, v in seen.items()
        },
        "metrics": dict(metrics),
        "quantities": quantities(rows, pack),
        "evidence": dict(evidence),
        "terms": dict(variants),
    }


SMALL = dict(
    zip(
        ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"],
        range(1, 11),
    )
)
SMALL.update(dict(zip("一二三四五六七八九十", range(1, 11))))
SMALL.update(
    dict(
        zip(
            [
                "ein",
                "zwei",
                "drei",
                "vier",
                "fünf",
                "sechs",
                "sieben",
                "acht",
                "neun",
                "zehn",
            ],
            range(1, 11),
        )
    )
)


def quantities(rows, pack):
    """Match only explicitly configured concepts, grouping by scope and unit."""
    out = []
    for spec in pack.get("quantities", []):
        aliases = spec["aliases"]
        if not aliases or not all(isinstance(s, str) and s.strip() for s in aliases):
            raise ValueError("Nonempty quantity aliases required")
        unit = spec.get("unit", "count")
        pattern = re.compile(
            r"(?<![\d.,a-zA-Z])(\d[\d,.]*\d|\d|"
            + "|".join(SMALL)
            + r")\s*"
            + (r"[%％]\s*" if unit == "%" else "")
            + r"(?:个|项|名)?(?:"
            + "|".join(re.escape(s) for s in aliases)
            + r")(?![a-zA-Z])",
            re.IGNORECASE,
        )
        groups = defaultdict(list)
        for r in rows:
            if r["role"] not in ("body", "english", "german", "abstract"):
                continue
            t = re.sub(r"[-‐‑] +", "", r["text"])
            scopes = spec.get("scopes", {})
            matched = [
                s
                for s, markers in scopes.items()
                if any(m.casefold() in t.casefold() for m in markers)
            ]
            if scopes and len(matched) != 1:
                continue
            for hit in pattern.finditer(t):
                scope = matched[0] if matched else spec.get("scope", "")
                # Distinguish a subset/result from the size of the full analysis.
                before = t[max(0, hit.start() - 90) : hit.start()].casefold()
                for sub, phrases in spec.get("qualifiers", {}).items():
                    if any(
                        before.rstrip().endswith(phrase.casefold())
                        for phrase in phrases
                    ):
                        scope = sub
                        break
                value = hit[1].casefold()
                if value in SMALL:
                    n = SMALL[value]
                elif unit == "count" and re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", value):
                    n = int(re.sub(r"[.,]", "", value))
                else:
                    try:
                        n = float(value.replace(",", "."))
                    except ValueError:
                        continue
                groups[scope].append(
                    {
                        "value": n,
                        "p": r["id"],
                        "page": r.get("page"),
                        "role": r["role"],
                        "chapter": r["chapter"],
                    }
                )
        if not groups:
            groups[spec.get("scope", "")] = []
        for scope, hits in groups.items():
            unique = {h["value"] for h in hits}
            across = len({(h["chapter"], h["role"]) for h in hits}) >= 2
            out.append(
                {
                    "concept": spec["name"],
                    "scope": scope,
                    "unit": unit,
                    "hits": hits,
                    "across": across,
                    "mismatch": across and len(unique) > 1,
                }
            )
    return out
