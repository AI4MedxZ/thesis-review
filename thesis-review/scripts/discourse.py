"""Argument coverage, reverse outline, personal style and revision safety."""

import re
from collections import Counter, defaultdict
from hashlib import sha256
from statistics import median
from difflib import SequenceMatcher
from logic import scope_key, has, sentences, polarity, SIM, LIMIT, CAUSE, asserted
from research import SUMMARIES, mapping
from word import language

FIELDS = ("question", "method", "evidence", "conclusion")
VERDICTS = ("supported", "partial", "conflict", "unclear")
MOVES = {
    "limit": r"limitations?|caution|cannot be generalized|局限|不足之处|不能外推|einschränkung",
    "gap": r"remains? (?:unknown|unclear|uncertain)|lack of evidence|few studies|little is known|limited insight|尚不清楚|鲜有|尚无|研究空白|亟待",
    "aim": r"\b(?:aims?|objective[s]?|hypothes[ie]s|research question)\b|\bto (?:assess|investigate|explore|evaluate)\b|in this work|this thesis (?:focuses|is focused)|本文旨在|研究问题|研究目的|研究假设",
    "synthesis": r"taken together|across (?:the |all )?(?:\w+ )?studies|collectively|综合来看|综上|总体而言|zusammenfassend",
    "contrast": r"\b(?:contrary|unlike|in contrast|consistent with|whereas|previous studies|prior work)\b|与.{1,14}(?:相反|一致|不同)|既往研究",
    "inference": r"\b(?:suggests?|implies?|may reflect|because|therefore|thus|interpretation)\b|提示|可能是|因此|说明|意味着",
    "result": r"\b(?:we found|showed|observed|results?|table \d|figure \d)\b|结果|发现|表\s*\d|图\s*\d|ergebnisse",
    "method": r"\b(?:participants|we used|was used|evaluated|estimated|measured|computed|recruited|selected)\b|采用|纳入|测量|构建",
    "future": r"future studies|further research|未来工作|未来研究|有待|展望",
}


def fingerprint(text):
    return sha256(text.encode()).hexdigest()


def prose(rows):
    for r in rows:
        t = r["text"]
        if r["role"] not in ("body", *SUMMARIES):
            continue
        if has(r"^(?:abbreviations:|notes?:|[（(][A-Z][–),）]|\d+\s*[:=])", t):
            continue
        if not has("[a-zA-Z]{2}|[一-龥]", t):
            continue
        yield r


def outline(rows):
    scope = mapping(rows)[1]
    result = []
    for r in prose(rows):
        p = r["id"]
        stage, n = scope.get(p, (None, None))
        parts = sentences(r["text"])
        scores = [
            (k, i, s)
            for k, v in MOVES.items()
            for i, s in enumerate(parts)
            if has(v, s)
        ]
        if scores:
            move, _, lead = scores[0]
        else:
            move = (
                "context"
                if stage == "question"
                else stage
                if stage in ("method", "result")
                else "other"
            )
            lead = parts[0] if parts else r["text"]
        if not stage and has(
            r"\b(?:conclusion|conclusions)\b|总结与讨论|总结与展望", r["chapter"]
        ):
            stage = "discussion"
        result.append(
            dict(
                p=p,
                page=r.get("page"),
                chapter=r["chapter"],
                stage=stage,
                study=n,
                move=move,
                previous=result[-1]["move"]
                if result and result[-1]["chapter"] == r["chapter"]
                else "",
                cues=list(dict.fromkeys(x[0] for x in scores)),
                lead=lead[:165] + ("…" if len(lead) > 165 else ""),
            )
        )
    return result


def style(doc):
    ps = [r["text"] for r in prose(doc["rows"]) if r["role"] == "body"]
    ss = [s for p in ps for s in sentences(p)]
    zh = language(doc) == "zh"
    lengths = [len(re.findall("[一-龥]" if zh else r"\b[\w’-]+\b", s)) for s in ss]
    return dict(
        sha256=doc["sha256"],
        language=language(doc),
        paragraphs=len(ps),
        sentences=len(ss),
        median=median(lengths) if ss else None,
        first_person=round(
            sum(has(r"\b(?:I|we|our)\b|我们|本人", s) for s in ss)
            * 100
            / max(1, len(ss)),
            1,
        ),
        hedge=round(
            sum(
                has(r"\b(?:may|might|could|suggests?|appears?)\b|可能|或许|提示", s)
                for s in ss
            )
            * 100
            / max(1, len(ss)),
            1,
        ),
        moves=dict(Counter(x["move"] for x in outline(doc["rows"]))),
    )


def library(doc, pack):
    lib = pack.get("library") or {}
    target = style(doc)
    groups = defaultdict(list)
    for x in lib.get("entries", []):
        if x["sha256"] == doc["sha256"] or x["language"] != target["language"]:
            continue
        if x["kind"] == "own" or (
            x["kind"] == "example"
            and (not lib.get("discipline") or x.get("discipline") == lib["discipline"])
        ):
            groups[x["kind"]].append(x)
    stats = []
    for kind, items in groups.items():
        valid = [x for x in items if x["sentences"]]
        for k in ("median", "first_person", "hedge"):
            vals = [x[k] for x in valid]
            if vals and target[k] is not None:
                stats.append(
                    dict(
                        kind=kind,
                        feature=k,
                        n=len(vals),
                        value=target[k],
                        reference=median(vals),
                        range=[min(vals), max(vals)],
                        outside=not min(vals) <= target[k] <= max(vals),
                    )
                )
    return dict(
        target=target,
        comparison=stats,
        examples=[
            dict(
                sha256=x["sha256"], discipline=x.get("discipline", ""), moves=x["moves"]
            )
            for x in groups["example"]
        ],
    )


GENERAL_FRAME = ("subject", "approach", "basis", "assumptions", "scope")
FRAME = ("design", "population", "baseline", "endpoint", "time", "model")


def verify_chains(rows, review, studies):
    lookup = {r["id"]: r for r in rows}
    chains = []
    covered = set()
    used = set()
    for i, a in enumerate(review.get("arguments", []), 1):
        ids = {k: a.get(k, []) for k in FIELDS}
        n = a.get("study", i)
        if type(n) != int or n <= 0 or n in used:
            raise ValueError("Provide unique positive study IDs")
        used.add(n)
        gaps = []
        refs = {}
        for k, nums in ids.items():
            if not isinstance(nums, list) or any(
                type(p) != int or p not in lookup for p in nums
            ):
                raise ValueError("Invalid evidence paragraphs")
            if not nums or not any(
                lookup[p]["role"] not in ("toc", "front", "ref", "title", "other")
                for p in nums
            ):
                gaps.append(k)
            e = a.get("quotes", {}).get(k)
            if e is not None:
                if (
                    not isinstance(e, dict)
                    or e.get("p") not in nums
                    or not isinstance(e.get("quote"), str)
                    or not e["quote"].strip()
                    or e["quote"] not in lookup[e["p"]]["text"]
                ):
                    raise ValueError(f"Unverified quote for study {n}, {k}")
                refs[k] = e
            else:
                gaps.append(k + "_quote")
        if (
            "evidence" in refs
            and "conclusion" in refs
            and refs["evidence"]["p"] == refs["conclusion"]["p"]
        ):
            gaps.append("same_anchor")
        if any(
            lookup[e["p"]]["role"] in ("toc", "front", "ref", "other", "title")
            for e in refs.values()
        ):
            gaps.append("anchor_role")
        if len({e["p"] for e in refs.values()}) < 3:
            gaps.append("distinct_anchors")
        if len(set(p for nums in ids.values() for p in nums)) < 3 or set(
            ids["evidence"]
        ) == set(ids["conclusion"]):
            gaps.append("distinct_sources")
        verdict = a.get("verdict", "unclear")
        if verdict not in VERDICTS:
            raise ValueError("Invalid argument verdict")
        if any(
            not isinstance(a.get(k), str) or not a[k].strip()
            for k in ("claim", "note", "counter")
        ):
            gaps.append("rationale")
        if any(
            lookup[p]["role"] in ("h1", "h2", "h3")
            for p in (refs[k]["p"] for k in ("conclusion", "evidence") if k in refs)
        ):
            gaps.append("heading_only")
        if verdict == "unclear":
            gaps.append("verdict")
        frame = a.get("frame", {})
        if not isinstance(frame, dict):
            raise ValueError("Invalid comparison frame")
        fields = GENERAL_FRAME if any(k in frame for k in ("subject","approach","basis")) else FRAME
        for field in fields:
            if not isinstance(frame.get(field), str) or not frame[field].strip():
                gaps.append(field)
        if not gaps:
            covered.add(n)
        chains.append(
            dict(
                study=n,
                frame={k: frame.get(k, "") for k in fields},
                verdict=verdict,
                gaps=gaps,
                quotes=refs,
                **ids,
                **{
                    k: a.get(k, "")
                    for k in (
                        "claim",
                        "note",
                        "counter",
                        "mentor",
                        "defense",
                        "answer",
                        "revision",
                    )
                },
            )
        )
    required = {g["number"] for g in studies} | used
    expected = review.get("expected_studies", [])
    if not isinstance(expected, list) or any(type(n) != int or n < 1 for n in expected):
        raise ValueError("Invalid expected studies")
    required.update(expected)
    # A numbered research objective list is an independent check on omissions.
    objectives = [
        r["id"]
        for r in rows
        if r["role"] == "body"
        and has(
            r"^(?:[ivx]+[.)]|\d+[.)])\s*(?:to (?:assess|explore|evaluate|investigate|determine)|探讨|研究|分析)",
            r["text"],
        )
    ]
    unknown = sorted(set(objectives) - {p for g in chains for p in g["question"]})
    return dict(
        chains=chains,
        missing=sorted(required - covered),
        unmapped=unknown,
        complete=bool(chains) and required == covered and not unknown,
    )


def risks(t):
    return dict(
        numbers=re.findall(r"(?<![A-Za-z0-9])[+−-]?\d+(?:[.,]\d+)?(?:\s*[%％])?", t),
        sign=polarity(t),
        negation=has(r"\b(?:never|not|no|cannot|without|nicht)\b|未|不|无显著", t),
        condition=has(
            SIM
            + "|"
            + LIMIT
            + r"|\b(?:if|unless|assuming|under|may|might|could|only|except)\b|若|可能|仅|除外",
            t,
        ),
        causal=asserted(CAUSE, t),
        citations=re.findall(r"\[[\d, –-]+\]|\b[A-Z][a-z]+ (?:et al\. )?\d{4}", t),
        significance=has(r"\bsignificant(?:ly)?\b|显著|统计学意义|signifikant", t),
        universal=has(
            r"\b(?:all|every|always|universal\w*|none)\b|所有|均|各组|全部|任何", t
        ),
        threshold=re.findall(r"(?<![A-Za-z])[Pp]\s*([<>≤≥=＜＞＝])", t),
    )


def snapshots(doc):
    out = []
    for r in doc["rows"]:
        if r["role"] not in ("body", *SUMMARIES, "figure", "table"):
            continue
        text = r["text"]
        out.append(
            dict(
                p=r["id"],
                role=r["role"],
                hash=fingerprint(text),
                features={k: fingerprint(str(v)) for k, v in risks(text).items()},
            )
        )
    return dict(
        paragraphs=out,
        tables={
            str(t["caption"]): fingerprint(str(t["cells"]))
            for t in doc.get("table_data", [])
        },
    )


def revision(old, new):
    previous = (old or {}).get("writing", {})
    if not old:
        return None
    if not previous.get("snapshot"):
        return {"legacy": True}
    prior = previous["snapshot"]
    a, b = prior["paragraphs"], new["paragraphs"]
    changes = []
    affected = set()
    for op, x, y, s, t in SequenceMatcher(
        None, [r["hash"] for r in a], [r["hash"] for r in b], autojunk=False
    ).get_opcodes():
        if op == "equal":
            continue
        old_ids = [r["p"] for r in a[x:y]]
        affected.update(old_ids)
        flags = set()
        if op == "replace" and y - x == t - s:
            for u, v in zip(a[x:y], b[s:t]):
                flags.update(
                    k for k in u["features"] if u["features"][k] != v["features"].get(k)
                )
        else:
            flags.add("alignment")
        changes.append(
            dict(old=old_ids, new=[r["p"] for r in b[s:t]], risks=sorted(flags), op=op)
        )
    changed_tables = [
        int(p) for p, h in prior["tables"].items() if h != new["tables"].get(p)
    ]
    added_tables = [int(p) for p in new["tables"] if p not in prior["tables"]]
    affected.update(changed_tables)
    revisit = [
        g["study"]
        for g in previous.get("claims", {}).get("chains", [])
        if affected.intersection(p for k in FIELDS for p in g[k])
    ]
    return dict(
        legacy=False,
        changes=changes,
        tables=changed_tables + added_tables,
        revisit=revisit,
    )


def estimate_kind(raw, before):
    if has(r"\d\s*%?\s*(?:to|至|到|auf)\s*\d", raw):
        if has(r"(?:ranging|ranged|ranges?|varied) from\s*$|范围|区间", before):
            return "interval"
        if has(r"\b(?:from|von)\s*$|从$|由$", before):
            return "change"
    return scope_key(raw)[3]


def build(doc, report, pack, review, old):
    rows = doc["rows"]
    lines = outline(rows)
    claims = verify_chains(rows, review, report["analysis"]["studies"])
    snap = snapshots(doc)
    by = {r["id"]: r for r in rows}
    edits = []
    for it in review.get("edits", []):
        p = it.get("p")
        if (
            p not in by
            or not all(
                isinstance(it.get(k), str) and it[k].strip()
                for k in ("quote", "replacement", "why")
            )
            or it["quote"] not in by[p]["text"]
        ):
            raise ValueError("Unverified rewrite")
        before, after = risks(it["quote"]), risks(it["replacement"])
        edits.append(dict(it, check=[k for k in before if before[k] != after[k]]))
    chapters = []
    for k in ["question", "discussion"]:
        subset = [x for x in lines if x["stage"] == k]
        if subset:
            need = (
                ["gap", "aim"]
                if k == "question"
                else ["contrast", "inference", "limit", "synthesis"]
            )
            chapters.append(
                dict(
                    stage=k,
                    locations={
                        v: [x["p"] for x in subset if v in x["cues"]] for v in need
                    },
                )
            )
    synthesis = review.get("synthesis", {})
    if synthesis and (
        not all(
            isinstance(synthesis.get(k), str) and synthesis[k].strip()
            for k in ("common", "differences", "limit", "implication")
        )
        or not synthesis.get("paragraphs")
        or any(p not in by for p in synthesis["paragraphs"])
    ):
        raise ValueError("Incomplete synthesis")
    sections = review.get("sections", [])
    for item in sections:
        if (
            not item.get("paragraphs")
            or any(p not in by for p in item["paragraphs"])
            or not all(
                isinstance(item.get(k), str) and item[k].strip()
                for k in ("focus", "assessment", "action")
            )
        ):
            raise ValueError("Invalid section review")
    topics = []
    for group in review.get("topics", []):
        if (
            group.get("priority") not in ("correct", "qualify", "style")
            or not group.get("paragraphs")
            or any(p not in by for p in group["paragraphs"])
            or not all(
                isinstance(group.get(k), str) and group[k].strip()
                for k in ("issue", "action")
            )
        ):
            raise ValueError("Invalid feedback group")
        topics.append(
            dict(
                group,
                items=[
                    x["id"]
                    for x in report["findings"]
                    if x.get("paragraph") in group["paragraphs"]
                    and (not group.get("issues") or x["issue"] in group["issues"])
                ],
            )
        )
    quantitative = []
    for r in rows:
        if r["role"] not in SUMMARIES:
            continue
        for sentence in sentences(r["text"]):
            for m in re.finditer(
                r"(?i)(?:95\s*%\s*CI|置信区间|(?:HR|OR|RR)\s*[=:]|Δ|差值|difference of)?\s*[+−-]?\d+(?:[.,]\d+)?(?:\s*(?:%|％|个百分点|percentage points?))?(?:\s*(?:to|至|到|auf|–|—)\s*\d+(?:[.,]\d+)?\s*[%％]?)?",
                sentence,
            ):
                raw = m[0].strip()
                if not re.search(
                    r"[%％.,]|百分点|points|[–—]|Δ|差值|HR|OR|RR", raw, re.I
                ):
                    continue
                kind = estimate_kind(raw, sentence[: m.start()].rstrip())
                quantitative.append(
                    dict(
                        p=r["id"],
                        role=r["role"],
                        raw=raw,
                        kind=kind,
                        context=sentence[max(0, m.start() - 45) : m.end() + 45],
                    )
                )
    # Keep hypotheses distinct from the host's confirmed edits.
    return dict(
        estimates=quantitative,
        topics=topics,
        sections=sections,
        outline=lines,
        claims=claims,
        style=library(doc, pack),
        snapshot=snap,
        revision=revision(old, snap),
        chapters=chapters,
        edits=edits,
        synthesis=synthesis,
    )
