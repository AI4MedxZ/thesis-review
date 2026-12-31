"""Choose an exact academic scope and effective date. Never infer a historical violation."""

import re
from datetime import date

from profiles import read, validate

FIELDS = ("school", "faculty", "degree", "type", "language")


def choose(path, context=None):
    if not path:
        if context:
            raise ValueError("A context needs a profile or catalog")
        return {"version": 1, "rules": []}
    data = read(path)
    if "profiles" not in data:
        if context:
            if "applicability" not in data:
                raise ValueError("Profile lacks applicability metadata")
            choices = [data]
        else:
            if "applicability" in data:
                raise ValueError("Specify --context for this scoped profile")
            return validate(data)
    else:
        if not context:
            raise ValueError(
                "Catalog needs --context with school, faculty, degree, type, language and submission_date"
            )
        choices = data["profiles"]
    ctx = read(context)
    submitted = (
        date.fromisoformat(ctx["submission_date"])
        if ctx.get("submission_date")
        else None
    )
    asof = (
        date.fromisoformat(ctx["review_date"]) if ctx.get("review_date") else submitted
    )
    if not asof:
        raise ValueError("Provide submission_date or explicit scenario review_date")
    hits = []
    for p in choices:
        a = p["applicability"]
        if not all(
            isinstance(a[k], str)
            and a[k].strip()
            and a[k].casefold() == ctx[k].strip().casefold()
            for k in FIELDS
        ):
            continue
        if a.get("from") and asof < date.fromisoformat(a["from"]):
            continue
        if a.get("until") and asof > date.fromisoformat(a["until"]):
            continue
        hits.append(p)
    if len(hits) != 1:
        raise ValueError(
            f"{len(hits)} matching profiles. Resolve missing or overlapping scope/date before checking."
        )
    return validate(
        dict(
            hits[0],
            terms={**hits[0].get("terms", {}), **ctx.get("terms", {})},
            quantities=hits[0].get("quantities", []) + ctx.get("quantities", []),
            selection={
                "context": ctx,
                "as_of": asof.isoformat(),
                "simulation": submitted != asof,
            },
        )
    )


def section_key(text):
    import unicodedata

    text = re.sub(r"([aouAOU])¨", r"\1" + "\u0308", text)
    text = re.sub(r"¨\s*([aouAOU])", r"\1" + "\u0308", text)
    return unicodedata.normalize("NFC", re.sub(r"\s+", "", text)).casefold()


def evidence(doc, pack):
    """Only observations, never a signature, approval or inference of AI use."""
    rows = doc["rows"]
    policy = pack.get("policy", {})
    checks = []

    def record(label, found, state=None, source=None):
        checks.append(
            {
                "check": label,
                "state": state or ("observed" if found else "verify"),
                "pages": sorted({r["page"] for r in found if r.get("page")}),
                "blocks": [r["id"] for r in found[:6]],
                "source": source,
            }
        )

    for role, rule in policy.get("summaries", {}).items():
        matches = [r for r in rows if r["role"] == role]
        pages = {r["page"] for r in matches if r.get("page")}
        state = "observed"
        if not matches or any(r["style"] == "inferred-summary" for r in matches):
            state = "verify"
        if rule.get("max_pages") and (not pages or len(pages) > rule["max_pages"]):
            state = "verify"
        if matches and rule.get("placement"):
            start = next(
                (
                    r["id"]
                    for r in rows
                    if r["role"] == "h1"
                    and not re.search(
                        r"(?i)summary|abstract|zusammenfassung|摘要", r["text"]
                    )
                ),
                None,
            )
            if not start or (matches[0]["id"] < start) != (
                rule["placement"] == "front"
            ):
                state = "verify"
        record(role + " summary", matches, state, rule.get("source"))
    for item in policy.get("sections", []):
        matches = [
            r
            for r in rows
            if r["role"] != "toc"
            and len(r["text"]) < 180
            and any(
                section_key(r["text"]).startswith(section_key(s))
                for s in item["prefixes"]
            )
        ]
        record(item["name"], matches, source=item["source"])
    if policy.get("no_we"):
        record(
            "we",
            [
                r
                for r in rows
                if r["role"] in ("body", "english")
                and re.search(r"\bwe\b", r["text"], re.IGNORECASE)
            ],
            "clear",
            policy["no_we"],
        )
        if checks[-1]["blocks"]:
            checks[-1]["state"] = "verify"
    if policy.get("ai"):
        ai = policy["ai"]
        matches = [
            r
            for r in rows
            if r["role"] != "toc"
            and any(w.casefold() in r["text"].casefold() for w in ai["markers"])
        ]
        record("AI disclosure", matches, "verify", ai["source"])
    return checks


def ai_draft(pack, doc, review, lang):
    ai = pack.get("policy", {}).get("ai")
    if not ai:
        return None
    zh = lang == "zh"
    out = [
        "# " + ("AI 使用记录草稿" if zh else "Draft AI use log"),
        "",
        (
            "仅作核对。须由作者据实确认全文使用情况，按学校要求填写、签名。工具未自动判断是否使用 AI。"
            if zh
            else "Author verification required. Check the full history and sign the required institutional form personally. No usage status inferred."
        ),
        "",
        ai["source"],
        "",
        ai["used"],
        "",
        ai["unused"],
        "",
        "| 工具 | 版本 | 用途 | 涉及章节 | 验证方式 |"
        if zh
        else "| Tool | Version | Purpose | Sections | Validation |",
        "|---|---|---|---|---|",
    ]
    for row in (review or {}).get("ai_log", []) or [{}]:
        out.append(
            "| "
            + " | ".join(
                str(row.get(k, "—")).replace("|", "/").replace("\n", " ")
                for k in ("tool", "version", "purpose", "sections", "validation")
            )
            + " |"
        )
    return "\n".join(out) + "\n"
