"""Link raw clauses, checks, review evidence, editions and repeated defects."""

import hashlib
import json
from collections import Counter, defaultdict, deque
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from profiles import fingerprint
from word import W


def digest(value):
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()


def ledger(pack, report, review):
    rows = []
    linked = defaultdict(list)
    active = {(s["role"], s["key"]): s for s in report["coverage"]}
    for i, r in enumerate(pack["rules"], 1):
        stat = active.get((r["role"], r["key"]))
        status = r["status"]
        if status == "off":
            state = "off"
        elif not stat:
            state = "conflict"
        elif status != "required":
            state = status
        elif stat["unknown"]:
            state = "partial"
        elif not stat["checked"]:
            state = "unverified"
        else:
            state = "checked"
        item = {
            "id": r.get("id", f"R{i:04d}"),
            "state": state,
            "role": r["role"],
            "key": r["key"],
            "source": r["source"],
            "value": r["value"],
        }
        rows.append(item)
        if "clause" in r:
            linked[r["clause"]].append(item)
    clauses = []
    manual = (review or {}).get("clause_review", {})
    if set(manual) - {c["id"] for c in pack.get("clauses", [])}:
        raise ValueError("Unknown clause")
    for clause in pack.get("clauses", []):
        cid = clause["id"]
        attached = linked.get(cid, [])
        current = manual.get(cid)
        if current and (
            current["status"] not in ("reviewed", "not_applicable", "open")
            or not current["evidence"].strip()
        ):
            raise ValueError("Missing clause evidence")
        clauses.append(
            dict(
                clause,
                rule_ids=[x["id"] for x in attached],
                review=current or {"status": "open", "evidence": ""},
            )
        )
    counts = Counter(r["state"] for r in rows)
    confirmed = sum(r["status"] == "required" for r in pack["rules"])
    return {
        "rules": rows,
        "clauses": clauses,
        "states": dict(counts),
        "confirmed": confirmed,
        "coverage": round(100 * counts["checked"] / confirmed, 1)
        if confirmed
        else None,
        "open_lines": sum(c["review"]["status"] == "open" for c in clauses),
    }


def doc_properties(path):
    if str(path).lower().endswith(".pdf"):
        import pdfplumber

        with pdfplumber.open(path) as pdf:
            return [k for k in ("Author", "Creator", "Subject") if pdf.metadata.get(k)]
    with ZipFile(path) as z:
        names = z.namelist()
        hints = []
        if "docProps/core.xml" in names:
            root = ET.fromstring(z.read("docProps/core.xml"))
            hints.extend(
                x.tag.split("}")[-1]
                for x in root
                if x.tag.split("}")[-1] in ("creator", "lastModifiedBy")
                and (x.text or "").strip()
            )
        if (
            "word/comments.xml" in names
            and ET.fromstring(z.read("word/comments.xml")).find(W + "comment")
            is not None
        ):
            hints.append("comments")
        return hints


def edition(doc, report, pack, previous, accepted):
    by_id = {r["id"]: r for r in doc["rows"]}
    ids = defaultdict(list)
    chapters = defaultdict(list)
    for r in doc["rows"]:
        key = digest([r["role"], r["text"]])
        ids[key].append(r["id"])
        chapters[r["chapter"]].append(key)
    report["sections"] = {title: digest(keys) for title, keys in chapters.items()}
    report["profile_digest"] = digest(
        {k: v for k, v in pack.items() if k != "overrides"}
    )
    status = defaultdict(list)
    prior = defaultdict(deque)
    if previous:
        if "sections" not in previous:
            raise ValueError("Use a v2 report for edition comparison")
        if set(accepted) - {x["id"] for x in previous["findings"]}:
            raise ValueError("Use IDs from the previous report")
        for old in previous["findings"]:
            prior[old["signature"]].append(old)
    elif accepted:
        raise ValueError("Expected --previous")
    groups = defaultdict(list)
    for f in report["findings"]:
        row = by_id.get(f["paragraph"])
        key = digest([row["role"], row["text"]]) if row else f["location"]
        f["signature"] = digest(
            [
                key,
                f["kind"],
                f["issue"],
                f.get("expected"),
                f.get("actual"),
                f.get("fragments"),
            ]
        )
        f["anchor"] = key
        if previous:
            older = prior[f["signature"]]
            if older:
                old = older.popleft()
                f["prior"] = old["id"]
                # Deep decisions are bound to the entire evidence group. Only the
                # second-pass merger can reapply them after checking dependencies.
                carried = None if old.get("deep_decision") else old.get("decision")
                f["decision"] = accepted.get(old["id"], carried)
                status["accepted" if f["decision"] else "remaining"].append(f["id"])
            else:
                status["new"].append(f["id"])
        groups[
            (
                f["kind"],
                f["issue"],
                str(f.get("expected", "")),
                str(f.get("actual", "")),
            )
        ].append(f)
    report["groups"] = [
        {
            "id": f"G{i:03d}",
            "ids": [f["id"] for f in items],
            "fixable": [
                f["id"] for f in items if f.get("fixable") and not f.get("decision")
            ],
        }
        for i, items in enumerate(groups.values(), 1)
    ]
    if not previous:
        return
    same = previous["profile_digest"] == report["profile_digest"]
    for rest in prior.values():
        for old in rest:
            certain = False
            if (
                same
                and old["kind"] == "校规差异"
                and len(ids.get(old["anchor"], [])) == 1
            ):
                pid = ids[old["anchor"]][0]
                certain = not any(
                    f["paragraph"] == pid and f.get("key") == old.get("key")
                    for f in report["findings"]
                ) and not pack.get("overrides")
            status["resolved" if certain else "recheck"].append(old["id"])
    report["delta"] = {
        "groups": dict(status),
        "same_profile": same,
        "previous_file": previous["document"]["name"],
        "changed": [
            k
            for k in report["sections"]
            if previous["sections"].get(k) != report["sections"][k]
        ],
        "removed": [k for k in previous["sections"] if k not in report["sections"]],
    }


def prepare(doc, path, report, pack, review, mode, lang, previous, accepted, visual):
    from word import resolved

    doc = resolved(doc, pack)
    report["output_lang"] = report["language"] if lang == "auto" else lang
    report["mode"] = mode
    from institution import evidence

    report["selection"] = pack.get("selection")
    report["applicability"] = pack.get("applicability")
    report["institution_checks"] = evidence(doc, pack)
    report["ledger"] = ledger(pack, report, review)
    report["visual"] = visual
    report["profile"] = fingerprint(doc)
    report["samples"] = [
        s for s in pack.get("samples", []) if s["sha256"] != doc["sha256"]
    ]
    report["identity_hints"] = (
        doc_properties(path) if mode in ("blind", "final") else []
    )
    report["review_meta"] = {}
    if review:
        for field in ("scope", "arguments", "blind", "visual_review"):
            if field in review:
                report["review_meta"][field] = review[field]
        if review.get("visual_review") and (
            not visual or review["visual_review"]["sha256"] != visual["sha256"]
        ):
            raise ValueError("PDF mismatch")
        if (
            not report["selection"]
            and review.get("clause_review")
            and review.get("rules_digest") != digest(pack["clauses"])
        ):
            raise ValueError("Wrong clause version")
        if review.get("arguments"):
            valid = {r["id"] for r in doc["rows"]}
            for item in review["arguments"]:
                for k in ("question", "method", "evidence", "conclusion"):
                    if not isinstance(item.get(k), list) or any(
                        type(p) != int or p not in valid for p in item[k]
                    ):
                        raise ValueError("Invalid evidence paragraphs")
    report["rules_digest"] = digest(pack.get("clauses", []))
    if report["selection"]:
        report["rules_digest"] = digest(
            {
                k: pack.get(k)
                for k in (
                    "clauses",
                    "rules",
                    "applicability",
                    "policy",
                    "selection",
                    "quantities",
                )
            }
        )
        if review and review.get("rules_digest") != report["rules_digest"]:
            raise ValueError("Wrong profile version or scope")
    if mode == "format":
        report["findings"] = [
            f
            for f in report["findings"]
            if f["kind"] not in {"写作建议", "审阅意见", "样文建议"}
        ]
        report["counts"] = dict(Counter(f["kind"] for f in report["findings"]))
    if not isinstance(accepted, dict) or not all(
        isinstance(v, str) and v.strip() for v in accepted.values()
    ):
        raise ValueError("Decisions need a reason")
    edition(doc, report, pack, previous, accepted)
    pending = []
    if doc.get("no_text_pages"):
        pending.append("no_text_pages")
    if any(x["state"] == "verify" for x in report["institution_checks"]):
        pending.append("institution_review")
    if report["crosscheck"].get("quantities") and any(
        x["mismatch"] for x in report["crosscheck"]["quantities"]
    ):
        pending.append("quantity_review")
    if not report["ledger"]["confirmed"]:
        pending.append("no_confirmed_rules")
    if (
        report["ledger"]["open_lines"]
        or pack.get("pending")
        and not pack.get("clauses")
    ):
        pending.append("unreviewed_sources")
    if report["ledger"]["states"].get("conflict"):
        pending.append("rule_conflicts")
    if any(
        s["unknown"] or not s["checked"]
        for s in report["coverage"]
        if s["status"] == "required"
    ):
        pending.append("incomplete_checks")
    if report["counts"].get("校规差异"):
        pending.append("format_differences")
    if report["counts"].get("结构提示"):
        pending.append("structure_warnings")
    if doc["revisions"]:
        pending.append("tracked_changes")
    checked = report["review_meta"].get("visual_review", {})
    if (
        not visual
        or visual["matched"] < 0.4
        or not checked.get("notes")
        or set(checked.get("pages", [])) != set(range(1, len(visual["pages"]) + 1))
    ):
        pending.append("page_review")
    if not report["review_meta"].get("scope") and mode != "format":
        pending.append("semantic_review")
    if mode in ("full", "deep", "blind", "final") and not report["review_meta"].get(
        "arguments"
    ):
        pending.append("argument_map")
    if mode == "blind" and not report["review_meta"].get("blind"):
        pending.append("blind_review")
    if report["identity_hints"]:
        pending.append("identity_metadata")
    from evidence import collect

    collect(doc, report)
    if (
        any(x["missing"] or x["duplicate"] for x in report["analysis"]["studies"])
        and "argument_map" not in pending
    ):
        pending.append("argument_map")
    q = report["analysis"]["quantitative"]
    if (
        q
        and (
            any(x["missing"] for x in q["links"])
            or any(x["exception"] for x in q["mixed"])
            or any(x["unmentioned"] for x in q["denominators"])
        )
        and "quantity_review" not in pending
    ):
        pending.append("quantity_review")
    if mode != "format":
        from discourse import build

        report["writing"] = build(doc, report, pack, review or {}, previous)
        w = report["writing"]
        if not w["claims"]["complete"] and "argument_map" not in pending:
            pending.append("argument_map")
        if any(c["verdict"] in ("partial", "conflict") for c in w["claims"]["chains"]):
            pending.append("claim_review")
        if any(x["check"] for x in w["edits"]):
            pending.append("rewrite_review")
        if (
            max(len(w["claims"]["chains"]), len(report["analysis"]["studies"])) > 1
            and not w["synthesis"]
        ):
            pending.append("synthesis_review")
        if w["revision"] and (
            w["revision"]["legacy"]
            or w["revision"]["changes"]
            or w["revision"]["tables"]
        ):
            pending.append("revision_review")
    report["pending_checks"] = pending
    return report
