"""Conservative claim prompts and verifiable review records. All review text is data."""

import re
from collections import defaultdict
from decimal import Decimal
from research import SUMMARIES, mapping, segments, measurements

MESSAGES = {
    "causal": (
        "观察性设计与因果结论需对照",
        "核查混杂和因果识别依据。依据只支持关联时，用关联性表述。",
        "Causal claim after an observational design",
        "Check identification and confounding. Describe an association if that is all the design supports.",
    ),
    "equivalence": (
        "核查跨设计的等效性表述",
        "核实人群、对照和等效界值。仅比较方向时避免声称疗效等同。",
        "Check an equivalence or cross-design claim",
        "Check the comparator, population and equivalence margin. A similar direction alone cannot establish equivalence.",
    ),
    "scope": (
        "摘要可能省略预测条件或未改善结果",
        "把前提、改善对象与例外写在一起，区分模拟预测和观测。",
        "Check assumptions and exceptions in the abstract",
        "Specify the assumptions and which outcomes improved. Distinguish forecasts from measurements.",
    ),
    "conditional": (
        "核对后一句是否保留假设",
        "若结论依赖前述假设，把条件和预测放在同一句。",
        "Check whether the inference retains its condition",
        "Restate the limiting assumption with the forecast.",
    ),
    "label": (
        "双语总结中同组数值不同",
        "按组名、指标、时间和单位回查原表，排除组别互换或舍入差异。",
        "Values differ for a matched group",
        "Check group labels, endpoint, time, unit and rounding in both languages.",
    ),
    "direction": (
        "同一对象的变化方向可能相反",
        "核对增减、否定、指标定义和比较基线。",
        "Possible reversal of direction",
        "Check polarity, endpoint and baseline across summaries.",
    ),
    "threshold": (
        "显著性表述与所列阈值需核对",
        "区分数值变化与达到检验阈值，逐项核实原始检验。",
        "Check significance against the stated threshold",
        "Separate a numerical change from statistical significance. Check the original tests.",
    ),
    "qualifier": (
        "双语总结的限定语可能不同",
        "回查研究条件、因果语气和例外，保留原始限定词。",
        "Scope may differ between summaries",
        "Check conditional language, causal strength and exceptions in both versions.",
    ),
}
GROUPS = {
    "urban": ["城市", "城镇", "urban", "städtisch"],
    "rural": ["乡村", "农村", "rural", "ländlich"],
    "control": ["对照组", "control group", "kontrollgruppe"],
    "intervention": ["干预组", "intervention group", "interventionsgruppe"],
    "male": ["男性", "men", "männer"],
    "female": ["女性", "women", "frauen"],
    "train": ["训练集", "training set", "trainingssatz"],
    "test": ["测试集", "test set", "testdatensatz"],
    "external": ["外部验证", "external validation", "externen validierung"],
    "internal": ["内部验证", "internal validation", "internen validierung"],
}
METRICS = {
    "accuracy": r"准确率|正确率|\baccuracy\b|genauigkeit",
    "precision": r"精确率|\bprecision\b|präzision",
    "recall": r"召回率|\brecall\b",
    "auc": r"\bauc\b|曲线下面积",
    "c-statistic": r"c[- ]statisti|c[- ]统计量",
}
OBS = r"observational|cross[- ]sectional|retrospective cohort|观察性|横断面|回顾性队列"
CAUSE = r"\b(?:proves? that|(?<!-)causes(?! of)|caused by|directly leads? to|demonstrates? causality)\b|导致了|证明了?.{0,15}导致|具有因果|verursacht"
SIM = r"\b(?:simulat(?:e[ds]?|ion[s]?)|fiducial|forecast[s]?|assum(?:ing|ption))\b|模拟|仿真|假设|预测条件"
LIMIT = r"remained unchanged|no (?:comparable )?improvement|did not improve|does not improve|未改善|未提高|无改善|保持不变"
NEG = r"(?:\b(?:not|never|cannot|neither|no|without|doesn't|can't)\b|未能|并非|不能|不应|无法|并不|不属于|不足以|没有|不|未|nicht|kein\w*)[^。！？.!?，,;；]{0,32}$"


def has(pattern, text):
    return bool(re.search(pattern, text, re.I))


def asserted(pattern, t):
    return any(
        not has(NEG, t[max(0, m.start() - 50) : m.start()])
        for m in re.finditer(pattern, t, re.I)
    )


def sentences(t):
    return [
        x.strip()
        for x in re.split(r"(?<=[。！？])|(?<=[.!?])\s+(?=[A-Z\u3400-\u9fff])", t)
        if x.strip()
    ]


def clauses(text):
    return re.split(
        r"(?i)(?:\s+(?:and|whereas|but|while|und|aber)\s+|[，；;。]|,\s+|而|但)", text
    )


def polarity(t):
    up = has(r"提高|增加|升高|increas|improv|stieg|erhöht", t)
    down = has(r"降低|减少|下降|decreas|declin|reduc|sank|geringer", t)
    if up == down:
        return ""
    return ("not-" if has(r"\b(?:not|no|nicht)\b|无显著|未|没有", t) else "") + (
        "up" if up else "down"
    )


def measure_type(part):
    if has(r"置信区间|confidence interval|\bCI\b|\d\s*%?\s*(?:to|至|–|—)\s*\d", part):
        return "interval"
    if has(r"percentage points?|个百分点|Prozentpunkte", part):
        return "points"
    if has(
        r"\b(?:odds ratio|risk ratio|hazard ratio|HR|RR|OR)\s*(?:of|=|为|\d)|风险比|比值比",
        part,
    ):
        return "ratio"
    if has(r"\bdifference\b|差值|Δ", part):
        return "difference"
    if has("[%％]", part):
        return "proportion"
    return "estimate"


def scope_key(part):
    period = re.search(
        r"(\d+)\s*[- ]?(years?|年|jahre|months?|个月|days?|天)", part, re.I
    )
    time = ""
    if period:
        unit = period[2].lower()
        time = period[1] + (
            "y"
            if unit.startswith(("年", "jahr", "year"))
            else "m"
            if unit.startswith(("month", "个"))
            else "d"
        )
    model = re.search(
        r"(?:模型|\bmodel)\s*([A-Za-z0-9]{1,3})(?![a-zA-Z0-9])", part, re.I
    )
    population = (
        "adult"
        if has(r"成年人|\badults?\b", part)
        else "child"
        if has(r"儿童|\bchildren\b", part)
        else ""
    )
    unit = re.search(r"\d\s*(mg/dl|mmol/l|kg|mm|cm|ms|km/h)\b", part, re.I)
    return (
        time,
        model[1].lower() if model else "",
        population,
        measure_type(part),
        unit[1].lower() if unit else "",
    )


def scoped_values(rows, groups):
    # Link only explicit labels and one unambiguous estimate per clause.
    records = defaultdict(lambda: defaultdict(list))
    for r in rows:
        role = r["role"]
        if role not in SUMMARIES:
            continue
        for n, piece in segments(r["text"]):
            for sentence in sentences(piece):
                metrics = [k for k, v in METRICS.items() if has(v, sentence)]
                for part in clauses(sentence):
                    labels = []
                    for label, aliases in groups.items():
                        if any(
                            has(
                                re.escape(a)
                                if has("[一-龥]", a)
                                else r"(?<!\w)" + re.escape(a) + r"(?!\w)",
                                part,
                            )
                            for a in aliases
                        ):
                            labels.append(label)
                    vals = list(measurements(part, role))
                    if len(labels) != 1 or len(vals) != 1:
                        continue
                    local = [k for k, v in METRICS.items() if has(v, part)]
                    metric = local or metrics
                    if len(metric) > 1:
                        continue
                    period = scope_key(part)
                    if period[3] == "interval":
                        continue
                    num, pct = vals[0]
                    records[
                        n,
                        labels[0],
                        metric[0] if metric else "",
                        period,
                        pct,
                    ][role].append((r["id"], num, polarity(part)))
    return records


def threshold_conflict(sentence, limit):
    """Match affirmative claims within their own contrast clause."""
    for part in re.split(r"(?i)\b(?:but|whereas|while|however)\b|[;；]|但|然而",sentence):
        if not asserted(r"\bsignificant(?:ly)?\b|显著(?:提高|降低|增加|改善)",part):
            continue
        for match in re.finditer(r"(?<![A-Za-z])[Pp]\s*[=>＝＞]\s*(0[.,]\d+|1\.0+)(?![0-9])",part):
            if Decimal(match[1].replace(",", ".")) >= limit:
                return True
    return False


def thresholds_in(text):
    if not has(r"significan|显著|阈值|统计学意义|检验水准|\balpha\b|α", text):
        return
    for m in re.finditer(
        r"(?:(?<![a-z])p\s*[<＜]|(?:significance level|alpha|显著性(?:水平|阈值)|α)\s*(?:of|was|=|为|定为|设为)?)\s*(0[.,]\d+)",
        text,
        re.I,
    ):
        yield Decimal(m[1].replace(",", "."))


def detect(rows, pack, add):
    texts = [r for r in rows if r["role"] in ("body", *SUMMARIES)]
    by = {r["id"]: r for r in texts}
    groups = dict(GROUPS)
    for label, values in (
        pack.get("selection", {})
        .get("context", {})
        .get("group_aliases", pack.get("group_aliases", {}))
        .items()
    ):
        if (
            not isinstance(values, list)
            or not values
            or not all(isinstance(s, str) and s.strip() for s in values)
        ):
            raise ValueError("Invalid group aliases")
        groups[label] = values
    hints = []
    seen = set()

    def flag(kind, p, related, detail="", excerpt=None):
        if (kind, p, detail) in seen:
            return
        seen.add((kind, p, detail))
        ids = list(dict.fromkeys([p] + related))
        issue, advice, *_ = MESSAGES[kind]
        source = ", ".join(f"P{i}" for i in ids) + (" · " + detail if detail else "")
        add(
            "写作建议",
            by[p],
            issue,
            advice,
            source,
            signal=kind,
            related=ids,
            excerpt=excerpt if excerpt and excerpt in by[p]["text"] else None,
        )
        hints.append(
            dict(
                code=kind,
                at=p,
                related=ids,
                detail=detail,
                quote=(excerpt or by[p]["text"])[:160],
            )
        )

    for (n, label, metric, period, pct), matches in scoped_values(
        texts, groups
    ).items():
        if len(matches) < 2 or any(len(m) != 1 for m in matches.values()):
            continue
        values = [a[0] for a in matches.values()]
        detail = " ".join(
            [
                label,
                metric,
                " ".join(x for x in period if x),
                "/".join(str(v) + ("%" if pct else "") for _, v, _ in values),
            ]
        ).strip()
        if len({v for _, v, _ in values}) > 1:
            flag("label", values[-1][0], [x[0] for x in values[:-1]], detail)
        if len({v for _, _, v in values if v}) > 1:
            flag("direction", values[-1][0], [x[0] for x in values[:-1]], detail)
    body = [r for r in texts if r["role"] == "body"]
    obs = [r["id"] for r in body if has(OBS, r["text"])]
    simulated = [r["id"] for r in body if has(SIM, r["text"])]
    exceptions = [r["id"] for r in body if has(LIMIT, r["text"])]
    thresholds = defaultdict(list)
    summaries = defaultdict(lambda: defaultdict(list))
    _, scope = mapping(rows)
    for r in body:
        stage, n = scope[r["id"]]
        if stage == "method":
            for value in thresholds_in(r["text"]):
                thresholds[n].append((r["id"], value))
    for r in texts:
        p, t = r["id"], r["text"]
        stage, n = scope[p]
        if stage in SUMMARIES:
            for g, piece in segments(t):
                summaries[g][stage].append((p, piece))
            if (
                simulated
                and exceptions
                and has(r"improv|tighten|better|提高|改善|提升|verbesser", t)
                and not has(LIMIT, t)
                and not has(r"under (?:the|our)|assuming|若|假设|vorausgesetzt", t)
            ):
                flag("scope", p, simulated[:1] + exceptions[:2])
        for sentence in sentences(t):
            sentence = re.sub(r'“[^”]*”|"[^"]*"|「[^」]*」', "", sentence)
            if (
                has(
                    r"no (?:statistically )?significant difference|差异无统计学意义|无显著差异|差异不显著",
                    sentence,
                )
                and asserted(
                    r"(?:(?:therefore|thus|hence|indicating|showing|suggesting).{0,35}equivalen|(?:因此|故|说明|即|可见).{0,10}(?:等效|相同))",
                    sentence.split(",")[-1].split("，")[-1],
                )
                and not has(
                    r"does not|cannot|不代表|不等于|并非|不能|not equivalent", sentence
                )
            ):
                flag("equivalence", p, [], excerpt=sentence)
            if (
                stage in SUMMARIES
                and simulated
                and has(
                    r"observations? (?:prove|confirm)|measured in practice|实测证明|真实观测证实",
                    sentence,
                )
                and not has(SIM, sentence)
            ):
                flag("scope", p, simulated[:2], excerpt=sentence)
            if (
                obs
                and asserted(CAUSE, sentence)
                and not has(
                    r"\b(?:might|could|may)\b|可能|all causes|including causes|causes and|cause[- ]specific|causes? of|cause for|does not (?:prove|show)|cannot (?:prove|establish)",
                    sentence,
                )
                and (
                    stage in SUMMARIES
                    or stage == "discussion"
                    or has(r"proves? that|证明|causes?\b", sentence)
                )
            ):
                flag("causal", p, obs[:2], excerpt=sentence)
            if asserted(
                r"at least as (?:good|effective) as|equivalent (?:in efficacy|to (?:the )?trial)|同等有效|疗效相当|mindestens ebenso gut",
                sentence,
            ) and (obs or has(r"RCT|trial|试验", sentence)):
                flag("equivalence", p, obs[:1], excerpt=sentence)
            if len(set(v for _, v in thresholds[n])) == 1 and asserted(
                r"\bsignificant(?:ly)?\b|显著(?:提高|降低|增加|改善)", sentence
            ):
                a, limit = thresholds[n][0]
                if threshold_conflict(sentence, limit):
                    flag("threshold", p, [a], excerpt=sentence)
        if has(
            r"(?:\bif\b|若|假设).{1,160}[.。]\s*(?:therefore|hence|因此|所以).{0,100}(?:will|must|一定|必然)",
            t,
        ):
            flag("conditional", p, [], excerpt=t)
    for g, langs in summaries.items():
        if len(langs) < 2:
            continue
        for code, pat in [
            ("causal", r"(?<!-)\bcauses\b(?! of)|导致|verursacht"),
            (
                "condition",
                r"\bassuming\b|under the assumption|在.{0,12}假设下|unter der annahme",
            ),
            ("exception", r"\bexcept (?:for|in)\b|除.{1,14}外|mit ausnahme"),
        ]:
            found = {
                k: [i for i, t in vs if asserted(pat, t)] for k, vs in langs.items()
            }
            if not all(found.values()) and any(found.values()):
                pid = next(v[0] for v in found.values() if v)
                flag(
                    "qualifier",
                    pid,
                    [vs[0][0] for k, vs in langs.items() if not found[k]],
                    code,
                )
    return hints
