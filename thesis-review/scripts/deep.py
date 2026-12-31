"""One reviewer, two independent inputs. Build the worklist and an auditable union."""
from collections import Counter
from deep_checks import Source, frame_fields, calculate, require
from deep_scan import scan, WRITING
from workflow import digest
from word import resolved

SCHEMA = "thesisreview-deep-1"
LEVELS = ("P0", "P1", "P2")


def combine(primary, supplement):
    """Use the ordinary review path for comments, quotation checks and issue IDs."""
    if supplement is None:
        return primary
    if not primary or not str(primary.get("scope") or "").strip() or not primary.get("arguments"):
        raise ValueError("Deep needs a scoped primary review and arguments before the second pass")
    if supplement.get("schema") != SCHEMA or supplement.get("primary") != digest(primary):
        raise ValueError("The second pass belongs to a different primary review")
    if supplement.get("sha256") != primary["sha256"]:
        raise ValueError("Wrong second-pass manuscript")
    if not isinstance(supplement["items"], list):
        raise ValueError("Deep items must be a list")
    return dict(primary, items=primary["items"] + supplement["items"])


def dependencies(src, places):
    return digest([(p, src.rows[p]["text"], src.rows[p]["role"], src.tables.get(p))
                   for p in sorted(set(places))])


def evidence(src, entry):
    refs = entry.get("refs", [])
    if not isinstance(refs, list):
        raise ValueError("Expected refs array")
    anchors = [src.anchor(x) for x in refs]
    checks = entry.get("checks", [])
    if not isinstance(checks, list):
        raise ValueError("Expected checks array")
    return anchors, [dict(input=op, result=calculate(op, anchors)) for op in checks]


def signature(task, src, answer):
    deps = set(task["places"])
    deps.update(x["p"] for x in answer.get("refs", []))
    if not deps.issubset(src.rows):
        return None
    visual = any("page" in x for x in answer.get("refs", [])) or any(
        src.rows[p]["role"]=="figure" for p in deps)
    return digest([task, dependencies(src, deps),
                   src.visual.get("sha256") if visual else None])


def worklist(tasks, src, old, scope, revision):
    # Reuse only closing notes whose evidence and task scope are still identical.
    # An issue must be checked afresh, never closed just because it disappeared.
    prior = old.get("answers", {}) if old.get("scope_key")==scope else {}
    linked = {x.get("task") for x in old.get("entries", [])}
    queue, reused, revisit = {}, [], []
    for key, task in tasks.items():
        prev = prior.get(key, {})
        cached = prev.get("record", {})
        same = (cached.get("state") in ("checked","na") and key not in linked
                and prev.get("signature") and prev["signature"]==signature(task,src,cached))
        # Non-local conclusions and absence claims must be reconsidered on edits.
        if revision and (task["kind"] in (*WRITING,"scope_trace","joint_scope","application","basis","universal","reverse","appendix","commitment")
                         or cached.get("state")=="na" or not task["places"]
                         or any(src.rows[p]["role"]=="figure" for p in task["places"])
                         or any("page" in x or src.rows.get(x["p"],{}).get("role")=="figure"
                                for x in cached.get("refs", []))):
            same = False
        if same:
            queue[key] = cached
            reused.append(key)
        else:
            queue[key] = dict(state="open",note="",refs=[])
            if key in prior:
                revisit.append(key)
    return queue, reused, revisit


def responses(tasks, supplied, src):
    if set(supplied) != set(tasks):
        raise ValueError("Use the whole Deep worklist. Leave unreviewed questions open")
    records = {}
    for key, task in tasks.items():
        answer = supplied[key]
        state = answer["state"]
        if state not in ("open","checked","na","uncertain"):
            raise ValueError("Invalid answer state")
        refs, calculations = evidence(src, answer)
        if state!="open":
            require(answer, ["note"])
        if state=="checked" and any(not isinstance(x,dict) for x in refs):
            raise ValueError("Invalid evidence list")
        if state=="checked" and not refs:
            raise ValueError("Checked tasks need quoted evidence: "+key)
        if task["kind"]=="reverse":
            if state=="na":
                raise ValueError("A declared claim cannot be skipped")
            if state=="checked":
                require(answer, ["counter","verdict"])
                if answer["verdict"] not in ("supported","partial","conflict"):
                    raise ValueError("Mark unresolved claims uncertain")
                frame_fields(answer.get("frame"))
                if len({x["p"] for x in refs})<2 or not {"claim","evidence"}.issubset(
                        {x.get("role") for x in refs}):
                    raise ValueError("Trace claim and evidence to different sources")
                claims={x["p"] for x in refs if x.get("role")=="claim"}
                support={x["p"] for x in refs if x.get("role")=="evidence"}
                if not claims.isdisjoint(support):
                    raise ValueError("Keep the claim and supporting locations separate")
                if not claims.intersection(task["conclusion"]):
                    raise ValueError("Quote the conclusion of the primary claim")
                if task["evidence"] and not support.intersection(task["evidence"]):
                    raise ValueError("Include the primary evidence alongside any new sources")
        if state=="checked" and task["kind"] in WRITING:
            require(answer, ["action"])
        records[key] = dict(record=answer, calculations=calculations,
                            signature=signature(task,src,answer))
    return records


def collect_entries(report, primary, supplement, tasks, src, scope):
    primary_items = (primary or {}).get("items", [])
    items = primary_items + (supplement or {}).get("items", [])
    findings = [f for f in report["findings"] if f["kind"]=="审阅意见"]
    if len(findings) != len(items):
        raise ValueError("Review and report item counts differ")
    entries=[]
    for i, (item, finding) in enumerate(zip(items,findings)):
        second = i>=len(primary_items)
        state = item.get("status","confirmed")
        level = item.get("priority","P1")
        key = item.get("task")
        if state not in ("confirmed","uncertain") or level not in LEVELS:
            raise ValueError("Use confirmed or uncertain and P0/P1/P2")
        if key is not None and key not in tasks:
            raise ValueError("Unknown task ID")
        refs, calculations = evidence(src,item)
        if type(item["paragraph"]) is not int:
            raise ValueError("Expected a paragraph number")
        if second:
            require(item, ["task","counter","priority","status"])
            if state=="confirmed" and not refs:
                raise ValueError("A confirmed second-pass finding needs supporting evidence")
        topic = item.get("topic")
        if topic is not None:
            require(item, ["topic"])
        else:
            topic = digest([item["paragraph"],item["issue"].strip().casefold()])
        ps = [item["paragraph"]] + [x["p"] for x in refs]
        sig=digest([scope, topic, item["issue"],item["advice"],item["source"],
                    level,state,refs,dependencies(src,ps),calculations,item.get("counter"),
                    src.visual.get("sha256") if any("page" in x for x in refs) else None,
                    digest([tasks[key], dependencies(src,tasks[key]["places"])]) if key else None])
        entries.append(dict(id=finding["id"],phase="second" if second else "primary",
                            topic=topic, priority=level,status=state,task=key,
                            issue=item["issue"], advice=item["advice"], source=item["source"],
                            p=item["paragraph"], quote=item["quote"], refs=refs,
                            counter=item.get("counter",""), signature=sig, calculations=calculations))
    return entries


def group_issues(entries, old, accept, src, changed):
    groups={}
    for e in entries:
        groups.setdefault(e["topic"],[]).append(e)
    prev={x["signature"]:x for x in old.get("issues",[])}
    known={x["id"] for x in prev.values()}
    if set(accept)-known:
        raise ValueError("Unknown previous Deep issue ID")
    issues=[]
    for topic, seq in groups.items():
        sig=digest(sorted(e["signature"] for e in seq))
        past=prev.get(sig)
        reason=None
        if past:
            reason=accept.get(past["id"],past.get("exception"))
            if changed and any(not e["refs"] or any("page" in x or
                    src.rows[x["p"]]["role"]=="figure" for x in e["refs"]) for e in seq):
                reason=None
        issues.append(dict(id=f"D{len(issues)+1:04d}",topic=topic,signature=sig,
            priority=min(e["priority"] for e in seq),
            status="uncertain" if any(e["status"]=="uncertain" for e in seq) else "confirmed",
            members=[e["id"] for e in seq], places=sorted({p for e in seq for p in
                    [e["p"],*(x["p"] for x in e["refs"])]}),
            prior=past["id"] if past else None, exception=reason))
    issues.sort(key=lambda i:(bool(i["exception"]),i["priority"],i["id"]))
    return issues


def build(doc, pack, report, primary, supplement, discipline, custom, previous, accept):
    doc=resolved(doc,pack)
    src=Source(doc,report.get("visual"))
    writing=report["writing"]
    name,tasks=scan(doc,writing["claims"],discipline,custom,report["output_lang"]=="en")
    old=(previous or {}).get("deep",{})
    changed=bool(previous and previous["document"]["sha256"]!=doc["sha256"])
    scope=digest([SCHEMA,report.get("submission",{}).get("stage"),report["profile_digest"],report["rules_digest"],name,custom,
                  pack.get("overrides",{}).get("roles"),
                  report["output_lang"]])
    answers,reused,revisit=worklist(tasks,src,old,scope,changed)
    template=dict(schema=SCHEMA,sha256=doc["sha256"],primary=digest(primary),
                  binding=digest([scope,tasks,(report.get("visual") or {}).get("sha256")]),
                  answers=answers,items=[])
    if supplement is not None:
        if supplement.get("binding")!=template["binding"]:
            raise ValueError("Worklist, evidence PDF or rule scope changed. Regenerate the Deep worklist")
        answers=supplement["answers"]
        reused=[k for k in reused if answers.get(k)==template["answers"][k]]
    records=responses(tasks,answers,src)
    entries=collect_entries(report,primary,supplement,tasks,src,scope)
    issues=group_issues(entries,old,accept,src,changed)
    by_id={x["id"]:x for x in report["findings"]}
    delta=report.get("delta",{}).get("groups",{})
    for issue in issues:
        for member in issue["members"]:
            f=by_id[member]
            f["deep_group"]=issue["id"]
            f["deep_status"]=issue["status"]
            f["priority"]=issue["priority"]
            if issue["exception"]:
                f["decision"]=issue["exception"]
                f["deep_decision"]=True
                if delta and member not in delta.get("accepted", []):
                    for bucket in ("new", "remaining"):
                        if member in delta.get(bucket, []):
                            delta[bucket].remove(member)
                    delta.setdefault("accepted", []).append(member)
    active=[x for x in issues if not x["exception"]]
    pending=report["pending_checks"]
    ready=bool(primary and primary.get("scope") and primary.get("arguments"))
    if not ready:
        pending.append("deep_primary")
    if supplement is None:
        pending.append("deep_second")
    open_keys=[k for k,a in answers.items() if a["state"] in ("open","uncertain")]
    if open_keys:
        pending.append("deep_coverage")
    if any(x["status"]=="uncertain" for x in active):
        pending.append("deep_uncertain")
    if any(x["priority"]=="P0" for x in active):
        pending.append("deep_critical")
    if any(a.get("verdict") in ("partial","conflict") for a in answers.values()):
        if "claim_review" not in pending:
            pending.append("claim_review")
    signatures={i["signature"] for i in issues}
    stale=[i["id"] for i in old.get("issues",[]) if i["signature"] not in signatures]
    if stale:
        pending.append("deep_prior")
    retired=sorted(set(old.get("answers",{}))-set(tasks))
    if retired and "deep_prior" not in pending:
        pending.append("deep_prior")
    phase="discovery" if not ready else "primary" if supplement is None else "partial" if open_keys or not writing["claims"]["complete"] else "reviewed"
    # Report changes even outside the keyword index. P numbers belong to the indicated edition.
    revision=writing.get("revision") or {}
    affected=sorted({p for change in revision.get("changes",[]) for p in change["new"]}
                    | set(revision.get("tables",[])))
    data=dict(schema=SCHEMA,phase=phase,discipline=name,scope_key=scope,
              changed_positions=affected, review_order=list(dict.fromkeys(revisit+open_keys)),
              primary=template["primary"],tasks=tasks,answers=records,
              entries=entries,issues=issues,open=open_keys,stale=stale,
              reused=reused,revisit=revisit,retired=retired,
              counts=dict(Counter(i["priority"] for i in active)),
              top=[i["id"] for i in active[:10]],
              critical=[i["id"] for i in active if i["priority"]=="P0"])
    report["deep"]=data
    return supplement if supplement is not None else template
